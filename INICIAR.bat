@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist backend\.venv (
  echo Primero ejecute INSTALAR.bat
  pause & exit /b 1
)
echo Iniciando TechSolutions...
start "TechSolutions - Backend (API)" cmd /k "cd /d %~dp0backend && .venv\Scripts\python run.py"
start "TechSolutions - Frontend" cmd /k "cd /d %~dp0frontend && ..\backend\.venv\Scripts\python -m http.server 5500"
timeout /t 6 /nobreak >nul
start "" http://localhost:5500
echo.
echo Sistema iniciado. NO cierre las dos ventanas negras mientras lo use.
echo Para terminar use DETENER.bat
timeout /t 5 >nul
