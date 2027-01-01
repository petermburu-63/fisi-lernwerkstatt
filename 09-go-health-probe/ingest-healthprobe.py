#!/usr/bin/env python3
"""
Ingest healthprobe JSON output into 10-audit-history-sqlite/history_store.py

Usage:
  fisi-healthprobe -targets targets.json -json | python3 ingest-healthprobe.py \
      --db /var/lib/fisi/history.db --host $(hostname)
  # oder als systemd service mit ExecStart=... | python3 ingest-healthprobe.py ...
"""

import json
import sys
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Ingest healthprobe JSON into history_store")
    parser.add_argument("--db", required=True, help="Pfad zur SQLite-DB (history_store.py)")
    parser.add_argument("--host", required=True, help="Hostname/Label für diesen Runner")
    parser.add_argument("--captured-at", help="ISO8601 Zeitstempel (default: jetzt UTC)")
    args = parser.parse_args()

    # JSON von stdin lesen
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(f"FEHLER: Ungültiges JSON auf stdin: {e}", file=sys.stderr)
        return 2

    if not isinstance(data, dict) or "results" not in data:
        print("FEHLER: Erwartetes healthprobe JSON-Format mit 'results' Array", file=sys.stderr)
        return 2

    captured_at = args.captured_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    
    # Für jeden healthprobe-Result einen Eintrag in history_store.py ingest-ssh-ähnlich erstellen
    # Wir nutzen einen temporären JSON-File und rufen history_store.py ingest-policy (oder custom) auf
    # Einfacher: direkt history_store.py CLI nutzen falls es einen passenden ingest gibt
    
    history_store = Path(__file__).parent.parent / "10-audit-history-sqlite" / "history_store.py"
    if not history_store.exists():
        print(f"FEHLER: history_store.py nicht gefunden unter {history_store}", file=sys.stderr)
        return 2

    # Wir erstellen für jeden Check einen 'policy_run' ähnlichen Eintrag
    # und nutzen ingest-policy mit angepasstem JSON
    for r in data["results"]:
        policy_json = {
            "environment": args.host,
            "check_name": r["name"],
            "check_type": r["type"],
            "target": r["target"],
            "ok": r["ok"],
            "latency_ms": r["latency_ms"],
            "status_code": r.get("status_code"),
            "tls_days_remaining": r.get("tls_days_remaining"),
            "detail": r["detail"],
            "checked_at": r["checked_at"],
        }
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(policy_json, f)
            tmp_path = f.name
        
        try:
            cmd = [
                sys.executable, str(history_store), "ingest-policy", tmp_path,
                "--db", args.db,
                "--host", args.host,
                "--captured-at", captured_at,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"WARNUNG: ingest-policy fehlgeschlagen für {r['name']}: {result.stderr}", file=sys.stderr)
        finally:
            Path(tmp_path).unlink(missing_ok=True)
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
