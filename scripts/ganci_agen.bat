@echo off
title Agen GANCI
cd /d "%~dp0.."
echo Agen GANCI berjalan. Taruh folder order ganci ke DESIGN\GANCI\ORDER. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.ganci.agent --watch DESIGN\GANCI\ORDER --done DESIGN\GANCI\HASIL
pause
