@echo off
title Gabung Lembar GANCI
cd /d "%~dp0.."
echo Menggabungkan semua order ganci yang sudah siap ke lembar akrilik penuh...
".venv\Scripts\python.exe" -m app.design.ganci.batch --done DESIGN\GANCI\HASIL
pause
