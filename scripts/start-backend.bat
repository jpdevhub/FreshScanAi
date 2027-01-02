@echo off
:: Starts the FastAPI backend using the project venv (includes PyTorch).
:: Called by npm run dev via concurrently on Windows.
cd /d "%~dp0\..\backend"

if not exist "%~dp0\..\.venv\Scripts\python.exe" (
  echo [ERROR] Python venv not found at .venv\Scripts\python.exe
  echo Please run "sh scripts/dev-setup.sh" in Git Bash first.
  exit /b 1
)

"%~dp0\..\.venv\Scripts\python.exe" -m uvicorn main:app --reload --port 8000