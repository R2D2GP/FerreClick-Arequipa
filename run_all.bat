@echo off
title Ferre Click — Todos los Módulos
cd /d "%~dp0"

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
echo.

start "Auth"         cmd /c "uvicorn services.auth.main:app --port 8001"
start "Catalog"      cmd /c "uvicorn services.catalog.main:app --port 8002"
start "POS"          cmd /c "uvicorn services.pos.main:app --port 8003"
start "Quoting"      cmd /c "uvicorn services.quoting.main:app --port 8004"
start "Docs-Reader"  cmd /c "uvicorn services.docs-reader.main:app --port 8005"
start "Barcode"      cmd /c "uvicorn services.docs-barcode.main:app --port 8006"

timeout /t 3 /nobreak >nul

start "GUI"          cmd /c "python -m ui.main"

echo.
echo Todos los servicios iniciados. Cerra las ventanas para detenerlos.
echo.
pause
