@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" -m app.design.tuding.table "%CD%"
