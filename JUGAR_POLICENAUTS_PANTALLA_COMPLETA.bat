@echo off
cd /d "%~dp0"
set "PSX_HLE_SCHEDULER=1"
if exist "Policenauts_Recompiled.exe" (
    start "" "Policenauts_Recompiled.exe" --fullscreen --no-launcher %*
    exit /b
)
if exist "build-release\Policenauts_Recompiled__Castellano_.exe" (
    cd /d "%~dp0build-release"
    start "" "Policenauts_Recompiled__Castellano_.exe" --fullscreen --no-launcher %*
    exit /b
)
pause
