@echo off
taskkill /FI "WINDOWTITLE eq TechSolutions - Backend (API)*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq TechSolutions - Frontend*" /T /F >nul 2>&1
echo TechSolutions detenido.
timeout /t 3 >nul
