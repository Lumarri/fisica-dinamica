$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Split-Path -Parent $PSScriptRoot)
& py -3 scripts/prepare_env.py build
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar .venv-build. Comprueba MSVC y Windows SDK.' }
$DynamisPython = Join-Path (Get-Location) '.venv-build\Scripts\python.exe'
& $DynamisPython -m PyInstaller --noconfirm --clean Dynamis.spec
if ($LASTEXITCODE -ne 0) { throw 'La compilacion no se completo.' }
$check = Start-Process -FilePath 'dist\Dynamis.exe' -ArgumentList '--smoke-test','build-smoke','--require-native' -Wait -PassThru
if ($check.ExitCode -ne 0) { throw 'Fallo la verificacion del motor C++ empaquetado.' }
Write-Host 'Ejecutable verificado en dist\Dynamis.exe'
