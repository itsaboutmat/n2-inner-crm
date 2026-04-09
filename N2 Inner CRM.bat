@echo off
setlocal
set "ROOT=%~dp0"
set "VENV=%ROOT%backend\.venv\Scripts"
set "NODE=%ROOT%tools\node\node.exe"
set "VITE=%ROOT%frontend\node_modules\vite\bin\vite.js"

echo.
echo  N2 Inner CRM - Iniciando...
echo.

:: Verifica dependencias
if not exist "%VENV%\python.exe" (
    echo  [ERRO] Ambiente Python nao encontrado.
    echo  Execute setup.bat primeiro.
    pause
    exit /b 1
)
if not exist "%NODE%" (
    echo  [ERRO] Node.js nao encontrado em tools\node\.
    pause
    exit /b 1
)

:: Inicia backend em janela separada
start "N2 Inner - Backend" /min cmd /c "cd /d "%ROOT%" && call "%VENV%\activate.bat" && python -m uvicorn backend.main:app --port 8000 2>&1"

:: Aguarda backend subir (3s)
echo  Aguardando backend...
timeout /t 3 /nobreak >nul

:: Inicia frontend em janela separada
start "N2 Inner - Frontend" /min cmd /c ""%NODE%" "%VITE%" --port 5173 --host localhost 2>&1" /d "%ROOT%frontend"

:: Aguarda frontend compilar (4s)
echo  Aguardando frontend...
timeout /t 4 /nobreak >nul

:: Abre o navegador
echo  Abrindo navegador...
start "" "http://localhost:5173"

echo.
echo  Servidores rodando. Feche esta janela para encerrar tudo.
echo  (Backend: http://localhost:8000  |  Frontend: http://localhost:5173)
echo.
pause

:: Ao fechar esta janela, mata os dois processos pelo titulo
taskkill /fi "WINDOWTITLE eq N2 Inner - Backend*" /t /f >nul 2>&1
taskkill /fi "WINDOWTITLE eq N2 Inner - Frontend*" /t /f >nul 2>&1
endlocal
