"""Orchestriert die Labs 12 bis 14 und fasst ihre Ergebnisse in einem HTML-Bericht zusammen."""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RANK = {"KRITISCH": 0, "HOCH": 1, "MITTEL": 2}
MODULE_NAMES = ("DSGVO", "AD", "SSH")
KIND_LABELS = {"Iban": "IBAN", "SteuerId": "Steuer-ID", "Email": "E-Mail"}


def finding(lab, severity, obj, detail):
    return {"lab": lab, "severity": severity.upper(), "object": obj, "detail": detail}


def run(cmd, ok=(0,), cwd=None):
    p = subprocess.run(cmd, check=False, capture_output=True, text=True, errors="replace", cwd=cwd)
    if p.returncode not in ok:
        raise RuntimeError((p.stderr or p.stdout).strip()[-300:] or f"Exit-Code {p.returncode}")
    return p


def pii(target: Path):
    if not target.exists():
        raise RuntimeError(f"Scan-Pfad nicht gefunden: {target}")
    base = ROOT / "12-dsgvo-pii-sentinel"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "pii.json"
        exe = "dsgvo-pii-sentinel.exe" if sys.platform == "win32" else "dsgvo-pii-sentinel"
        binary = base / "target" / "release" / exe
        if binary.is_file():
            cmd = [str(binary), str(target), "--format", "json", "--output", str(out)]
        else:
            cargo = shutil.which("cargo")
            if not cargo:
                raise RuntimeError("Weder Release-Binary noch Cargo gefunden")
            cmd = [cargo, "run", "-q", "--locked", "--manifest-path", str(base / "Cargo.toml"),
                   "--", str(target), "--format", "json", "--output", str(out)]
        run(cmd, ok=(0, 1))
        data = json.loads(out.read_text(encoding="utf-8"))
        # Nur Dateinamen, keine vollständigen Verzeichnispfade (könnten selbst PII enthalten).
        return [finding("DSGVO", "HOCH", f"{Path(f['file']).name}:{f['line']}",
                        f"{KIND_LABELS.get(f['kind'], f['kind'])}: {f['redacted']}")
                for f in data]


def ad(demo: bool):
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise RuntimeError("PowerShell nicht gefunden")
    script = ROOT / "13-ad-attack-surface-mapper" / "Run-ADAudit.ps1"
    # Eigener temporärer Ordner: keine alten Berichte lesen, keine vertraulichen Dateien liegen lassen.
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
               "-OutputDir", tmp]
        if demo:
            cmd.append("-Demo")
        run(cmd)
        found = []
        for path in sorted(Path(tmp).glob("*.csv")):
            with path.open(encoding="utf-8-sig", newline="") as f:
                found += [finding("AD", r["Schwere"], r["Objekt"], f"{r['Pruefung']}: {r['Detail']}")
                          for r in csv.DictReader(f, delimiter=";")]
        return found


def logs(logfile: Path, year: int):
    log_dir = str(ROOT / "14-logwache")
    if log_dir not in sys.path:
        sys.path.insert(0, log_dir)
    from logwache.detect import detect
    from logwache.parser import parse

    with logfile.open(encoding="utf-8", errors="replace") as f:
        events = list(parse(f, year))
    if not events:
        # Konservativ: leere/unpassende Datei darf nicht als "0 Treffer = sauber" erscheinen.
        raise RuntimeError("Keine SSH-Ereignisse erkannt")
    return [finding("SSH", a.severity, a.ip, f"{a.rule}: {a.detail}") for a in detect(events)]


def collect(checks):
    """Ein ausgefallenes Lab darf nie wie ein sauberes Ergebnis aussehen."""
    findings, status = [], {}
    for name, check in checks.items():
        try:
            result = check()
            findings += result
            status[name] = f"{len(result)} Treffer"
        except Exception as err:  # noqa: BLE001 - ein Modulfehler darf die anderen nicht stoppen
            status[name] = f"NICHT GEPRÜFT: {err}"
    return sorted(findings, key=lambda f: RANK.get(f["severity"], 9)), status


def render(findings, status, demo: bool) -> str:
    cards = "".join(f"<div class='card'><b>{escape(k)}</b><br>{escape(v)}</div>" for k, v in status.items())
    if findings:
        rows = "".join(
            "<tr>" + "".join(
                f"<td class='{f['severity'] if f['severity'] in RANK else ''}'>{escape(f[k])}</td>"
                for k in ("severity", "lab", "object", "detail")
            ) + "</tr>"
            for f in findings
        )
    else:
        rows = "<tr><td colspan='4'>Keine Befunde in den geprüften Bereichen.</td></tr>"
    note = "<p><b>DEMO: erfundene Daten</b></p>" if demo else ""
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Leitstand</title>
<style>body{{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:2rem}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap}}.card{{background:#1e293b;padding:1rem;border-radius:8px}}
table{{border-collapse:collapse;width:100%;margin-top:1rem}}td,th{{padding:.5rem;border-bottom:1px solid #334155;text-align:left}}
.KRITISCH{{color:#f87171}}.HOCH{{color:#fb923c}}.MITTEL{{color:#facc15}}</style></head><body>
<h1>Leitstand</h1><p>{datetime.now():%d.%m.%Y %H:%M} · {len(findings)} Befunde</p>{note}
<div class="cards">{cards}</div>
<table><tr><th>Stufe</th><th>Lab</th><th>Objekt</th><th>Details</th></tr>{rows}</table></body></html>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Zentrales Dashboard für die Labs 12–14. Ohne Optionen läuft die Demo.")
    ap.add_argument("--scan", type=Path, help="Verzeichnis für die DSGVO-Prüfung (Lab 12)")
    ap.add_argument("--log", type=Path, help="auth.log für die SSH-Prüfung (Lab 14)")
    ap.add_argument("--ad", action="store_true", help="echte AD-Prüfung (Lab 13, statt Demo)")
    ap.add_argument("--year", type=int, default=date.today().year, help="Jahr für Syslog-Zeilen ohne Jahresangabe")
    ap.add_argument("--out", type=Path, default=Path("leitstand.html"), help="Zielpfad des HTML-Berichts")
    a = ap.parse_args(argv)
    demo = not (a.scan or a.log or a.ad)
    checks = {}
    if demo or a.scan:
        checks["DSGVO"] = lambda: pii(a.scan or ROOT / "15-leitstand/demo")
    if demo or a.ad:
        checks["AD"] = lambda: ad(demo)
    if demo or a.log:
        checks["SSH"] = lambda: logs(a.log or ROOT / "14-logwache/demo_auth.log", 2026 if demo else a.year)
    findings, selected_status = collect(checks)
    # Nicht ausgewählte Bereiche sichtbar machen, ohne sie als Fehler zu werten.
    status = {name: selected_status.get(name, "NICHT AUSGEWÄHLT") for name in MODULE_NAMES}
    try:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(render(findings, status, demo), encoding="utf-8")
    except OSError as err:
        print(f"Fehler beim Schreiben des Berichts: {err}", file=sys.stderr)
        return 2
    for name, state in status.items():
        print(f"{name}: {state}")
    print(f"Bericht: {a.out}")
    if any(s.startswith("NICHT GEPRÜFT") for s in status.values()):
        return 2
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
