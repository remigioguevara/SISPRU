@echo off
title SISPRU - Aplicacion Principal

if not exist "C:\entornos\SISPRU\Scripts\python.exe" (
    echo [ERROR] No se encontro el entorno virtual C:\entornos\SISPRU
    pause
    exit /b 1
)
cd /d "%~dp0"
"C:\entornos\SISPRU\Scripts\python.exe" -m src.aplicacion
if errorlevel 1 pause
