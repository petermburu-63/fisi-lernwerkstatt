#!/usr/bin/env python3
"""Tests für das schreibgeschützte Härtungs-Skript audit.sh."""

import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "audit.sh"


class AuditScriptTests(unittest.TestCase):
    def test_creates_missing_parent_directory_for_out(self):
        with tempfile.TemporaryDirectory() as tempdir:
            out_file = Path(tempdir) / "nested" / "reports" / "audit_report.md"
            result = subprocess.run(
                ["bash", str(SCRIPT), "--out", str(out_file)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertTrue(out_file.is_file())
            content = out_file.read_text(encoding="utf-8")
            self.assertIn("# Prüfung der Linux-Systemhärtung", content)
            self.assertIn("## Verfügbare Werkzeuge", content)

    def test_help_and_unknown_option(self):
        ok = subprocess.run(
            ["bash", str(SCRIPT), "--help"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(ok.returncode, 0)
        bad = subprocess.run(
            ["bash", str(SCRIPT), "--unknown"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
