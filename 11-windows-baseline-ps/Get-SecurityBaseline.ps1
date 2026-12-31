#Requires -Version 5.1
<#
.SYNOPSIS
    Read-only Windows / Active Directory baseline collector for Lab 07.
.DESCRIPTION
    Collects password policy, firewall profile state, SMB hardening, RDP/NLA,
    LLMNR, Defender status, and optional Active Directory summary without
    modifying system configuration. Output JSON aligns with check_orp4.py.
    Source is intentionally pure ASCII for Windows PowerShell 5.1 compatibility.
#>
[CmdletBinding()]
param(
    [string]$OutFile,
    [string]$SampleNetAccountsPath,
    [switch]$IncludeAD
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function ConvertFrom-NetAccountsOutput {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [AllowEmptyString()]
        [string[]]$Lines
    )

    $result = [ordered]@{
        min_password_length           = $null
        forced_periodic_expiry_days   = $null
        max_failed_attempts           = $null
    }

    foreach ($rawLine in $Lines) {
        if ($null -eq $rawLine) { continue }
        $line = $rawLine.Trim()
        if ($line -notmatch '^([^:]+):\s*(.+)$') { continue }
        $key = $Matches[1].Trim()
        $val = $Matches[2].Trim()

        if ($key -match '(?i)(?:Minimum password length|Minimale Kennwortl(?:\u00e4|ae)nge)') {
            if ($val -match '^\d+$') {
                $result.min_password_length = [int]$val
            }
        }
        elseif ($key -match '(?i)(?:Maximum password age|Maximales Kennwortalter)') {
            if ($val -match '^(?i)(?:Unlimited|Never|Unbegrenzt|Nie)$') {
                $result.forced_periodic_expiry_days = 0
            }
            elseif ($val -match '^\d+$') {
                $result.forced_periodic_expiry_days = [int]$val
            }
        }
        elseif ($key -match '(?i)(?:Lockout threshold|Sperrschwelle|Kontosperrungsschwelle)') {
            if ($val -match '^(?i)(?:Never|Nie)$') {
                $result.max_failed_attempts = 0
            }
            elseif ($val -match '^\d+$') {
                $result.max_failed_attempts = [int]$val
            }
        }
    }

    return [PSCustomObject]$result
}

function Get-RegistryDwordValue {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Name
    )

    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    try {
        $item = Get-ItemProperty -LiteralPath $Path -Name $Name -ErrorAction Stop
        return $item.$Name
    }
    catch {
        return $null
    }
}

function Get-FirewallProfileSummary {
    [CmdletBinding()]
    param()

    if (-not (Get-Command -Name 'Get-NetFirewallProfile' -ErrorAction SilentlyContinue)) {
        return $null
    }
    try {
        $profiles = Get-NetFirewallProfile -ErrorAction Stop | Sort-Object -Property Name
        $out = @()
        foreach ($p in $profiles) {
            $out += [ordered]@{
                name                  = [string]$p.Name
                enabled               = [bool]$p.Enabled
                default_inbound       = [string]$p.DefaultInboundAction
                default_outbound      = [string]$p.DefaultOutboundAction
            }
        }
        return $out
    }
    catch {
        return $null
    }
}

function Get-SmbHardeningSummary {
    [CmdletBinding()]
    param()

    if (-not (Get-Command -Name 'Get-SmbServerConfiguration' -ErrorAction SilentlyContinue)) {
        return $null
    }
    try {
        $cfg = Get-SmbServerConfiguration -ErrorAction Stop
        return [ordered]@{
            smb1_enabled               = [bool]$cfg.EnableSMB1Protocol
            smb2_enabled               = [bool]$cfg.EnableSMB2Protocol
            require_security_signature = [bool]$cfg.RequireSecuritySignature
            encrypt_data               = [bool]$cfg.EncryptData
        }
    }
    catch {
        return $null
    }
}

function Get-RdpAndLlmnrSummary {
    [CmdletBinding()]
    param()

    $denyTs = Get-RegistryDwordValue -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name 'fDenyTSConnections'
    $nla = Get-RegistryDwordValue -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name 'UserAuthentication'
    $llmnr = Get-RegistryDwordValue -Path 'HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\DNSClient' -Name 'EnableMulticast'

    return [ordered]@{
        rdp_connections_denied = if ($null -ne $denyTs) { ([int]$denyTs -eq 1) } else { $null }
        rdp_nla_required       = if ($null -ne $nla) { ([int]$nla -eq 1) } else { $null }
        llmnr_disabled_policy  = if ($null -ne $llmnr) { ([int]$llmnr -eq 0) } else { $null }
    }
}

function Get-DefenderSummary {
    [CmdletBinding()]
    param()

    if (-not (Get-Command -Name 'Get-MpComputerStatus' -ErrorAction SilentlyContinue)) {
        return $null
    }
    try {
        $st = Get-MpComputerStatus -ErrorAction Stop
        return [ordered]@{
            realtime_protection_enabled = [bool]$st.RealTimeProtectionEnabled
            antivirus_signature_age     = [int]$st.AntivirusSignatureAge
        }
    }
    catch {
        return $null
    }
}

