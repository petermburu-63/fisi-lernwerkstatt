# 07-bsi-grundschutz-check

Schreibgeschützter Policy-Prüfer in Anlehnung an die Prinzipien des BSI-IT-Grundschutzes, Baustein ORP.4. Er vergleicht eine JSON-Richtlinie mit versionierten Regeln und verwendet die Zustände `PASS`, `FAIL` oder `REVIEW`.

Fehlende Werte werden als `REVIEW` gekennzeichnet. Der Gesamtbefehl endet mit `1`, bis die fehlenden Angaben manuell geprüft wurden.

## Ausführen

```bash
python3 check_orp4.py sample_policy_strong.json
python3 check_orp4.py sample_policy_weak.json
```

Dies ist eine Lernimplementierung und kein offizielles BSI-Prüfwerkzeug oder Zertifizierungsverfahren.

Beispielausgabe:

```text
[PASS  ] Mindestpasswortlaenge >= 12 Zeichen
[FAIL  ] Kein pauschaler zeitgesteuerter Passwortwechsel
Gesamt: PASS=1  FAIL=7  REVIEW=0
```
