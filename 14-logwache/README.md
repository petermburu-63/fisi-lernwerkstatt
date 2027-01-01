# Logwache

Erkennt SSH-Angriffe in Linux-Logs (`auth.log`) mithilfe gleitender Zeitfenster. Nutzt ausschließlich die Python-Standardbibliothek (Python 3.10+).

## Erkennung
Auswertung pro IP-Adresse in einem gleitenden Zeitfenster von 10 Minuten. Je Regel und IP wird höchstens ein Alarm pro Lauf ausgegeben.

| Regel | Auslöser | MITRE ATT&CK |
|---|---|---|
| Brute Force | 5 Fehlversuche innerhalb des Fensters | T1110.001 |
| Password Spraying | 4 verschiedene Benutzernamen innerhalb des Fensters | T1110.003 |
| Login nach Fehlversuchen | Erfolgreicher Login nach mindestens 5 Fehlversuchen im Fenster | T1110 |

## Nutzung
```bash
python -m logwache demo_auth.log --year 2026 --html bericht.html
python -m unittest discover -s tests -t .
```

Exit-Codes: `0` = keine Alarme, `1` = Alarme gefunden, `2` = Dateifehler.

## Sicherheit
- Benutzernamen sind vom Angreifer steuerbar: Die IP-Adresse wird am Zeilenende verankert und zusätzlich mit `ipaddress` validiert.
- HTML-Ausgaben werden maskiert und mit einer restriktiven Content-Security-Policy versehen.
- Steuerzeichen (z. B. Terminal-Escapes) in Benutzernamen werden in der Textausgabe sichtbar maskiert, Umlaute bleiben lesbar.

## Grenzen
- Erkennt nur OpenSSH-Passwort- und Schlüsselmeldungen (klassisches und ISO-Zeitformat).
- Keine Echtzeitüberwachung; verteilte Angriffe über viele IP-Adressen hinweg werden nicht erkannt.
- `demo_auth.log` enthält erfundene Daten.
