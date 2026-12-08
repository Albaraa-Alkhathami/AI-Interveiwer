$ErrorActionPreference = 'Stop'
$basePath = $PSScriptRoot
$env:PYTHONDONTWRITEBYTECODE = '1'
$pythonPath = Join-Path $basePath 'runtime/python/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Missing isolated Python. First run: powershell -NoProfile -ExecutionPolicy Bypass -File .\local_interviewer\setup.ps1'
}
# Exactly one Python invocation. The server reuses a verified same-workspace
# instance, or selects another loopback port without stopping any program.
& $pythonPath -B (Join-Path $basePath 'backend/server.py') @args
exit $LASTEXITCODE
