import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "check_orp4.py"


class CheckOrp4Tests(unittest.TestCase):
    def run_checker(self, policy_path):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(policy_path)],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_strong_policy_passes(self):
        result = self.run_checker(ROOT / "sample_policy_strong.json")
        self.assertEqual(result.returncode, 0)

    def test_weak_policy_fails(self):
        result = self.run_checker(ROOT / "sample_policy_weak.json")
        self.assertEqual(result.returncode, 1)

    def test_missing_field_is_review(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
            json.dump(
                {
                    "environment": "partial",
                    "min_password_length": 14,
                    "forced_periodic_expiry_days": 0,
                    "max_failed_attempts": 3,
                },
                file,
            )
            path = Path(file.name)
        try:
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(path), "--json"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            summary = json.loads(result.stdout)
            self.assertGreater(summary["counts"]["REVIEW"], 0)
        finally:
            path.unlink()

    def test_invalid_json_exits_two(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
            file.write("{broken")
            path = Path(file.name)
        try:
            result = self.run_checker(path)
            self.assertEqual(result.returncode, 2)
        finally:
            path.unlink()

    def test_wrong_top_level_type_exits_two(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
            json.dump([], file)
            path = Path(file.name)
        try:
            result = self.run_checker(path)
            self.assertEqual(result.returncode, 2)
        finally:
            path.unlink()


    def test_english_output_uses_total_label(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(ROOT / "sample_policy_strong.json"),
                "--lang",
                "en",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Total: PASS=8", result.stdout)
        self.assertNotIn("Gesamt:", result.stdout)
        self.assertIn("RESULT: PASS", result.stdout)

    def test_float_values_fail_integer_rules(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
            json.dump(
                {
                    "environment": "float-test",
                    "min_password_length": 12.5,
                    "forced_periodic_expiry_days": 0.0,
                    "max_failed_attempts": 3.5,
                    "breached_password_check": True,
                    "mfa_enabled_privileged": True,
                    "phishing_resistant_mfa_remote": True,
                    "shared_admin_accounts": False,
                    "password_manager_approved": True,
                },
                file,
            )
            path = Path(file.name)
        try:
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(path), "--json"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["counts"], {"PASS": 5, "FAIL": 3, "REVIEW": 0})
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
