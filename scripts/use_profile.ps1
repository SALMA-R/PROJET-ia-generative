param([ValidateSet('academic', 'light')][string]$Profile = 'light')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
& .\.venv\Scripts\python.exe -m maintidoc.core.profile $Profile
if ($LASTEXITCODE -ne 0) { throw 'Impossible de sauvegarder le profil.' }
Write-Output "Profil $Profile sauvegardé dans .env. Redémarrer uniquement FastAPI pour appliquer."
