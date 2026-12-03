$ErrorActionPreference = 'Stop'
Write-Host ("PSVersion=" + $PSVersionTable.PSVersion.ToString())
Write-Host ("PSEdition=" + $PSVersionTable.PSEdition)
$cmd = Get-Command Get-FileHash -ErrorAction SilentlyContinue
Write-Host ("Get-FileHash available=" + [bool]$cmd)
$mod = Get-Module -ListAvailable -Name Microsoft.PowerShell.Utility -ErrorAction SilentlyContinue
Write-Host ("Utility module listed=" + [bool]$mod)

$probe = Join-Path $env:TEMP "ft1-hash-probe.txt"
Set-Content -LiteralPath $probe -Value "ft1-monitor-hash-probe" -Encoding UTF8

# Dot-source only the function by extracting via scriptblock test
function Get-Sha256([string]$Path) {
    try {
        $c = Get-Command -Name Get-FileHash -ErrorAction SilentlyContinue
        if ($c) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
    } catch { }
    try {
        if (-not (Get-Module -Name Microsoft.PowerShell.Utility -ErrorAction SilentlyContinue)) {
            Import-Module Microsoft.PowerShell.Utility -ErrorAction SilentlyContinue | Out-Null
        }
        $c = Get-Command -Name Get-FileHash -ErrorAction SilentlyContinue
        if ($c) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
    } catch { }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = $null
    try {
        $stream = [System.IO.File]::OpenRead($Path)
        $hashBytes = $sha.ComputeHash($stream)
        $sb = New-Object System.Text.StringBuilder ($hashBytes.Length * 2)
        foreach ($b in $hashBytes) { [void]$sb.Append($b.ToString("x2")) }
        return $sb.ToString()
    } finally {
        if ($stream) { $stream.Dispose() }
        if ($sha -and $sha.PSObject.Methods['Dispose']) { $sha.Dispose() }
        elseif ($sha) { $sha.Clear() }
    }
}

$h = Get-Sha256 $probe
Write-Host ("sha256=" + $h)
Write-Host ("hash_ok=" + ($h -match '^[0-9a-f]{64}$'))
Remove-Item $probe -Force -ErrorAction SilentlyContinue
