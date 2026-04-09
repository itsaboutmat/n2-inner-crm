@echo off
setlocal

set "ROOT=%~dp0"
set "PYTHON=%ROOT%tools\python\python.exe"
set "NODE_DIR=%ROOT%tools\node"
set "VENV=%ROOT%backend\.venv"

echo.
echo === [1/3] Criando ambiente virtual Python ===
if not exist "%VENV%" (
    "%PYTHON%" -m virtualenv "%VENV%"
)

echo.
echo === [2/3] Instalando dependencias do backend ===
call "%VENV%\Scripts\activate.bat"
pip install -r "%ROOT%backend\requirements.txt"
call "%VENV%\Scripts\deactivate.bat"

echo.
echo === [3/3] Instalando dependencias do frontend ===
powershell -NoProfile -Command "$env:PATH = '%NODE_DIR%' + ';' + $env:PATH; Set-Location '%ROOT%frontend'; & '%NODE_DIR%\npm.cmd' install"

echo.
echo === Pronto! ===
echo Use start-backend.bat e start-frontend.bat para iniciar os servidores.
echo.
pause
