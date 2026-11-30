@echo off
rem Restaura la base de datos desde el ultimo respaldo (o desde el archivo que arrastres sobre este .bat).
rem Antes hay que apagar el servidor: scripts\windows\quitar_servidor.bat. Despues, volver a iniciarlo con instalar_servidor.bat.
cd /d "%~dp0..\.."
set PYTHONUTF8=1
rem Con el programa portable (ClaseAIdia.exe) no hace falta Python; con el codigo fuente, el del entorno o el del sistema.
if exist "ClaseAIdia.exe" (set CMD=ClaseAIdia.exe restaurar-respaldo) else if exist "transcriptor-env\Scripts\python.exe" (set CMD=transcriptor-env\Scripts\python.exe -m scripts.restaurar_respaldo) else (set CMD=python -m scripts.restaurar_respaldo)
%CMD% %*
if errorlevel 1 goto fin
choice /c SN /m "Restaurar ahora"
if errorlevel 2 goto fin
%CMD% %* --si
:fin
pause
