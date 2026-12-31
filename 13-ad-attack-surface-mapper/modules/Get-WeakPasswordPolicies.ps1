function Get-WeakPasswordPolicies {
    param([object[]]$Users, [int]$Days, [datetime]$Now = (Get-Date))
    $cutoff = $Now.AddDays(-$Days)
    foreach ($u in $Users | Where-Object { $_.Enabled -and $_.PasswordNeverExpires }) {
        if (-not $u.PasswordLastSet) {
            New-AuditFinding 'Kennwort läuft nie ab' 'Mittel' $u.SamAccountName 'Änderungsdatum unbekannt'
        } elseif ($u.PasswordLastSet -lt $cutoff) {
            New-AuditFinding 'Kennwort läuft nie ab' 'Mittel' $u.SamAccountName ('Zuletzt geändert {0:yyyy-MM-dd}' -f $u.PasswordLastSet)
        }
    }
}
