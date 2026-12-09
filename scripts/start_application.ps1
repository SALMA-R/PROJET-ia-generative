param([switch]$NoUi, [switch]$LocalQdrant)
$ErrorActionPreference = 'Stop'
# Encodage explicite des sous-processus Python sous Windows PowerShell 5.
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
$free = & $python -c "from maintidoc.core.resources import available_memory_gib; print(available_memory_gib())"
if ($LASTEXITCODE -ne 0 -or [double]$free -lt 1.5) {
    throw 'Moins de 1,5 Gio libres : ne pas démarrer les interfaces. Aucun modèle lancé.'
}
# Ce lanceur ouvre seulement les applications, sans Docker et sans modèle multimodal.
$env:MAINTIDOC_VLM_ENABLED = 'false'
$env:MAINTIDOC_MM_CLIP_ENABLED = 'false'
$env:MAINTIDOC_MM_RERANKER_ENABLED = 'false'
$env:MAINTIDOC_UI_DEMO_LOGIN = 'true'
$env:MAINTIDOC_APP_TELEGRAM_ENABLE = 'false'
if ($LocalQdrant) {
    $env:MAINTIDOC_QDRANT_LOCAL_PATH = 'data/private/qdrant-demo'
}
New-Item -ItemType Directory -Force -Path 'logs' | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
function Start-IfFree($port, $arguments, $name, $healthPath) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    if ($listener) {
        try {
            $existingResponse = Invoke-WebRequest -Uri "http://127.0.0.1:$port$healthPath" -UseBasicParsing -TimeoutSec 3
            if ($port -eq 8003 -and $LocalQdrant) {
                $existingMode = ($existingResponse.Content | ConvertFrom-Json).qdrant_mode
                if ($existingMode -ne 'local') {
                    throw 'Le backend actif utilise un autre mode. Arrêter ce backend avant de relancer -LocalQdrant.'
                }
            }
            Write-Host "$name : service existant réutilisé sur $port."
            return
        } catch { throw "Port $port occupé : vérifier le processus existant ; aucun doublon démarré." }
    }
    $task = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $projectRoot `
        -WindowStyle Hidden -PassThru -RedirectStandardOutput "logs/$name-$stamp.out.log" `
        -RedirectStandardError "logs/$name-$stamp.err.log"
    Write-Host "$name : PID $($task.Id), port $port, journaux logs/."
    $ready = $false
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            $null = Invoke-WebRequest -Uri "http://127.0.0.1:$port$healthPath" -UseBasicParsing -TimeoutSec 2
            $ready = $true
            break
        } catch { }
    }
    if (-not $ready) { throw "$name : contrôle HTTP en échec ; consulter logs/ avant toute relance." }
}
& $python scripts/setup_maintenance.py
if ($LASTEXITCODE -ne 0) { throw 'Échec initialisation des équipements fictifs.' }
Start-IfFree 8003 @('-m','uvicorn','maintidoc.api.full_app:app','--host','127.0.0.1','--port','8003','--workers','1') 'api-complete' '/maintenance/health'
if (-not $NoUi) {
    Start-IfFree 8503 @('-m','streamlit','run','src/maintidoc/ui/full_app.py','--server.address','127.0.0.1','--server.port','8503','--server.headless','true','--browser.gatherUsageStats','false') 'ui-complete' '/_stcore/health'
}
Write-Host 'Interface : http://127.0.0.1:8503 ; API : http://127.0.0.1:8003/docs'
Write-Host 'Aucun modèle chargé par le lanceur. Consultez Paramètres pour vérifier le RAG.'
