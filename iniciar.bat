@echo off
chcp 65001 >nul
setlocal EnableExtensions
title GeoGuessr - Capitan Sarmiento
cd /d "%~dp0"

echo.
echo  ==================================================
echo    GEOSAR - GeoGuessr de Capitan Sarmiento
echo  ==================================================
echo.

REM ---------------------------------------------------------
REM  1) Localizar Python
REM ---------------------------------------------------------
set "PY="
if exist "venv\Scripts\python.exe" set "PY=venv\Scripts\python.exe"

if not defined PY (
    where py >nul 2>&1
    if not errorlevel 1 set "PY=py"
)

if not defined PY (
    where python >nul 2>&1
    if not errorlevel 1 set "PY=python"
)

if not defined PY goto :sin_python

REM ---------------------------------------------------------
REM  2) Crear el entorno virtual si no existe
REM ---------------------------------------------------------
if not exist "venv\Scripts\python.exe" (
    echo  [1/3] Creando entorno virtual ^(solo la primera vez^)...
    %PY% -m venv venv
    if errorlevel 1 goto :error_venv
)

set "PY=venv\Scripts\python.exe"

REM ---------------------------------------------------------
REM  3) Verificar que Flask este instalado
REM ---------------------------------------------------------
"%PY%" -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo  [2/3] Instalando dependencias...
    "%PY%" -m pip install --upgrade pip >nul 2>&1
    "%PY%" -m pip install flask
    if errorlevel 1 goto :error_pip
)

REM ---------------------------------------------------------
REM  4) Si el puerto 5000 ya esta ocupado, ofrecer abrirlo
REM ---------------------------------------------------------
netstat -ano | findstr /R /C:":5000 .*LISTENING" >nul 2>&1
if errorlevel 1 goto :arrancar

echo.
echo  [AVISO] El puerto 5000 ya esta en uso.
echo          Puede que el juego ya este corriendo.
echo.
choice /C SN /T 15 /D S /M "  Abrir la instancia que ya corre (S) o intentar iniciar otra (N)"
if errorlevel 2 goto :arrancar

start "" http://127.0.0.1:5000
echo.
echo  Se abrio el navegador con la instancia que ya estaba corriendo.
echo  Si queres reiniciarla, cerra primero esa ventana.
echo.
timeout /t 4 >nul
exit /b 0

:arrancar
REM ---------------------------------------------------------
REM  5) Abrir el navegador y arrancar el servidor
REM ---------------------------------------------------------
echo  [3/3] Iniciando el servidor...
echo.
echo  Direccion: http://127.0.0.1:5000
echo  Para detenerlo: Ctrl + C  (o cerra esta ventana)
echo.

start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:5000'"

"%PY%" app.py
goto :fin


:sin_python
echo.
echo  [ERROR] No se encontro Python instalado.
echo.
echo  Descargalo desde: https://www.python.org/downloads/
echo  Al instalar, tilda la opcion "Add python.exe to PATH".
echo.
pause
exit /b 1

:error_venv
echo.
echo  [ERROR] No se pudo crear el entorno virtual.
echo  Proba ejecutando este archivo como administrador.
echo.
pause
exit /b 1

:error_pip
echo.
echo  [ERROR] No se pudieron instalar las dependencias.
echo  Revisa tu conexion a internet e intenta de nuevo.
echo.
pause
exit /b 1

:fin
echo.
echo  Servidor detenido.
pause
