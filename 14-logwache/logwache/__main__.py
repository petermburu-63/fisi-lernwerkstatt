import argparse
import sys
from datetime import date
from pathlib import Path

from .detect import detect
from .parser import parse
from .report import html, text


def main() -> int:
    ap = argparse.ArgumentParser(prog="logwache", description="Erkennt SSH-Angriffe in auth.log")
    ap.add_argument("logfile", type=Path)
    ap.add_argument("--year", type=int, default=date.today().year, help="Jahr für Zeilen ohne Jahresangabe")
    ap.add_argument("--html", type=Path, help="HTML-Bericht schreiben")
    args = ap.parse_args()
    try:
        with args.logfile.open(encoding="utf-8", errors="replace") as f:
            events = list(parse(f, args.year))
        alerts = detect(events)
        if args.html:
            args.html.write_text(html(alerts, len(events)), encoding="utf-8")
    except OSError as err:
        print(f"Fehler: {err}", file=sys.stderr)
        return 2
    print(f"{len(events)} Ereignisse gelesen")
    print(text(alerts))
    return 1 if alerts else 0


sys.exit(main())
