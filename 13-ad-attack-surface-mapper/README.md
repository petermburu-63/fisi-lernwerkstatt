# AD Attack Surface Mapper

Lesende PowerShell-Prüfung für Active Directory zur Erkennung typischer Angriffsflächen.

## Prüfungen
- Inaktive Benutzer und Computer (Standard: 90 Tage)
- Neu hinzugefügte Domänen-Admins (30 Tage) und versteckte Admins über `primaryGroupID`
- Aktive Benutzer mit nie ablaufendem Kennwort, das älter als 365 Tage ist (oder ohne Änderungsdatum)

## Voraussetzungen
Windows mit PowerShell 5.1 oder neuer, RSAT (ActiveDirectory-Modul) und Domänenzugriff mit Leserechten. Für den Demo-Modus sind weder Domäne noch RSAT erforderlich.

## Nutzung
```powershell
.\Run-ADAudit.ps1 -Demo   # Erfundene Beispieldaten, ohne Domäne
.\Run-ADAudit.ps1 -Demo -OutputDir C:\Temp\ad-bericht   # Eigenes Ausgabeverzeichnis
.\Run-ADAudit.ps1         # Live-Prüfung gegen die Domäne
```

## Status und Grenzen
- Bisher nur im Demo-Modus getestet, noch nicht gegen eine echte Domäne.
- Verschachtelte Gruppen werden nicht geprüft.
- `lastLogonTimestamp` kann bis zu ca. 14 Tage nachhängen.
- Berichte in `output/` sind vertraulich und werden nicht eingecheckt.
- Nur mit ausdrücklicher Genehmigung einsetzen.
