@echo off
title Agen TUDING
cd /d "%~dp0"
echo Agen TUDING berjalan. Taruh file order (.txt) ke ORDER_TUDING. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.tuding_agent --watch ORDER_TUDING --done HASIL_TUDING
pause
