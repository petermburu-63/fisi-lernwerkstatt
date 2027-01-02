from html import escape

STYLE = """body{font-family:system-ui,sans-serif;margin:2rem;background:#0f172a;color:#e2e8f0}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #334155;padding:.5rem;text-align:left}
.KRITISCH{color:#f87171}.HOCH{color:#fb923c}.MITTEL{color:#facc15}"""
CSP = "default-src 'none'; style-src 'unsafe-inline'"


def safe_text(value) -> str:
    """Steuerzeichen sichtbar machen, ohne deutsche Umlaute zu verstellen."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def text(alerts) -> str:
    if not alerts:
        return "Keine Auffälligkeiten."
    return "\n".join(
        f"[{safe_text(a.severity)}] {a.time:%d.%m. %H:%M:%S} {safe_text(a.ip)} "
        f"{safe_text(a.rule)}: {safe_text(a.detail)}"
        for a in alerts
    )


def html(alerts, total: int) -> str:
    rows = "".join(
        f"<tr><td class='{a.severity if a.severity in ('KRITISCH', 'HOCH', 'MITTEL') else ''}'>"
        f"{escape(a.severity)}</td><td>{a.time:%d.%m. %H:%M:%S}</td>"
        f"<td>{escape(a.ip)}</td><td>{escape(a.rule)} ({escape(a.technique)})</td>"
        f"<td>{escape(a.detail)}</td></tr>"
        for a in alerts
    )
    return (
        f"<!doctype html><html lang='de'><head><meta charset='utf-8'>"
        f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        f"<title>Logwache</title><style>{STYLE}</style></head><body>"
        f"<h1>Logwache-Bericht</h1><p>{total} Ereignisse, {len(alerts)} Alarme</p>"
        f"<table><tr><th>Stufe</th><th>Zeit</th><th>IP</th><th>Regel</th><th>Details</th></tr>"
        f"{rows}</table></body></html>"
    )
