@echo off
set "ROOT=%~dp0"
set "NODE_DIR=%ROOT%tools\node"
powershell -NoProfile -Command "$env:PATH = '%NODE_DIR%' + ';' + $env:PATH; Set-Location '%ROOT%frontend'; & '%NODE_DIR%\npm.cmd' run dev"
