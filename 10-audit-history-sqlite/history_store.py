#!/usr/bin/env python3
"""Speichert Ausgaben aus Labs 03, 04 und 07 in SQLite fuer Drift-Abfragen."""

import argparse
import importlib.util
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "schema.sql"
LAB03_ANALYZER = ROOT.parent / "03-ssh-log-analyzer" / "analyze_ssh.py"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_iso_timestamp(value: str) -> str:
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise ValueError(f"Ungueltiger ISO-8601-Zeitstempel: {value}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect_db(db_path: Path) -> sqlite3.Connection:
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(db_path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def load_lab03_parse_log():
    spec = importlib.util.spec_from_file_location("lab03_analyze_ssh", LAB03_ANALYZER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Lab-03-Parser nicht ladbar: {LAB03_ANALYZER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_log


def _is_sha256_hex(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(ch in "0123456789abcdefABCDEF" for ch in value)
    )


def ingest_manifest(
    db_path: Path, manifest_path: Path, host: str, captured_at: str | None = None
) -> int:
    if not manifest_path.is_file():
        print(f"FEHLER: Prüfbestand nicht gefunden: {manifest_path}", file=sys.stderr)
        return 2
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FEHLER: Ungültiges JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(manifest, dict) or manifest.get("algorithm") != "sha256":
        print("FEHLER: Manifest muss SHA-256-Objekt sein.", file=sys.stderr)
        return 2
    files = manifest.get("files")
    if not isinstance(files, dict) or not all(
        isinstance(k, str) and _is_sha256_hex(v) for k, v in files.items()
    ):
        print("FEHLER: Ungültiges 'files'-Schema im Manifest.", file=sys.stderr)
        return 2

    raw_ts = captured_at or manifest.get("created_utc") or utc_now_iso()
    try:
        timestamp = validate_iso_timestamp(str(raw_ts))
    except ValueError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2

    with connect_db(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO runs (kind, host, source_path, captured_at) "
            "VALUES (?, ?, ?, ?)",
            ("backup_manifest", host, str(manifest_path), timestamp),
        )
        run_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO backup_files (run_id, rel_path, sha256) VALUES (?, ?, ?)",
            [
                (run_id, path, digest.lower())
                for path, digest in sorted(files.items())
            ],
        )
    print(f"Manifest gespeichert (run_id={run_id}, host={host}, files={len(files)})")
    return 0


def ingest_ssh(
    db_path: Path, logfile: Path, host: str, captured_at: str | None = None
) -> int:
    if not logfile.is_file():
        print(f"FEHLER: Protokolldatei nicht gefunden: {logfile}", file=sys.stderr)
        return 2
    try:
        timestamp = validate_iso_timestamp(captured_at or utc_now_iso())
        parse_log = load_lab03_parse_log()
    except (ValueError, RuntimeError) as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2

    failed_by_ip, users_by_ip, accepted = parse_log(logfile)
    with connect_db(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO runs (kind, host, source_path, captured_at) "
            "VALUES (?, ?, ?, ?)",
            ("ssh_auth", host, str(logfile), timestamp),
        )
        run_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO ssh_ip_events "
            "(run_id, source_ip, failed_count, distinct_users) VALUES (?, ?, ?, ?)",
            [
                (
                    run_id,
                    ip,
                    int(count),
                    ", ".join(sorted(users_by_ip[ip])),
                )
                for ip, count in sorted(failed_by_ip.items())
            ],
        )
        conn.executemany(
            "INSERT INTO ssh_accepted_logins "
            "(run_id, source_ip, username, method) VALUES (?, ?, ?, ?)",
            [(run_id, ip, user, method) for ip, user, method in accepted],
        )
    print(
        f"SSH-Lauf gespeichert (run_id={run_id}, host={host}, "
        f"failed_ips={len(failed_by_ip)}, accepted={len(accepted)})"
    )
    return 0


def ingest_policy(
    db_path: Path, report_path: Path, host: str, captured_at: str | None = None
) -> int:
    if not report_path.is_file():
        print(f"FEHLER: Richtlinienbericht fehlt: {report_path}", file=sys.stderr)
        return 2
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FEHLER: Ungültiges JSON: {exc}", file=sys.stderr)
        return 2
    results = report.get("results") if isinstance(report, dict) else None
    if not isinstance(results, list):
        print(
            "FEHLER: Erwartete 'results'-Liste aus check_orp4.py --json.",
            file=sys.stderr,
        )
        return 2
    try:
        timestamp = validate_iso_timestamp(captured_at or utc_now_iso())
    except ValueError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2

    rows = []
    for item in results:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("key"), str)
            or item.get("status") not in ("PASS", "FAIL", "REVIEW")
        ):
            print("FEHLER: Ungültiger Eintrag in 'results'.", file=sys.stderr)
            return 2
        rows.append(
            (
                item["key"],
                item["status"],
                json.dumps(item.get("actual"), sort_keys=True),
                json.dumps(item.get("expected"), sort_keys=True),
            )
        )

    with connect_db(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO runs (kind, host, source_path, captured_at) "
            "VALUES (?, ?, ?, ?)",
            ("policy_check", host, str(report_path), timestamp),
        )
        run_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO policy_results "
            "(run_id, rule_key, status, actual_json, expected_json) "
            "VALUES (?, ?, ?, ?, ?)",
            [(run_id, *row) for row in rows],
        )
    print(f"Policy-Lauf gespeichert (run_id={run_id}, host={host}, rules={len(rows)})")
    return 0


