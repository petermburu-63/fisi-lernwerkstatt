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

    def test_invalid_signed_and_eof_max_auth_tries_are_rejected(self):
        dropins = self.workdir / "sshd_config.d"
        dropins.mkdir(exist_ok=True)
        sshd_config = self.workdir / "sshd_negative"
        args = [
            "--login-defs",
            str(self.workdir / "missing-login.defs"),
            "--sshd-config",
            str(sshd_config),
            "--sshd-dir",
            str(dropins),
        ]
        for invalid_value in ("-2", "+4", "4 extra"):
            with self.subTest(value=invalid_value):
                sshd_config.write_text(
                    f"MaxAuthTries {invalid_value}", encoding="utf-8"
                )
                result = self.run_both(args)
                self.assertEqual(result["max_failed_attempts"], 6)
                self.assertIsNone(result["_raw_sources"]["MaxAuthTries_explicit"])

    def test_repo_fixtures_parse_cleanly(self):
        result = self.run_both(
            [
                "--login-defs",
                str(ROOT / "fixtures" / "login.defs"),
                "--sshd-config",
                str(ROOT / "fixtures" / "sshd_config"),
                "--sshd-dir",
                str(ROOT / "fixtures" / "sshd_config.d"),
            ]
        )
        self.assertEqual(result["min_password_length"], 12)
        self.assertEqual(result["forced_periodic_expiry_days"], 0)
        self.assertEqual(result["max_failed_attempts"], 4)
        self.assertTrue(result["_raw_sources"]["sshd_match_block_seen"])

    def test_leading_zero_values_are_decimal(self):
        login_defs = self.workdir / "login-leading-zero.defs"
        login_defs.write_text("PASS_MIN_LEN 08\n", encoding="utf-8")
        sshd_config = self.workdir / "sshd-leading-zero"
        sshd_config.write_text("MaxAuthTries 09\n", encoding="utf-8")
        result = self.run_both(
            [
                "--login-defs",
                str(login_defs),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertEqual(result["min_password_length"], 8)
        self.assertEqual(result["max_failed_attempts"], 9)

    def test_overflowing_numbers_are_rejected(self):
        login_defs = self.workdir / "login-overflow.defs"
        login_defs.write_text("PASS_MIN_LEN 9223372036854775808\n", encoding="utf-8")
        sshd_config = self.workdir / "sshd-overflow"
        sshd_config.write_text(
            "MaxAuthTries 9223372036854775808\n", encoding="utf-8"
        )
        result = self.run_both(
            [
                "--login-defs",
                str(login_defs),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertNotIn("min_password_length", result)
        self.assertEqual(result["max_failed_attempts"], 6)
        self.assertIsNone(result["_raw_sources"]["MaxAuthTries_explicit"])

        login_defs.write_text("PASS_MIN_LEN 9223372036854775807\n", encoding="utf-8")
        sshd_config.write_text("MaxAuthTries 9223372036854775807\n", encoding="utf-8")
        result = self.run_both(
            [
                "--login-defs",
                str(login_defs),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertEqual(result["min_password_length"], 9223372036854775807)
        self.assertEqual(result["max_failed_attempts"], 9223372036854775807)

    def test_trailing_tokens_rejected_and_inline_comments_allowed(self):
        login_defs = self.workdir / "login-trailing.defs"
        login_defs.write_text(
            "PASS_MIN_LEN 12 extra\nPASS_MAX_DAYS 99999 # no expiry\n",
            encoding="utf-8",
        )
        sshd_config = self.workdir / "sshd-trailing"
        sshd_config.write_text(
            "MaxAuthTries 4 extra\nPasswordAuthentication no # comment\n"
            "PermitRootLogin=\n",
            encoding="utf-8",
        )
        result = self.run_both(
            [
                "--login-defs",
                str(login_defs),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertNotIn("min_password_length", result)
        self.assertEqual(result["forced_periodic_expiry_days"], 0)
        self.assertEqual(result["max_failed_attempts"], 6)
        self.assertEqual(
            result["_raw_sources"]["PasswordAuthentication"], "no"
        )
        self.assertIsNone(result["_raw_sources"]["PermitRootLogin"])

    def test_hidden_dotfiles_are_skipped_and_match_in_dropin_stops_parent(self):
        dropins = self.workdir / "sshd-match-dropin.d"
        dropins.mkdir(exist_ok=True)
        (dropins / ".hidden.conf").write_text("MaxAuthTries 1\n", encoding="utf-8")
        (dropins / "10-match.conf").write_text(
            "Match User example\nMaxAuthTries 4\n", encoding="utf-8"
        )
        sshd_config = self.workdir / "sshd-match-dropin"
        sshd_config.write_text(
            "Include /etc/ssh/sshd_config.d/*.conf\n"
            "MaxAuthTries 2\nPasswordAuthentication no\n",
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
        self.assertIsNone(result["_raw_sources"]["PasswordAuthentication"])
        self.assertTrue(result["_raw_sources"]["sshd_match_block_seen"])

    def test_long_lines_and_crlf_are_handled(self):
        long_comment = "x" * 2500
        long_method = "publickey,\b\f" + ("a" * 2500)
        login_defs = self.workdir / "login-long-crlf.defs"
        login_defs.write_bytes(
            f"PASS_MIN_LEN 00012 # {long_comment}\r\n".encode("ascii")
        )
        sshd_config = self.workdir / "sshd-long-crlf"
        sshd_config.write_bytes(
            f"AuthenticationMethods {long_method}\r\n".encode("ascii")
        )
        result = self.run_both(
            [
                "--login-defs",
                str(login_defs),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertEqual(result["min_password_length"], 12)
        self.assertEqual(
            result["_raw_sources"]["AuthenticationMethods"], long_method
        )


    def test_skips_directory_named_conf_and_directory_targets(self):
        dropins = self.workdir / "sshd-dir-named-conf.d"
        (dropins / "10-sub.conf").mkdir(parents=True, exist_ok=True)
        (dropins / "20-ok.conf").write_text("MaxAuthTries 3\n", encoding="utf-8")
        sshd_config = self.workdir / "sshd-with-dir-dropin"
        sshd_config.write_text(
            "Include /etc/ssh/sshd_config.d/*.conf\n", encoding="utf-8"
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
        self.assertEqual(result["max_failed_attempts"], 3)
        self.assertEqual(result["_raw_sources"]["MaxAuthTries_explicit"], 3)

        dir_as_file = self.workdir / "dir-as-config"
        dir_as_file.mkdir(exist_ok=True)
        res_dir = self.run_both(
            [
                "--login-defs",
                str(dir_as_file),
                "--sshd-config",
                str(dir_as_file),
                "--sshd-dir",
                str(dropins),
            ]
        )
        self.assertFalse(res_dir["_raw_sources"]["login_defs_found"])
        self.assertFalse(res_dir["_raw_sources"]["sshd_config_found"])

    def test_escapes_all_ascii_control_characters_and_keeps_del(self):
        ctrl_sample = "".join(
            chr(code) for code in range(1, 0x20) if code not in (0x0A, 0x0D)
        )
        # Note: trailing whitespace chars like 0x09/0x0b/0x0c get trimmed unless wrapped
        value = f"pub|{ctrl_sample}|\x7f|ä|key"
        sshd_config = self.workdir / "sshd-ctrl"
        sshd_config.write_text(
            f"AuthenticationMethods {value}\n", encoding="utf-8"
        )
        result = self.run_both(
            [
                "--login-defs",
                str(self.workdir / "missing-login.defs"),
                "--sshd-config",
                str(sshd_config),
                "--sshd-dir",
                str(self.workdir / "missing-sshd_config.d"),
            ]
        )
        self.assertEqual(result["_raw_sources"]["AuthenticationMethods"], value)


if __name__ == "__main__":
    unittest.main()
