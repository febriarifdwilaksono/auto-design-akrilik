@echo off
title Agen TUDING
cd /d "%~dp0.."
echo Agen TUDING berjalan. Taruh file order ke DESIGN\TUDING\ORDER. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.tuding.agent --watch DESIGN\TUDING\ORDER --done DESIGN\TUDING\HASIL
pause
