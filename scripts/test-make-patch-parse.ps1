$root = Split-Path $PSScriptRoot -Parent
$errs = $null
$null = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'scripts\make-patch.ps1'), [ref]$null, [ref]$errs)
if ($errs -and $errs.Count -gt 0) {
    foreach ($e in $errs) { Write-Host $e.ToString() }
    Write-Host 'PARSE_FAIL'
    exit 1
}
Write-Host 'PARSE_OK'

$probe = Join-Path $env:TEMP 'ft1-hash-probe2.txt'
Set-Content -LiteralPath $probe -Value 'probe'
$sha = [System.Security.Cryptography.SHA256]::Create()
$fs = [System.IO.File]::OpenRead($probe)
$bytes = $sha.ComputeHash($fs)
$fs.Close()
$hex = ''
foreach ($b in $bytes) { $hex += $b.ToString('x2') }
Write-Host ('fallback_hash_ok=' + ($hex -match '^[0-9a-f]{64}$'))
Remove-Item $probe -Force -ErrorAction SilentlyContinue
