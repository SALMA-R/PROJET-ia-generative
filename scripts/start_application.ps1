param([switch]$NoUi, [switch]$LocalQdrant, [switch]$EnableTelegram)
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
$env:MAINTIDOC_APP_TELEGRAM_ENABLE = if ($EnableTelegram) { 'true' } else { 'false' }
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
            if ($port -eq 8003 -and $EnableTelegram) {
                $botState = Invoke-RestMethod -Uri 'http://127.0.0.1:8003/telegram/status' -TimeoutSec 3
                if (-not $botState.enabled) {
                    throw 'Le backend actif désactive Telegram. Le redémarrer explicitement pour appliquer -EnableTelegram.'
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
# Ollama est un service léger tant qu’aucune requête d’inférence n’est envoyée.
# Ne jamais lancer de pull ni charger de poids depuis ce lanceur.
$ollamaListener = Get-NetTCPConnection -State Listen -LocalPort 11434 -ErrorAction SilentlyContinue
if ($ollamaListener) {
    try {
        $null = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3
        Write-Host 'Ollama : service existant réutilisé, aucun modèle chargé par le lanceur.'
    } catch { Write-Warning 'Port 11434 occupé ; vérifier Ollama, aucun doublon démarré.' }
} else {
    $ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
    if ($ollamaCommand) {
        $env:OLLAMA_NUM_PARALLEL = '1'
        $env:OLLAMA_MAX_LOADED_MODELS = '1'
        $env:OLLAMA_KEEP_ALIVE = '0'
        $ollamaTask = Start-Process -FilePath $ollamaCommand.Source -ArgumentList 'serve' `
            -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput "logs/ollama-$stamp.out.log" `
            -RedirectStandardError "logs/ollama-$stamp.err.log"
        Write-Host "Ollama : PID $($ollamaTask.Id), démarrage sans téléchargement ni inférence."
    } else { Write-Warning 'Ollama absent : RAG génératif indisponible ; MCP et bibliothèque restent accessibles.' }
}
& $python scripts/setup_maintenance.py
if ($LASTEXITCODE -ne 0) { throw 'Échec initialisation des équipements fictifs.' }
Start-IfFree 8003 @('-m','uvicorn','maintidoc.api.full_app:app','--host','127.0.0.1','--port','8003','--workers','1') 'api-complete' '/maintenance/health'
if (-not $NoUi) {
    Start-IfFree 8503 @('-m','streamlit','run','src/maintidoc/ui/full_app.py','--server.address','127.0.0.1','--server.port','8503','--server.headless','true','--browser.gatherUsageStats','false') 'ui-complete' '/_stcore/health'
}
Write-Host 'Interface : http://127.0.0.1:8503 ; API : http://127.0.0.1:8003/docs'
Write-Host 'Aucun modèle chargé par le lanceur. Consultez Paramètres pour vérifier le RAG.'
