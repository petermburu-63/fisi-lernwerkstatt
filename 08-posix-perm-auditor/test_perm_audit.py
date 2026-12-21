#!/usr/bin/env python3
"""Tests fuer den POSIX-Berechtigungspruefer perm_audit.c."""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class PermAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.tempdir.name) / "perm_audit"
        subprocess.run(
            [
                "gcc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Wpedantic",
                "-O2",
                "-o",
                str(cls.binary),
                str(ROOT / "perm_audit.c"),
            ],
            check=True,
        )

    @classmethod
    def tearDownClass(cls):
        cls.tempdir.cleanup()

    def run_audit(self, args, check=False):
        return subprocess.run(
            [str(self.binary), *args],
            capture_output=True,
            text=True,
            check=check,
        )

    def test_clean_tree_reports_zero_findings(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            os.chmod(target, 0o755)
            f = target / "ok.txt"
            f.write_text("safe", encoding="utf-8")
            os.chmod(f, 0o644)
            res = self.run_audit(
                ["--path", str(target), "--json", "--fail-on-findings"]
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["counts"], {"HIGH": 0, "MEDIUM": 0, "INFO": 0})
            self.assertEqual(data["findings"], [])

    def test_detects_world_writable_and_sticky_distinction(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            os.chmod(target, 0o755)

            ww_file = target / "bad.txt"
            ww_file.write_text("open", encoding="utf-8")
            os.chmod(ww_file, 0o666)

            ww_dir = target / "open_dir"
            ww_dir.mkdir()
            os.chmod(ww_dir, 0o777)

            sticky_dir = target / "sticky_dir"
            sticky_dir.mkdir()
            os.chmod(sticky_dir, 0o1777)

            res = self.run_audit(
                ["--path", str(target), "--json", "--fail-on-findings"]
            )
            self.assertEqual(res.returncode, 1)
            data = json.loads(res.stdout)
            kinds = {(f["path"], f["kind"], f["severity"]) for f in data["findings"]}
            self.assertIn((str(ww_file), "WORLD_WRITABLE_FILE", "HIGH"), kinds)
            self.assertIn(
                (str(ww_dir), "WORLD_WRITABLE_DIR_NO_STICKY", "HIGH"), kinds
            )
            self.assertFalse(
                any(f["kind"] == "WORLD_WRITABLE_DIR_STICKY" for f in data["findings"])
            )

            res_info = self.run_audit(
                ["--path", str(target), "--json", "--include-info"]
            )
            self.assertEqual(res_info.returncode, 0)
            info_data = json.loads(res_info.stdout)
            self.assertEqual(info_data["counts"]["INFO"], 1)

    def test_detects_suid_and_sgid_when_supported_by_fs(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            os.chmod(target, 0o755)
            bin_file = target / "special_bin"
            bin_file.write_text("#!/bin/sh\n", encoding="utf-8")
            os.chmod(bin_file, 0o6755)
            actual_mode = stat.S_IMODE(os.lstat(bin_file).st_mode)
            if not (actual_mode & stat.S_ISUID and actual_mode & stat.S_ISGID):
                self.skipTest("Filesystem stripped SUID/SGID bits")

            res = self.run_audit(["--path", str(target), "--json"])
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            kinds = {f["kind"] for f in data["findings"]}
            self.assertIn("SUID_FILE", kinds)
            self.assertIn("SGID_FILE", kinds)

    def test_does_not_follow_directory_symlinks(self):
        with (
            tempfile.TemporaryDirectory() as outer,
            tempfile.TemporaryDirectory() as ext,
        ):
            target = Path(outer)
            secret = Path(ext)
            os.chmod(target, 0o755)
            os.chmod(secret, 0o755)
            bad = secret / "should_not_scan.txt"
            bad.write_text("hidden", encoding="utf-8")
            os.chmod(bad, 0o666)
            (target / "link_to_ext").symlink_to(secret)

            res = self.run_audit(["--path", str(target), "--json"])
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            self.assertEqual(data["findings"], [])

    def test_escapes_special_filenames_and_respects_max_depth(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            os.chmod(target, 0o755)
            tricky = target / 'quote"and\\slash\x07.txt'
            tricky.write_text("x", encoding="utf-8")
            os.chmod(tricky, 0o666)

            nested = target / "d1" / "d2"
            nested.mkdir(parents=True)
            os.chmod(target / "d1", 0o755)
            os.chmod(nested, 0o755)
            deep = nested / "deep.txt"
            deep.write_text("deep", encoding="utf-8")
            os.chmod(deep, 0o666)

            res = self.run_audit(
                ["--path", str(target), "--json", "--max-depth", "1"]
            )
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            paths = {f["path"] for f in data["findings"]}
            self.assertIn(str(tricky), paths)
            self.assertNotIn(str(deep), paths)
            self.assertGreater(data["skipped_entries"], 0)

    def test_invalid_path_and_depth_exit_two(self):
        bad_dir = self.run_audit(["--path", "/definitely/missing/dir-12345"])
        self.assertEqual(bad_dir.returncode, 2)
        bad_depth = self.run_audit(["--max-depth", "0"])
        self.assertEqual(bad_depth.returncode, 2)
        help_res = self.run_audit(["--help"])
        self.assertEqual(help_res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
