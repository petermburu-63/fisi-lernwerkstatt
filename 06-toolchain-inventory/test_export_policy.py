#!/usr/bin/env python3
"""Fixture tests for parity between the C and Bash policy exporters."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class ExportPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.workdir = Path(cls.tempdir.name)
        cls.binary = cls.workdir / "export_policy"
        subprocess.run(
            [
                "gcc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O2",
                "-o",
                str(cls.binary),
                str(ROOT / "export_policy.c"),
            ],
            check=True,
        )
        subprocess.run(["bash", "-n", str(ROOT / "export_policy.sh")], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tempdir.cleanup()

    def run_both(self, args):
        c_run = subprocess.run(
            [str(self.binary), *args], check=True, capture_output=True, text=True
        )
        bash_run = subprocess.run(
            ["bash", str(ROOT / "export_policy.sh"), *args],
            check=True,
            capture_output=True,
            text=True,
        )
        c_json = json.loads(c_run.stdout)
        bash_json = json.loads(bash_run.stdout)
        self.assertEqual(c_json, bash_json)
        return c_json

    def test_reads_dropins_and_stops_at_match_block(self):
        dropins = self.workdir / "sshd_config.d"
        dropins.mkdir(exist_ok=True)
        (self.workdir / "login.defs").write_text(
            "PASS_MAX_DAYS 99999\nPASS_MIN_LEN 12\n", encoding="utf-8"
        )
        (dropins / "50-cloud-init.conf").write_text(
            "PasswordAuthentication YES\nMaxAuthTries=4\n", encoding="utf-8"
        )
        (self.workdir / "sshd_config").write_text(
            "Include /etc/ssh/sshd_config.d/*.conf\n"
            "PermitRootLogin prohibit-password\n"
            "PasswordAuthentication no\n"
            "MaxAuthTries 2\n"
            "AuthenticationMethods publickey,keyboard-interactive\n"
            "Match User git\n"
            "PermitRootLogin yes\n",
            encoding="utf-8",
        )

        result = self.run_both(
            [
                "--login-defs",
                str(self.workdir / "login.defs"),
                "--sshd-config",
                str(self.workdir / "sshd_config"),
                "--sshd-dir",
                str(dropins),
            ]
        )
        self.assertEqual(result["min_password_length"], 12)
        self.assertEqual(result["forced_periodic_expiry_days"], 0)
        self.assertEqual(result["max_failed_attempts"], 4)
        self.assertEqual(result["_raw_sources"]["PasswordAuthentication"], "yes")
        self.assertEqual(
            result["_raw_sources"]["PermitRootLogin"], "prohibit-password"
        )
        self.assertTrue(result["_raw_sources"]["sshd_match_block_seen"])

    def test_missing_files_are_reported_without_invalid_json(self):
        result = self.run_both(
            [
                "--login-defs",
                str(self.workdir / "missing-login.defs"),
                "--sshd-config",
                str(self.workdir / "missing-sshd_config"),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertFalse(result["_raw_sources"]["login_defs_found"])
        self.assertFalse(result["_raw_sources"]["sshd_config_found"])

    def test_empty_dropin_directory_and_default_max_auth_tries(self):
        empty_dir = self.workdir / "empty_sshd.d"
        empty_dir.mkdir(exist_ok=True)
        sshd_only = self.workdir / "sshd_minimal"
        sshd_only.write_text(
            "Include /etc/ssh/sshd_config.d/*.conf\n", encoding="utf-8"
        )
        result = self.run_both(
            [
                "--login-defs",
                str(self.workdir / "missing-login.defs"),
                "--sshd-config",
                str(sshd_only),
                "--sshd-dir",
                str(empty_dir),
            ]
        )
        self.assertEqual(result["max_failed_attempts"], 6)
        self.assertIsNone(result["_raw_sources"]["MaxAuthTries_explicit"])

    def test_negative_and_trailing_max_auth_tries_are_rejected(self):
        dropins = self.workdir / "sshd_config.d"
        dropins.mkdir(exist_ok=True)
        sshd_config = self.workdir / "sshd_negative"
        sshd_config.write_text(
            "MaxAuthTries -2\nPasswordAuthentication no\n",
            encoding="utf-8",
        )
        result = self.run_both(
            [
                "--login-defs",
                str(self.workdir / "missing-login.defs"),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(dropins),
            ]
        )
        self.assertEqual(result["max_failed_attempts"], 6)
        self.assertIsNone(result["_raw_sources"]["MaxAuthTries_explicit"])


if __name__ == "__main__":
    unittest.main()
