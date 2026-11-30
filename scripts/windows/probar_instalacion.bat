@echo off
rem Prueba de humo de la instalacion: procesa una clase de mentira de punta a punta en una carpeta temporal.
rem No toca la base de datos ni las carpetas del colegio. Se puede correr con el servidor encendido o apagado.
rem Con una voz de verdad (para probar tambien Ollama):  probar_instalacion.bat --audio ruta\clase.wav
cd /d "%~dp0..\.."
rem Con el programa portable (ClaseAIdia.exe) no hace falta Python; con el codigo fuente, el del entorno o el del sistema.
if exist "ClaseAIdia.exe" (set CMD=ClaseAIdia.exe prueba-de-humo) else if exist "transcriptor-env\Scripts\python.exe" (set CMD=transcriptor-env\Scripts\python.exe -m scripts.prueba_de_humo) else (set CMD=python -m scripts.prueba_de_humo)
%CMD% %*
pause
