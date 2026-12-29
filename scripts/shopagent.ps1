# Arranca o apaga el entorno de desarrollo: contenedores, backend y frontend.
# Uso: doble clic en start-shopagent.cmd o stop-shopagent.cmd, en la raíz.
param(
    [Parameter(Mandatory)][ValidateSet('start', 'stop')][string]$Action,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$vite = Join-Path $root 'frontend\node_modules\vite\bin\vite.js'
$logs = Join-Path $root 'logs'

function Test-Docker {
    # A través de cmd: PowerShell 5.1 trata como error lo que docker escribe en stderr.
    cmd /c 'docker info >nul 2>&1'
    return $LASTEXITCODE -eq 0
}

# Backend y frontend de este repositorio, reconocidos por la ruta de su ejecutable:
# los servidores de otros proyectos no coinciden.
function Get-ShopAgentProcess {
    Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'node.exe'" | Where-Object {
        $_.CommandLine -and (
            ($_.CommandLine.Contains($python) -and $_.CommandLine.Contains('uvicorn')) -or
            $_.CommandLine.Contains((Join-Path $root 'frontend\node_modules')))
    }
}

# Para un proceso y sus hijos (el recargador de uvicorn lanza otro proceso).
function Stop-Tree([int]$id) {
    cmd /c "taskkill /PID $id /T /F >nul 2>&1"
}

# Primer puerto libre desde el indicado, por si lo ocupa otro proyecto.
function Get-FreePort([int]$port) {
    $used = (Get-NetTCPConnection -State Listen).LocalPort
    while ($used -contains $port) { $port++ }
    return $port
}

# Lanza un servidor en segundo plano, sin ventana: sigue vivo al cerrar la de este script.
# Lo que escribe queda en logs/.
function Start-Server([string]$name, [string]$exe, [string]$arguments, [string]$folder) {
    Start-Process $exe $arguments -WorkingDirectory (Join-Path $root $folder) -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logs "$name.log") -RedirectStandardError (Join-Path $logs "$name.err.log")
}

function Wait-Url([string]$url, [string]$name, $process) {
    for ($i = 0; $i -lt 60 -and -not $process.HasExited; $i++) {
        try { Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2 | Out-Null; return } catch { Start-Sleep -Milliseconds 500 }
    }
    Get-Content (Join-Path $logs "$name*.log") -Tail 15 | Write-Host
    throw "El $name no ha arrancado (detalles en logs/)."
}

function Stop-ShopAgent {
    Write-Host 'Parando backend y frontend...' -ForegroundColor Cyan
    Get-ShopAgentProcess | ForEach-Object { Stop-Tree $_.ProcessId }

    if (Test-Docker) {
        Write-Host 'Parando PostgreSQL y Redis (los datos se conservan)...' -ForegroundColor Cyan
        docker compose --project-directory $root stop db redis
        if ($LASTEXITCODE -ne 0) { throw 'No se han podido parar los contenedores.' }
    }
    Write-Host "`nShopAgent apagado." -ForegroundColor Green
}

$started = @()
$ready = $false
try {
    if ($Action -eq 'stop') { Stop-ShopAgent; Start-Sleep -Seconds 3; exit 0 }

    # Si ya había algo en marcha (quizá a medias), se empieza de cero.
    Get-ShopAgentProcess | ForEach-Object { Stop-Tree $_.ProcessId }

    if (-not (Test-Path $python)) { throw 'Falta el entorno .venv: sigue "Cómo ejecutarlo" en el README.' }
    if (-not (Test-Path $vite)) { throw 'Faltan las dependencias del frontend: ejecuta npm install en frontend/.' }

    Write-Host 'Arrancando ShopAgent. No cierres esta ventana: lo hará sola al terminar.'
    if (-not (Test-Docker)) {
        Write-Host 'Abriendo Docker Desktop...' -ForegroundColor Cyan
        Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
        $limit = (Get-Date).AddMinutes(3)
        while (-not (Test-Docker)) {
            if ((Get-Date) -gt $limit) { throw 'Docker no ha arrancado en 3 minutos.' }
            Start-Sleep -Seconds 2
        }
    }

    Write-Host 'PostgreSQL y Redis...' -ForegroundColor Cyan
    docker compose --project-directory $root up -d --wait db redis
    if ($LASTEXITCODE -ne 0) { throw 'No se han podido arrancar los contenedores.' }

    Push-Location (Join-Path $root 'backend')
    try { & $python -m alembic upgrade head } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'Han fallado las migraciones.' }

    # Puertos propios, distintos de los habituales (8000 y 5173), para no chocar con
    # otros proyectos y que la dirección de la tienda sea siempre la misma.
    $apiPort = Get-FreePort 8010
    $webPort = Get-FreePort 5180
    $apiUrl = "http://127.0.0.1:$apiPort"
    $webUrl = "http://localhost:$webPort"

    Write-Host 'Backend y frontend...' -ForegroundColor Cyan
    New-Item -ItemType Directory -Force $logs | Out-Null
    $api = Start-Server 'backend' $python "-m uvicorn app.main:app --reload --port $apiPort" 'backend'
    $started += $api
    $env:API_URL = $apiUrl  # lo lee vite.config.ts para el proxy de /api
    $web = Start-Server 'frontend' 'node' "`"$vite`" --port $webPort --strictPort" 'frontend'
    $started += $web

    Wait-Url "$apiUrl/docs" 'backend' $api
    Wait-Url $webUrl 'frontend' $web

    Write-Host "`nTienda: $webUrl`nAPI:    $apiUrl/docs" -ForegroundColor Green
    Write-Host 'Ya puedes cerrar esta ventana. Para apagarlo todo: stop-shopagent.cmd'
    if (-not $NoBrowser) { Start-Process $webUrl }
    $ready = $true
    Start-Sleep -Seconds 5  # tiempo para leer el mensaje antes de que se cierre la ventana
}
catch {
    Write-Host "`n$_" -ForegroundColor Red
    exit 1
}
finally {
    # Si el arranque falla o se interrumpe con Ctrl+C, no queda ningún servidor suelto.
    if (-not $ready) { $started | ForEach-Object { Stop-Tree $_.Id } }
}
