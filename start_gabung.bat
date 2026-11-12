@echo off
title Gabung Lembar GANCI
cd /d "%~dp0"
echo Menggabungkan semua order ganci yang sudah siap ke lembar akrilik penuh...
".venv\Scripts\python.exe" -m app.design.batch --done HASIL_GANCI
pause
