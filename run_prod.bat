@echo off
title Ferre Click — Modo Produccion (VPS)
echo =============================================
echo   Ferre Click — Conectando al VPS
echo =============================================
echo.
echo Asegurate de que:
echo   1. Tailscale este activo en tu PC
echo   2. config.ini tenga la IP del VPS
echo.
echo Si no has configurado config.ini, el sistema
echo usara localhost (modo desarrollo).
echo.
pause
python ui\main.py
