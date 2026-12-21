# 11-windows-baseline-ps

Schreibgeschützter PowerShell-Sammler für Windows-Clients, Windows Server und optional Active Directory. Die erzeugte JSON-Ausgabe nutzt dieselben Kernfelder wie Lab 06 (`min_password_length`, `forced_periodic_expiry_days`, `max_failed_attempts`) und kann direkt an **Lab 07** (`check_orp4.py`) übergeben werden.

## Besonderheiten

- **Keine Systemänderungen:** Nur lesende Abfragen (`net accounts`, `Get-NetFirewallProfile`, `Get-SmbServerConfiguration`, `Get-MpComputerStatus`, Registrierungswerte, optional `Get-ADDomain` / `Get-ADDefaultDomainPasswordPolicy`).
- **Sprachunabhängiges AD-Mapping:** Mitglieder der Domänen-Admins werden über die feste Well-Known-RID **`-512`** (`<DomainSID>-512`) ermittelt — funktioniert also auf englischen (`Domain Admins`) und deutschen (`Domänen-Admins`) Domänencontrollern.
- **Deutsch & Englisch bei `net accounts`:** Der Parser erkennt sowohl englische als auch deutsche Feldnamen (`Unlimited`/`Unbegrenzt`, `Never`/`Nie`).
- **Reines ASCII im Skript:** Vermeidet das bekannte UTF-8-ohne-BOM-Problem unter Windows PowerShell 5.1.

## Ausführen

```powershell
# Windows 10/11 oder Server (nur lokal, ohne AD)
pwsh -File ./Get-SecurityBaseline.ps1 -OutFile ../windows_baseline.json

# Auf Domänencontroller / Admin-Workstation mit installiertem RSAT-AD-Modul
pwsh -File ./Get-SecurityBaseline.ps1 -IncludeAD -OutFile ../windows_baseline.json

# Parser auch unter Linux/macOS mit Beispieldatei prüfen
pwsh -File ./Get-SecurityBaseline.ps1 -SampleNetAccountsPath ./sample_net_accounts.txt

# Mit Lab 07 prüfen
python3 ../07-bsi-grundschutz-check/check_orp4.py ../windows_baseline.json --lang de
```

## Pester-Tests

```powershell
Invoke-Pester -Path ./Get-SecurityBaseline.Tests.ps1 -Output Detailed
```

Hinweis: `Get-SecurityBaseline.ps1` wird auf GitHub Actions (`ubuntu-latest` mit vorinstalliertem `pwsh`) syntaktisch per PowerShell-AST, mit `PSScriptAnalyzer` sowie mit Pester geprüft.