def query_drift(conn: sqlite3.Connection, host: str) -> list[dict]:
    run_rows = conn.execute(
        "SELECT id, captured_at FROM runs "
        "WHERE kind = 'backup_manifest' AND host = ? "
        "ORDER BY captured_at DESC, id DESC LIMIT 2",
        (host,),
    ).fetchall()
    if len(run_rows) < 2:
        return []
    curr_id, prev_id = run_rows[0]["id"], run_rows[1]["id"]
    rows = conn.execute(
        """
        WITH prev_files AS (
            SELECT rel_path, sha256 FROM backup_files WHERE run_id = ?
        ),
        curr_files AS (
            SELECT rel_path, sha256 FROM backup_files WHERE run_id = ?
        )
        SELECT 'ADDED' AS change_type, c.rel_path AS rel_path,
               NULL AS old_sha256, c.sha256 AS new_sha256
        FROM curr_files c
        LEFT JOIN prev_files p ON p.rel_path = c.rel_path
        WHERE p.rel_path IS NULL
        UNION ALL
        SELECT 'REMOVED' AS change_type, p.rel_path AS rel_path,
               p.sha256 AS old_sha256, NULL AS new_sha256
        FROM prev_files p
        LEFT JOIN curr_files c ON c.rel_path = p.rel_path
        WHERE c.rel_path IS NULL
        UNION ALL
        SELECT 'MODIFIED' AS change_type, c.rel_path AS rel_path,
               p.sha256 AS old_sha256, c.sha256 AS new_sha256
        FROM curr_files c
        JOIN prev_files p ON p.rel_path = c.rel_path
        WHERE c.sha256 <> p.sha256
        ORDER BY change_type, rel_path
        """,
        (prev_id, curr_id),
    ).fetchall()
    return [dict(row) for row in rows]


def query_top_ssh(conn: sqlite3.Connection, min_total: int = 5) -> list[dict]:
    rows = conn.execute(
        """
        SELECT
            e.source_ip,
            SUM(e.failed_count) AS total_failed,
            COUNT(DISTINCT e.run_id) AS seen_in_runs,
            COUNT(DISTINCT r.host) AS affected_hosts,
            MAX(r.captured_at) AS last_seen
        FROM ssh_ip_events e
        JOIN runs r ON r.id = e.run_id
        GROUP BY e.source_ip
        HAVING total_failed >= ?
        ORDER BY total_failed DESC, e.source_ip ASC
        """,
        (min_total,),
    ).fetchall()
    return [dict(row) for row in rows]


