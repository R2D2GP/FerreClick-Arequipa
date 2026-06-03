@echo off
title Ferre Click — Todos los Módulos
cd /d "%~dp0"

if not exist logs mkdir logs

echo ==========================================
echo  Ferre Click — Iniciando todos los servicios
echo ==========================================
echo.
echo  Auth ......... :8001
echo  Catalog ...... :8002
echo  POS .......... :8003
echo  Quoting ...... :8004
echo  Docs-Reader .. :8005
echo  Barcode ...... :8006
echo  Logs ......... .\logs\
echo.

start /B "Auth"         cmd /c "uvicorn services.auth.main:app --port 8001 > logs\auth.log 2>&1"
start /B "Catalog"      cmd /c "uvicorn services.catalog.main:app --port 8002 > logs\catalog.log 2>&1"
start /B "POS"          cmd /c "uvicorn services.pos.main:app --port 8003 > logs\pos.log 2>&1"
start /B "Quoting"      cmd /c "uvicorn services.quoting.main:app --port 8004 > logs\quoting.log 2>&1"
start /B "Docs-Reader"  cmd /c "uvicorn services.docs-reader.main:app --port 8005 > logs\docs-reader.log 2>&1"
start /B "Barcode"      cmd /c "uvicorn services.docs-barcode.main:app --port 8006 > logs\barcode.log 2>&1"

timeout /t 3 /nobreak >nul

python -m ui.main

echo Limpiando servicios...
taskkill /F /FI "IMAGENAME eq uvicorn.exe" >nul 2>&1
echo Servicios detenidos.
