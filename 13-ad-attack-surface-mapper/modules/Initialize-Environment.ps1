function Initialize-Environment {
    if (-not (Get-Module -ListAvailable -Name ActiveDirectory)) {
        throw 'Modul "ActiveDirectory" fehlt. Bitte RSAT installieren oder -Demo verwenden.'
    }
    Import-Module ActiveDirectory -ErrorAction Stop
}

function New-AuditFinding {
    param([string]$Pruefung, [ValidateSet('Hoch', 'Mittel')][string]$Schwere, [string]$Objekt, [string]$Detail)
    [pscustomobject]@{ Pruefung = $Pruefung; Schwere = $Schwere; Objekt = $Objekt; Detail = $Detail }
}
