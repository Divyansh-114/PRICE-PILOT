param([switch]$Install)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv-price-pilot/Scripts/python.exe'
if ($Install) {
    if (-not (Test-Path -LiteralPath $python)) {
        py -3.11 -m venv (Join-Path $root '.venv-price-pilot')
        if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 before running setup.' }
    }
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv pip install --python $python -r (Join-Path $root 'backend/requirements-dev.txt')
    } else {
        & $python -m pip install -r (Join-Path $root 'backend/requirements-dev.txt')
    }
    if ($LASTEXITCODE -ne 0) { throw 'Python dependencies could not be installed.' }
    npm.cmd --prefix (Join-Path $root 'frontend') ci
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependencies could not be installed.' }
}
if (-not (Test-Path -LiteralPath $python)) { throw 'Run this script with -Install first.' }
Push-Location $root
$process = $null
try {
    & $python -m alembic -c backend/alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Database migrations failed.' }
    $process = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000') -PassThru -WindowStyle Hidden
    $backendReady = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if ($process.HasExited) { throw 'The API exited during startup. Check port 8000 and the backend settings.' }
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 2
            if ($health.status -eq 'ok') { $backendReady = $true; break }
        } catch {
            Start-Sleep -Milliseconds 250
        }
    }
    if (-not $backendReady) { throw 'The API did not become ready on port 8000.' }
    npm.cmd --prefix frontend run dev -- --port 5173 --strictPort
} finally {
    if ($process -and -not $process.HasExited) { Stop-Process -Id $process.Id }
    Pop-Location
}
