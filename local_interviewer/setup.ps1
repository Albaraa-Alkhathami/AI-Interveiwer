# Explicit one-time setup. Downloads public software, never user data or credentials.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue' # Windows PowerShell progress rendering makes large model downloads unnecessarily slow.
$basePath = $PSScriptRoot
$pythonPath = Join-Path $basePath 'runtime/python/python.exe'
New-Item -ItemType Directory -Force -Path (Join-Path $basePath 'runtime'),(Join-Path $basePath 'models'),(Join-Path $basePath 'cache'),(Join-Path $basePath 'reports') | Out-Null
function Get-VerifiedFile($url, $path, $expectedHash) {
    if (-not (Test-Path -LiteralPath $path)) {
        $downloadPath = $path + '.download'
        Invoke-WebRequest -Uri $url -OutFile $downloadPath
        if ((Get-FileHash -LiteralPath $downloadPath -Algorithm SHA256).Hash -ne $expectedHash) { throw 'Download hash mismatch. Installation stopped.' }
        Move-Item -LiteralPath $downloadPath -Destination $path
    }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expectedHash) { throw "Downloaded file did not match its recorded hash: $path" }
}
$zipPath = Join-Path $basePath 'runtime/python.zip'
Get-VerifiedFile 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip' $zipPath '8D3F33BE9EB810F23C102F08475AF2854E50484B8E4E06275E937BE61CE3D2FB'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    Expand-Archive -LiteralPath $zipPath -DestinationPath (Join-Path $basePath 'runtime/python')
    # Disable bytecode writes, including in subprocesses, without touching originals.
    @('python312.zip','.','Lib','../../backend','import site') | Set-Content -LiteralPath (Join-Path $basePath 'runtime/python/python312._pth') -Encoding ASCII
    New-Item -ItemType Directory -Force -Path (Join-Path $basePath 'runtime/python/Lib/site-packages') | Out-Null
    'import sys; sys.dont_write_bytecode = True' | Set-Content -LiteralPath (Join-Path $basePath 'runtime/python/Lib/site-packages/readonly.pth') -Encoding ASCII
}
& $pythonPath -B -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('pip') else 1)"
if ($LASTEXITCODE -ne 0) {
    Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile (Join-Path $basePath 'runtime/get-pip.py')
    & $pythonPath -B (Join-Path $basePath 'runtime/get-pip.py') --no-warn-script-location
    if ($LASTEXITCODE -ne 0) { throw 'pip bootstrap failed' }
}
# The portable distribution omits venv; pip-audit imports it even for --local.
$venvPath = Join-Path $basePath 'runtime/python/Lib/venv'
New-Item -ItemType Directory -Force -Path $venvPath | Out-Null
if (-not (Test-Path (Join-Path $venvPath '__init__.py'))) {
    Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/python/cpython/v3.12.8/Lib/venv/__init__.py' -OutFile (Join-Path $venvPath '__init__.py')
}
& $pythonPath -B -m pip install --no-warn-script-location -r (Join-Path $basePath 'requirements-lock.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
$revision = '5c38ec7c405ec4b44b94cc5a9bb96e735b38267a'
Get-VerifiedFile "https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$revision/onnx/model.onnx" (Join-Path $basePath 'models/model.onnx') '828E1496D7FABB79CFA4DCD84FA38625C0D3D21DA474A00F08DB0F559940CF35'
Get-VerifiedFile "https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$revision/tokenizer.json" (Join-Path $basePath 'models/tokenizer.json') 'D241A60D5E8F04CC1B2B3E9EF7A4921B27BF526D9F6050AB90F9267A1F9E5C66'
Write-Output 'Setup complete. Run start.ps1. Model indexing stays in the new cache directory.'
