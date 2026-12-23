@echo off
cd /d "%~dp0"
if exist "tools\Policenauts_Patcher.exe" (
    "tools\Policenauts_Patcher.exe"
) else (
    python tools\patcher_policenauts.py
)
pause
