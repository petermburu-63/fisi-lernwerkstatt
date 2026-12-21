# 06-toolchain-inventory

Lab 06 enthält zwei lesende Systemprüfungen: eine Python-Prüfung verfügbarer Werkzeuge und C-/Bash-Sammler für ausgewählte lokale Passwort- und SSH-Einstellungen.

Die erzeugte JSON-Datei kann mit `07-bsi-grundschutz-check/check_orp4.py` geprüft werden, sobald die benötigten Richtlinienfelder vorhanden sind.

## Verfügbarkeit der Werkzeuge prüfen

```bash
python3 check_tools.py
```

Die Ausgabe zeigt jedes ausgewählte Werkzeug und den Pfad zur ausführbaren Datei. Ist ein Werkzeug nicht verfügbar, steht dort `nicht installiert`. Das Skript führt die Werkzeuge nicht aus.

## Ausgewählte Richtlinien exportieren

Die C- und Bash-Varianten lesen `/etc/login.defs` sowie die globale SSH-Konfiguration einschließlich passender Dateien in `sshd_config.d`. Beide geben einen JSON-Entwurf auf der Standardausgabe aus und unterstützen alternative Eingabepfade für lokale Tests.

```bash
make
./export_policy > draft_policy.json

# Oder die Bash-Variante verwenden
bash export_policy.sh > draft_policy.json
```

Beide Varianten können statt der echten Systemkonfiguration mit den synthetischen Testdateien unter `fixtures/` geprüft werden:

```bash
./export_policy \
  --login-defs ./fixtures/login.defs \
  --sshd-config ./fixtures/sshd_config \
  --sshd-dir ./fixtures/sshd_config.d
```

Die Vergleichs- und Regressionstests werden wie folgt ausgeführt:

```bash
cd 06-toolchain-inventory
make test
# Alternativ: python3 -m unittest -v test_export_policy.py
```

Die Tests decken unter anderem Include-Dateien, Match-Blöcke in Haupt- und Drop-in-Dateien, versteckte Dateien, führende Nullen, ungültige und übergroße Zahlen, zusätzliche Tokens, lange Zeilen sowie CRLF-Zeilenenden ab. Die C- und Bash-Ausgaben werden dabei auf identische JSON-Daten verglichen.

Die Ausgabe ist ein Entwurf zur manuellen Prüfung und kein vollständiger Bericht über die effektive Konfiguration. OpenSSH enthält weitere Regeln. Prüfen Sie die aktive Konfiguration deshalb nach Möglichkeit mit `sshd -T`. Behandeln Sie erzeugte Richtlinieninformationen als sensibel und veröffentlichen Sie sie erst nach einer Prüfung.

Ist `MaxAuthTries` nicht ausdrücklich gesetzt, gibt OpenSSH standardmäßig `6` an. Dieser Wert erfüllt deshalb die Lab-07-Regel `[1, 5]` nicht und führt zu einer Abweichung. Die Zusammenfassung enthält sowohl den berechneten Wert als auch den Rohwert `MaxAuthTries_explicit`.

Beispielausgabe:

```text
"min_password_length": 12,
"forced_periodic_expiry_days": 0,
"max_failed_attempts": 4
```
