@echo off
cd /d "%~dp0"
if exist "Policenauts_Launcher.exe" (
    start "" "Policenauts_Launcher.exe"
    exit /b
)
python launcher_policenauts.py
