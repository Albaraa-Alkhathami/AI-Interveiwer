[CmdletBinding()]
param(
    [ValidateRange(1,65535)][int]$Port = 8765,
    [ValidateRange(1,100)][int]$MaxRequests = 12,
    [string]$BaseUrl = 'https://api.groq.com/openai/v1',
    [string]$Model = 'openai/gpt-oss-20b',
    [switch]$UseEnvironmentKey,
    [switch]$DatasetOnly,
    [switch]$CheckAI
)
$ErrorActionPreference = 'Stop'
$pythonPath = Join-Path $PSScriptRoot 'runtime/python/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Run local_interviewer/setup.ps1 first. No key was requested.' }
if (-not $DatasetOnly) {
    if ($UseEnvironmentKey) {
        if (-not $env:OPENAI_API_KEY) { throw 'OPENAI_API_KEY is missing. Run again without -UseEnvironmentKey for masked input.' }
    } else {
        $secureInput = Read-Host 'Enter your Groq API key (hidden; never saved)' -AsSecureString
        try {
            if ($secureInput.Length -eq 0) { throw 'No key entered. Nothing was started.' }
            $env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secureInput).Password
        } finally { $secureInput.Dispose() }
    }
}
$env:OPENAI_BASE_URL = $BaseUrl
$env:OPENAI_MODEL = $Model
$env:OPENAI_PROVIDER = 'groq'
$env:OPENAI_REASONING_EFFORT = if ($Model -match 'gpt-oss') { 'low' } else { '' }
$env:INTERVIEW_AI_ENABLED = if ($DatasetOnly) { '0' } else { '1' }
$env:INTERVIEW_AI_MAX_REQUESTS = [string]$MaxRequests
Write-Host 'Groq server profile selected. Secrets remain in process environment only.'
if ($CheckAI) {
    & $pythonPath -B (Join-Path $PSScriptRoot 'backend/server.py') --check-ai
    exit $LASTEXITCODE
}
# Always use fresh settings: never silently reuse the old Gemini server/key.
& $pythonPath -B (Join-Path $PSScriptRoot 'backend/server.py') --port $Port --new-instance
exit $LASTEXITCODE
