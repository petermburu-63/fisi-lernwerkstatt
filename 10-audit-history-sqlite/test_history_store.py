#!/usr/bin/env python3
"""Integrationstests fuer SQLite-Verlaufsspeicher und Drift-Abfragen."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from history_store import (
    connect_db,
    ingest_manifest,
    ingest_policy,
    ingest_ssh,
    query_drift,
    query_regressions,
    query_top_ssh,
)

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent


class HistoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.tempdir.name)
        self.db = self.tmp / "history.db"

    def tearDown(self):
        self.tempdir.cleanup()

    def test_backup_manifest_drift_detects_added_modified_removed(self):
        h1 = "a" * 64
        h2 = "b" * 64
        h3 = "c" * 64
        h4 = "d" * 64
        m1 = self.tmp / "m1.json"
        m2 = self.tmp / "m2.json"
        m1.write_text(
            json.dumps(
                {
                    "algorithm": "sha256",
                    "created_utc": "2026-12-20T08:00:00Z",
                    "files": {"keep.conf": h1, "mod.conf": h2, "gone.conf": h3},
                }
            ),
            encoding="utf-8",
        )
        m2.write_text(
            json.dumps(
                {
                    "algorithm": "sha256",
                    "created_utc": "2026-12-21T08:00:00Z",
                    "files": {"keep.conf": h1, "mod.conf": h4, "new.conf": h3},
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(ingest_manifest(self.db, m1, "srv01"), 0)
        self.assertEqual(ingest_manifest(self.db, m2, "srv01"), 0)

        with connect_db(self.db) as conn:
            drift = query_drift(conn, "srv01")
        summary = [(d["change_type"], d["rel_path"]) for d in drift]
        self.assertEqual(
            summary,
            [
                ("ADDED", "new.conf"),
                ("MODIFIED", "mod.conf"),
                ("REMOVED", "gone.conf"),
            ],
        )

    def test_ingests_lab03_sample_log_across_hosts(self):
        sample_log = REPO / "03-ssh-log-analyzer" / "sample_auth.log"
        self.assertEqual(
            ingest_ssh(self.db, sample_log, "srv01", "2026-12-20T10:00:00Z"), 0
        )
        self.assertEqual(
            ingest_ssh(self.db, sample_log, "srv02", "2026-12-21T10:00:00Z"), 0
        )
        with connect_db(self.db) as conn:
            top = query_top_ssh(conn, min_total=6)
        ips = {row["source_ip"]: row for row in top}
        self.assertEqual(ips["198.51.100.14"]["total_failed"], 10)
        self.assertEqual(ips["198.51.100.14"]["affected_hosts"], 2)
        self.assertNotIn("203.0.113.42", ips)

    def test_policy_regressions_detect_pass_to_fail_via_lag(self):
        strong = REPO / "07-bsi-grundschutz-check" / "sample_policy_strong.json"
        weak = REPO / "07-bsi-grundschutz-check" / "sample_policy_weak.json"
        checker = REPO / "07-bsi-grundschutz-check" / "check_orp4.py"

        r_strong = subprocess.run(
            [sys.executable, str(checker), str(strong), "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        r_weak = subprocess.run(
            [sys.executable, str(checker), str(weak), "--json"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_weak.returncode, 1)

        p1 = self.tmp / "p_strong.json"
        p2 = self.tmp / "p_weak.json"
        p1.write_text(r_strong.stdout, encoding="utf-8")
        p2.write_text(r_weak.stdout, encoding="utf-8")

        self.assertEqual(ingest_policy(self.db, p1, "srv01", "2026-12-20T09:00:00Z"), 0)
        self.assertEqual(ingest_policy(self.db, p2, "srv01", "2026-12-21T09:00:00Z"), 0)

        with connect_db(self.db) as conn:
            regs = query_regressions(conn, "srv01")
        self.assertEqual(len(regs), 8)
        self.assertTrue(all(r["prev_status"] == "PASS" for r in regs))

    def test_rejects_invalid_manifest_and_timestamp(self):
        bad = self.tmp / "bad.json"
        bad.write_text(
            json.dumps({"algorithm": "sha256", "files": {"a": "not-a-sha256"}}),
            encoding="utf-8",
        )
        self.assertEqual(ingest_manifest(self.db, bad, "srv01"), 2)
        self.assertEqual(ingest_policy(self.db, bad, "srv01", "not-a-date"), 2)


if __name__ == "__main__":
    unittest.main()
