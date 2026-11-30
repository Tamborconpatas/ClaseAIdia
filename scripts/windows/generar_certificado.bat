@echo off
rem Crea el certificado https propio de la red del colegio (certs\cert.pem y key.pem). Hace falta para grabar con el celular:
rem por http://, el navegador del celular no da el microfono. Despues hay que reiniciar el servidor (el supervisor usa https en el 8443).
rem Si abriras la aplicacion con otra direccion (p. ej. 192.168.1.50), agregala:  generar_certificado.bat 192.168.1.50
cd /d "%~dp0..\.."
if exist "ClaseAIdia.exe" (set CMD=ClaseAIdia.exe certificado) else if exist "transcriptor-env\Scripts\python.exe" (set CMD=transcriptor-env\Scripts\python.exe -m scripts.generar_certificado) else (set CMD=python -m scripts.generar_certificado)
%CMD% %*
pause