function Get-ActiveDirectorySummary {
    [CmdletBinding()]
    param()

    if (-not (Get-Command -Name 'Get-ADDomain' -ErrorAction SilentlyContinue)) {
        return $null
    }
    try {
        $domain = Get-ADDomain -ErrorAction Stop
        $policy = Get-ADDefaultDomainPasswordPolicy -ErrorAction Stop
        # Well-known RID -512 matches Domain Admins across all AD locales (e.g. Domaenen-Admins).
        $domainAdminsSid = "$($domain.DomainSID.Value)-512"
        $adminMembers = @(Get-ADGroupMember -Identity $domainAdminsSid -ErrorAction Stop)

        $maxDays = if ($policy.MaxPasswordAge.TotalDays -le 0) {
            0
        }
        else {
            [int][Math]::Floor($policy.MaxPasswordAge.TotalDays)
        }

        return [ordered]@{
            domain_dns_root               = [string]$domain.DNSRoot
            domain_mode                   = [string]$domain.DomainMode
            domain_admins_count           = $adminMembers.Count
            min_password_length           = [int]$policy.MinPasswordLength
            forced_periodic_expiry_days   = $maxDays
            max_failed_attempts           = [int]$policy.LockoutThreshold
        }
    }
    catch {
        return $null
    }
}

function Build-BaselineReport {
    [CmdletBinding()]
    param(
        [string]$EnvironmentName,
        [Parameter(Mandatory = $true)]$PasswordPolicy,
        $FirewallProfiles,
        $SmbHardening,
        $RdpLlmnr,
        $Defender,
        $ActiveDirectory
    )

    $minLen = $PasswordPolicy.min_password_length
    $expiryDays = $PasswordPolicy.forced_periodic_expiry_days
    $lockout = $PasswordPolicy.max_failed_attempts
    $policySource = 'net_accounts'

    if ($null -ne $ActiveDirectory) {
        $minLen = $ActiveDirectory.min_password_length
        $expiryDays = $ActiveDirectory.forced_periodic_expiry_days
        $lockout = $ActiveDirectory.max_failed_attempts
        $policySource = 'ad_default_domain_policy'
    }

    $report = [ordered]@{
        environment = $EnvironmentName
    }
    if ($null -ne $minLen) { $report.min_password_length = $minLen }
    if ($null -ne $expiryDays) { $report.forced_periodic_expiry_days = $expiryDays }
    if ($null -ne $lockout) { $report.max_failed_attempts = $lockout }

    $report._raw_sources = [ordered]@{
        password_policy_source = $policySource
        platform               = if ($PSVersionTable.PSVersion.Major -ge 6) {
            [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
        }
        else {
            'Windows PowerShell 5.1'
        }
        net_accounts_parsed    = $PasswordPolicy
    }
    $report._windows_checks = [ordered]@{
        firewall_profiles = $FirewallProfiles
        smb_server        = $SmbHardening
        rdp_and_llmnr     = $RdpLlmnr
        defender          = $Defender
        active_directory  = $ActiveDirectory
    }
    $report._manual_review_required = @(
        'breached_password_check (verify Entra ID / AD banned-password filter)',
        'mfa_enabled_privileged (verify privileged account MFA enforcement)',
        'phishing_resistant_mfa_remote (verify FIDO2 / WHfB / VPN MFA policy)',
        'shared_admin_accounts (review built-in Administrator and Domain Admins RID -512)',
        'password_manager_approved (organizational IT policy)'
    )
    $report._notes = 'Draft generated read-only for Lab 07 (check_orp4.py). Verify effective GPOs with gpresult /r.'

    return [PSCustomObject]$report
}

if ($MyInvocation.InvocationName -ne '.') {
    $onWindows = ($PSVersionTable.PSVersion.Major -lt 6) -or $IsWindows
    $envName = if ($env:COMPUTERNAME) {
        $env:COMPUTERNAME
    }
    elseif ($env:HOSTNAME) {
        $env:HOSTNAME
    }
    else {
        'unknown'
    }

    $pwPolicy = [PSCustomObject]@{
        min_password_length         = $null
        forced_periodic_expiry_days = $null
        max_failed_attempts         = $null
    }

    if ($SampleNetAccountsPath) {
        if (-not (Test-Path -LiteralPath $SampleNetAccountsPath -PathType Leaf)) {
            Write-Error "Sample net accounts file not found: $SampleNetAccountsPath"
            exit 2
        }
        $lines = Get-Content -LiteralPath $SampleNetAccountsPath
        $pwPolicy = ConvertFrom-NetAccountsOutput -Lines $lines
    }
    elseif ($onWindows -and (Get-Command -Name 'net.exe' -ErrorAction SilentlyContinue)) {
        $lines = & net.exe accounts 2>$null
        if ($lines) {
            $pwPolicy = ConvertFrom-NetAccountsOutput -Lines $lines
        }
    }

    $fw = if ($onWindows) { Get-FirewallProfileSummary } else { $null }
    $smb = if ($onWindows) { Get-SmbHardeningSummary } else { $null }
    $rdp = if ($onWindows) { Get-RdpAndLlmnrSummary } else { $null }
    $def = if ($onWindows) { Get-DefenderSummary } else { $null }
    $ad = if ($onWindows -and $IncludeAD) { Get-ActiveDirectorySummary } else { $null }

    $report = Build-BaselineReport -EnvironmentName $envName `
        -PasswordPolicy $pwPolicy `
        -FirewallProfiles $fw `
        -SmbHardening $smb `
        -RdpLlmnr $rdp `
        -Defender $def `
        -ActiveDirectory $ad

    $json = $report | ConvertTo-Json -Depth 6
    if ($OutFile) {
        $parent = Split-Path -Path $OutFile -Parent
        if ($parent -and -not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($OutFile, $json + "`n", $utf8NoBom)
        Write-Host "Baseline draft written to $OutFile"
    }
    else {
        $json
    }
}
