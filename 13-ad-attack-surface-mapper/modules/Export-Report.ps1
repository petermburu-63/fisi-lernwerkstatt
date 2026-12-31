function Export-Report {
    param([object[]]$Findings, [string]$OutputDir)
    if (-not $Findings) {
        Write-Host 'Keine Auffälligkeiten gefunden.' -ForegroundColor Green
        return
    }
    foreach ($f in $Findings | Sort-Object Schwere, Pruefung) {
        $color = if ($f.Schwere -eq 'Hoch') { 'Red' } else { 'Yellow' }
        Write-Host ('[{0}] {1}: {2} ({3})' -f $f.Schwere, $f.Pruefung, $f.Objekt, $f.Detail) -ForegroundColor $color
    }
    New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
    $path = Join-Path $OutputDir ('audit_{0:yyyyMMdd_HHmmss}.csv' -f (Get-Date))
    # Werte, die Excel als Formel lesen würde, entschärfen.
    $Findings | ForEach-Object {
        $row = [ordered]@{}
        foreach ($p in $_.PSObject.Properties) { $row[$p.Name] = $p.Value -replace '^([=+\-@])', '''$1' }
        [pscustomobject]$row
    } | Export-Csv -Path $path -Delimiter ';' -Encoding UTF8 -NoTypeInformation
    Write-Host "Bericht: $path"
}
