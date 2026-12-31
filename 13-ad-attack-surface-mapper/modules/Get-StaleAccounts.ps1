# LastLogonDate basiert auf lastLogonTimestamp und kann bis zu ca. 14 Tage nachhängen.
function Get-StaleAccounts {
    param([object[]]$Accounts, [int]$Days, [datetime]$Now = (Get-Date))
    $cutoff = $Now.AddDays(-$Days)
    foreach ($a in $Accounts | Where-Object Enabled) {
        $last = if ($a.LastLogonDate) { $a.LastLogonDate } else { $a.whenCreated }
        if ($last -lt $cutoff) {
            $text = if ($a.LastLogonDate) { 'Letzte Anmeldung {0:yyyy-MM-dd}' -f $last }
                    else { 'Nie angemeldet, erstellt {0:yyyy-MM-dd}' -f $last }
            New-AuditFinding 'Inaktives Konto' 'Mittel' $a.SamAccountName $text
        }
    }
}
