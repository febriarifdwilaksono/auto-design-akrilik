@echo off
title Agen GANCI
cd /d "%~dp0"
echo Agen GANCI berjalan. Taruh folder order ganci ke ORDER_GANCI. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.agent --watch ORDER_GANCI --done HASIL_GANCI
pause
