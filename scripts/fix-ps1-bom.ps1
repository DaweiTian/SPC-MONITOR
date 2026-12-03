# Re-encode PowerShell scripts that contain Chinese literals to UTF-8 with BOM
# so Windows PowerShell 5.1 (powershell.exe) does not misread them as ANSI/GBK.
$root = Split-Path $PSScriptRoot -Parent
$targets = @(
    (Join-Path $root 'scripts\make-patch.ps1'),
    (Join-Path $root 'package.ps1')
)
foreach ($path in $targets) {
    if (-not (Test-Path -LiteralPath $path)) {
        Write-Host ("MISSING " + $path)
        continue
    }
    # Read as UTF-8 (current file content is UTF-8 without BOM from our editor)
    $text = [System.IO.File]::ReadAllText($path, [System.Text.UTF8Encoding]::new($false))
    [System.IO.File]::WriteAllText($path, $text, [System.Text.UTF8Encoding]::new($true))
    $bom = [System.IO.File]::ReadAllBytes($path)[0..2]
    $ok = ($bom[0] -eq 0xEF -and $bom[1] -eq 0xBB -and $bom[2] -eq 0xBF)
    Write-Host ("BOM=$ok  " + $path)
    # Verify Chinese literal decodes correctly
    if ($text.Contains('过程SPC监控平台')) {
        Write-Host ("  Chinese literal OK: 过程SPC监控平台")
    } else {
        Write-Host ("  WARNING: Chinese literal not found in " + $path)
    }
}
