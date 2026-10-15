$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if (Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue) {
        Write-Host 'A server is already running on port 8080.'
        Write-Host 'Open http://127.0.0.1:8080 in your browser.'
        Write-Host 'To start a new server in this window, stop the existing server first.'
        exit 0
    }

    $serverPython = Join-Path $PSScriptRoot 'env\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $serverPython)) {
        throw 'The Python environment is missing. Follow the first-time setup in readme.md.'
    }
    if (-not (Test-Path -LiteralPath 'react\build\static\app.js')) {
        throw 'The UI build is missing. Follow the UI build instructions in readme.md.'
    }

    Write-Host 'Starting the database...'
    & $serverPython setup_local.py
    if ($LASTEXITCODE -ne 0) {
        throw 'Database setup failed. The UI server was not started.'
    }

    Write-Host 'Starting ecomscraper at http://127.0.0.1:8080'
    Write-Host 'Keep this window open. Press Ctrl+C to stop the UI server.'
    & $serverPython main.py --port=8080
    if ($LASTEXITCODE -ne 0) {
        throw 'The UI server stopped with an error.'
    }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
} finally {
    Pop-Location
}