def query_regressions(conn: sqlite3.Connection, host: str) -> list[dict]:
    rows = conn.execute(
        """
        WITH history AS (
            SELECT
                pr.rule_key,
                r.captured_at,
                pr.status,
                LAG(pr.status) OVER (
                    PARTITION BY pr.rule_key
                    ORDER BY r.captured_at, r.id
                ) AS prev_status
            FROM policy_results pr
            JOIN runs r ON r.id = pr.run_id
            WHERE r.kind = 'policy_check' AND r.host = ?
        )
        SELECT rule_key, prev_status, status, captured_at
        FROM history
        WHERE prev_status = 'PASS' AND status IN ('FAIL', 'REVIEW')
        ORDER BY captured_at DESC, rule_key ASC
        """,
        (host,),
    ).fetchall()
    return [dict(row) for row in rows]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SQLite-Verlaufsspeicher fuer Labs 03, 04 und 07."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="SQLite-Datenbank initialisieren")
    p_init.add_argument("--db", type=Path, required=True)

    for cmd, label in (
        ("ingest-manifest", "Lab-04-Manifest speichern"),
        ("ingest-ssh", "Lab-03-SSH-Protokoll speichern"),
        ("ingest-policy", "Lab-07-JSON-Prüfbericht speichern"),
    ):
        sp = sub.add_parser(cmd, help=label)
        sp.add_argument("input_file", type=Path)
        sp.add_argument("--db", type=Path, required=True)
        sp.add_argument("--host", required=True)
        sp.add_argument("--captured-at", default=None)

    p_drift = sub.add_parser("drift", help="Letzte zwei Backup-Snapshots vergleichen")
    p_drift.add_argument("--db", type=Path, required=True)
    p_drift.add_argument("--host", required=True)
    p_drift.add_argument("--json", action="store_true")

    p_ssh = sub.add_parser("top-ssh", help="Wiederkehrende SSH-Quellen aggregieren")
    p_ssh.add_argument("--db", type=Path, required=True)
    p_ssh.add_argument("--min-total", type=int, default=5)
    p_ssh.add_argument("--json", action="store_true")

    p_reg = sub.add_parser("regressions", help="PASS->FAIL-Rueckschritte finden")
    p_reg.add_argument("--db", type=Path, required=True)
    p_reg.add_argument("--host", required=True)
    p_reg.add_argument("--json", action="store_true")

    p_runs = sub.add_parser("runs", help="Gespeicherte Läufe auflisten")
    p_runs.add_argument("--db", type=Path, required=True)

    args = parser.parse_args()
    if args.command == "init":
        with connect_db(args.db):
            pass
        print(f"Datenbank bereit: {args.db}")
        return 0
    if args.command == "ingest-manifest":
        return ingest_manifest(args.db, args.input_file, args.host, args.captured_at)
    if args.command == "ingest-ssh":
        return ingest_ssh(args.db, args.input_file, args.host, args.captured_at)
    if args.command == "ingest-policy":
        return ingest_policy(args.db, args.input_file, args.host, args.captured_at)

    with connect_db(args.db) as conn:
        if args.command == "drift":
            items = query_drift(conn, args.host)
            if args.json:
                print(json.dumps(items, indent=2))
            else:
                if not items:
                    print("Kein Drift erkannt (oder weniger als zwei Snapshots).")
                for item in items:
                    print(f"[{item['change_type']:<8}] {item['rel_path']}")
            return 1 if items else 0
        if args.command == "top-ssh":
            items = query_top_ssh(conn, args.min_total)
            if args.json:
                print(json.dumps(items, indent=2))
            else:
                for item in items:
                    print(
                        f"{item['source_ip']:<16} total={item['total_failed']:<4} "
                        f"runs={item['seen_in_runs']} hosts={item['affected_hosts']} "
                        f"last={item['last_seen']}"
                    )
            return 0
        if args.command == "regressions":
            items = query_regressions(conn, args.host)
            if args.json:
                print(json.dumps(items, indent=2))
            else:
                if not items:
                    print("Keine PASS->FAIL/REVIEW-Rückschritte erkannt.")
                for item in items:
                    print(
                        f"{item['captured_at']}  {item['rule_key']}: "
                        f"{item['prev_status']} -> {item['status']}"
                    )
            return 1 if items else 0
        if args.command == "runs":
            rows = conn.execute(
                "SELECT id, kind, host, captured_at, source_path "
                "FROM runs ORDER BY captured_at DESC, id DESC"
            ).fetchall()
            for row in rows:
                print(
                    f"#{row['id']:<3} {row['kind']:<16} {row['host']:<16} "
                    f"{row['captured_at']}  {row['source_path']}"
                )
            return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
