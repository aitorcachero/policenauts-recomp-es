@echo off
cd /d "%~dp0"
if "%~1"=="" (
    echo Arrastra tu pack de texturas (.zip, .rar, .7z) encima de este archivo .bat
    pause
    exit /b
)
python tools\installer_texture_pack.py "%~1"
pause
