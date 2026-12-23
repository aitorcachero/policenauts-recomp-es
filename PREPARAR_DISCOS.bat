@echo off
cd /d "%~dp0"
if exist "tools\chdman.exe" (
    for %%f in ("disc\*.chd") do (
        echo Extrayendo %%f ...
        "tools\chdman.exe" extractcd -i "%%f" -o "disc\%%~nf.cue"
    )
)
if exist "tools\unecm.exe" (
    for %%f in ("disc\*.ecm") do (
        echo Descomprimiendo ECM %%f ...
        "tools\unecm.exe" "%%f" "disc\%%~nf"
    )
)
echo Listo!
pause
