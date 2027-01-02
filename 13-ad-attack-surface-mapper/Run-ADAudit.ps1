<#
.SYNOPSIS
Nur lesende Sicherheitsprüfung für Active Directory.
.PARAMETER Demo
Läuft mit erfundenen Beispieldaten, ohne Domäne.
.PARAMETER OutputDir
Zielordner für den CSV-Bericht (Standard: output/ neben dem Skript).
#>
[CmdletBinding()]
param([switch]$Demo, [string]$OutputDir)
$ErrorActionPreference = 'Stop'

foreach ($m in Get-ChildItem (Join-Path $PSScriptRoot 'modules') -Filter *.ps1) { . $m.FullName }
$cfg = Get-Content (Join-Path $PSScriptRoot 'config/audit_thresholds.json') -Raw | ConvertFrom-Json

if ($Demo) {
    Write-Host '*** DEMO: erfundene Daten ***' -ForegroundColor Cyan
    $now = Get-Date
    $users = @(
        [pscustomobject]@{ SamAccountName = 'demo.alt'; Enabled = $true; LastLogonDate = $now.AddDays(-200); whenCreated = $now.AddDays(-900); PasswordNeverExpires = $false; PasswordLastSet = $now.AddDays(-200) }
        [pscustomobject]@{ SamAccountName = 'demo.svc'; Enabled = $true; LastLogonDate = $now.AddDays(-1); whenCreated = $now.AddDays(-900); PasswordNeverExpires = $true; PasswordLastSet = $now.AddDays(-700) }
    )
    $computers = @()
    $changes = @([pscustomobject]@{ AttributeName = 'member'; AttributeValue = 'CN=demo.neu,DC=demo,DC=local'; FirstOriginatingCreateTime = $now.AddDays(-3); LastOriginatingDeleteTime = $null })
    $hidden = @([pscustomobject]@{ SamAccountName = 'demo.hidden' })
} else {
    Initialize-Environment
    $domain = Get-ADDomain
    $dc = $domain.PDCEmulator
    $users = @(Get-ADUser -Server $dc -Filter * -Properties LastLogonDate, whenCreated, PasswordNeverExpires, PasswordLastSet)
    $computers = @(Get-ADComputer -Server $dc -Filter * -Properties LastLogonDate, whenCreated)
    # Über die SID, weil die Gruppe auf deutschen Systemen "Domänen-Admins" heißt.
    $group = Get-ADGroup -Server $dc -Identity "$($domain.DomainSID.Value)-512"
    $changes = @(Get-ADReplicationAttributeMetadata -Server $dc -Object $group.DistinguishedName -ShowAllLinkedValues)
    $hidden = @(Get-ADUser -Server $dc -LDAPFilter '(primaryGroupID=512)')
}

$findings = @(
    Get-StaleAccounts -Accounts (@($users) + @($computers)) -Days $cfg.staleDays
    Get-PrivilegeEscalation -MemberChanges $changes -PrimaryGroupAdmins $hidden -Days $cfg.privilegeChangeDays
    Get-WeakPasswordPolicies -Users $users -Days $cfg.passwordAgeDays
)
if (-not $OutputDir) { $OutputDir = Join-Path $PSScriptRoot 'output' }
Export-Report -Findings $findings -OutputDir $OutputDir
