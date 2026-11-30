param([switch]$InstallDev)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$venvPython = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    & py -3.13 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Création de .venv impossible : Python 3.13 requis.' }
}
& $venvPython -c 'import sys; assert sys.version_info[:2] == (3, 13), sys.version'
if ($LASTEXITCODE -ne 0) { throw 'Interpréteur incompatible dans .venv.' }
$requirementsFile = 'requirements/base.txt'
if ($InstallDev) { $requirementsFile = 'requirements/dev.txt' }
& $venvPython -m pip install -r $requirementsFile
if ($LASTEXITCODE -ne 0) { throw 'Installation des dépendances échouée.' }
& $venvPython scripts/check_environment.py
if ($LASTEXITCODE -ne 0) { throw 'Diagnostic de préparation échoué.' }
