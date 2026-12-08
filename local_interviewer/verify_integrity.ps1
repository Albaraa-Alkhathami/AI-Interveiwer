param([switch]$AllowReadmeChange)
$ErrorActionPreference = 'Stop'
$rootPath = Split-Path $PSScriptRoot -Parent
$baseline = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'original-baseline.json') -Raw | ConvertFrom-Json
$changes = @()
foreach ($entry in $baseline) {
    $targetPath = Join-Path $rootPath $entry.path
    if (-not (Test-Path -LiteralPath $targetPath -PathType Leaf)) { $changes += $entry.path; continue }
    $currentHash = (Get-FileHash -LiteralPath $targetPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($currentHash -ne $entry.sha256) { $changes += $entry.path }
}
$knownPaths = @($baseline | ForEach-Object { $_.path })
$unexpected = @(Get-ChildItem -LiteralPath $rootPath -Recurse -Force -File | Where-Object { -not $_.FullName.StartsWith((Join-Path $rootPath '.git') + '\') -and -not $_.FullName.StartsWith($PSScriptRoot + '\') } | ForEach-Object { $_.FullName.Substring($rootPath.Length + 1).Replace('\','/') } | Where-Object { $_ -notin $knownPaths })
$unauthorized = @($changes | Where-Object { -not ($AllowReadmeChange -and $_ -eq 'README.md') })
$result = [PSCustomObject]@{ verified_at=(Get-Date).ToUniversalTime().ToString('o'); protected_files=$baseline.Count; changed_files=$changes; authorized_changes= @($changes | Where-Object { $AllowReadmeChange -and $_ -eq 'README.md' }); unexpected_files_outside_new_directory=$unexpected; passed=($unauthorized.Count -eq 0 -and $unexpected.Count -eq 0); excluded='Git administrative metadata only; README change permitted only with explicit switch' }
$result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'reports/integrity.json') -Encoding UTF8
if ($unauthorized.Count) { throw ('Integrity check failed: ' + ($unauthorized -join ', ')) }
if ($unexpected.Count) { throw ('Unexpected new files: ' + ($unexpected -join ', ')) }
Write-Output ('PASS: original files verified; authorized changes: ' + ($changes -join ', '))
