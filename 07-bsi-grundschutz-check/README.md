# 07-bsi-grundschutz-check

Fail-closed policy checker modeled on BSI IT-Grundschutz ORP.4 principles. It compares a JSON policy against versioned rules and uses `PASS`, `FAIL`, or `REVIEW` states.

Missing values are marked `REVIEW`, and the overall command exits with `1` until they are verified manually.

## Run

```bash
python3 check_orp4.py sample_policy_strong.json --lang en
python3 check_orp4.py sample_policy_weak.json --lang de
```

This is an educational implementation, not an official BSI audit or certification tool.

## Kurzbeschreibung (Deutsch)

Schlankes Policy-as-Code-Prüfwerkzeug in Anlehnung an BSI IT-Grundschutz ORP.4. Fehlende Nachweise werden mit Fail-Closed-Prinzip als `REVIEW` behandelt und müssen manuell bestätigt werden.
