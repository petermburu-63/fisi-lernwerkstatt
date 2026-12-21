# 07-bsi-grundschutz-check

Schreibgeschützter Policy-Prüfer mit selbst erstellten Lernregeln, angelehnt an den BSI-Grundschutz++. Er vergleicht eine JSON-Richtlinie mit versionierten Regeln und verwendet die Zustände `PASS`, `FAIL` oder `REVIEW`. Die Regelkennungen `PORTFOLIO-*` sind eigene Übungskennungen und keine offiziellen BSI-Anforderungs-IDs.

Fehlende Werte werden als `REVIEW` gekennzeichnet. Der Gesamtbefehl endet mit `1`, bis die fehlenden Angaben manuell geprüft wurden.

## Ausführen

```bash
python3 check_orp4.py sample_policy_strong.json
python3 check_orp4.py sample_policy_weak.json
```

Dies ist eine Lernimplementierung und kein offizielles BSI-Prüfwerkzeug oder Zertifizierungsverfahren.

Beispielausgabe:

```text
[PASS  ] Mindestpasswortlänge >= 12 Zeichen
[FAIL  ] Kein pauschaler zeitgesteuerter Passwortwechsel
Gesamt: PASS=1  FAIL=7  REVIEW=0
```
