@echo off
chcp 65001 >nul
title TechSolutions - Instalacion
cd /d "%~dp0"
echo ============================================================
echo   TechSolutions - Instalacion (solo la primera vez)
echo ============================================================
echo.

REM ---- 1. Python ------------------------------------------------
set PY=
py -3.12 --version >nul 2>&1 && set PY=py -3.12
if not defined PY py -3.13 --version >nul 2>&1 && set PY=py -3.13
if not defined PY py -3.11 --version >nul 2>&1 && set PY=py -3.11
if not defined PY python --version >nul 2>&1 && set PY=python
if not defined PY (
  echo [ERROR] Falta Python 3.12. Instalelo desde https://www.python.org/downloads/release/python-31210/
  echo         y marque la casilla "Add python.exe to PATH".
  pause & exit /b 1
)
echo [1/4] Python encontrado: %PY%

REM ---- 2. Entorno virtual y librerias ----------------------------
cd backend
if not exist .venv (
  %PY% -m venv .venv || (echo [ERROR] No se pudo crear el entorno virtual. & pause & exit /b 1)
)
echo [2/4] Instalando librerias (puede tardar 1-2 minutos)...
.venv\Scripts\python -m pip install --upgrade pip >nul
.venv\Scripts\pip install -r requirements.txt || (echo [ERROR] Fallo la instalacion de librerias. & pause & exit /b 1)

REM ---- 3. Archivo .env ------------------------------------------
if not exist .env copy .env.example .env >nul
echo [3/4] Configuracion creada en backend\.env

REM ---- 4. Base de datos MySQL ------------------------------------
cd ..
where mysql >nul 2>&1
if errorlevel 1 (
  echo.
  echo [AVISO] No se encontro MySQL en el PATH.
  echo         Se usara SQLite (base en un archivo, no requiere instalar nada).
  powershell -NoProfile -Command "(Get-Content backend\.env) -replace '^DATABASE_URL=mysql.*','DATABASE_URL=sqlite:///techsolutions.db' | Set-Content backend\.env"
  goto fin
)
echo [4/4] Creando la base de datos "techsolutions" en MySQL.
echo       Escriba la contrasena de root de MySQL y pulse Enter (no se vera mientras escribe):
mysql -u root -p < database\crear_bd.sql
if errorlevel 1 (
  echo [ERROR] No se pudo crear la base de datos. Revise la contrasena de root y vuelva a ejecutar INSTALAR.bat
  pause & exit /b 1
)

:fin
echo.
echo ============================================================
echo   LISTO. Ahora haga doble clic en INICIAR.bat
echo ============================================================
pause
