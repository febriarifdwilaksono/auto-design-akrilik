@echo off
title Cek Manual Order
cd /d "%~dp0.."
echo Membuka halaman Cek Manual di browser... Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.ganci.review_app
pause
