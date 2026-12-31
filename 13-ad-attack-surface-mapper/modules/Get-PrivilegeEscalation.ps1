# Prüft direkte Änderungen an den Domänen-Admins (keine verschachtelten Gruppen).
function Get-PrivilegeEscalation {
    param([object[]]$MemberChanges, [object[]]$PrimaryGroupAdmins, [int]$Days, [datetime]$Now = (Get-Date))
    $cutoff = $Now.AddDays(-$Days)
    foreach ($c in $MemberChanges | Where-Object AttributeName -eq 'member') {
        $removed = $c.LastOriginatingDeleteTime -and $c.LastOriginatingDeleteTime.Year -gt 1601
        if (-not $removed -and $c.FirstOriginatingCreateTime -ge $cutoff) {
            New-AuditFinding 'Neuer Domänen-Admin' 'Hoch' $c.AttributeValue ('Hinzugefügt {0:yyyy-MM-dd}' -f $c.FirstOriginatingCreateTime)
        }
    }
    foreach ($u in $PrimaryGroupAdmins | Where-Object { $_ }) {
        New-AuditFinding 'Versteckter Admin' 'Hoch' $u.SamAccountName 'primaryGroupID = 512'
    }
}
