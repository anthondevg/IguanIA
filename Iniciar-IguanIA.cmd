@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
if exist ".venv\Scripts\python.exe" goto dependencies

set "PY=python"
if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
"%PY%" -m venv .venv || goto failed
:dependencies
".venv\Scripts\python.exe" -c "import openai,fastapi,uvicorn,psycopg,sqlalchemy,alembic,pgvector,websockets" 2>nul && goto frontend
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed

:frontend
if exist "dist\index.html" goto launch
call npm ci || goto failed
call npm run build || goto failed

:launch
".venv\Scripts\python.exe" launch.py
if not errorlevel 1 exit /b 0
:failed
echo Revisa los requisitos y los pasos de instalacion en README.md.
pause
exit /b 1
