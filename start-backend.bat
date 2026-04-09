@echo off
set "ROOT=%~dp0"
call "%ROOT%backend\.venv\Scripts\activate.bat"
cd /d "%ROOT%"
python -m uvicorn backend.main:app --reload --port 8000
