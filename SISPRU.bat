@echo off
title Entorno SISPRU (Python 3.11 + PySide6)

if exist "C:\entornos\SISPRU\Scripts\activate.bat" (
    call "C:\entornos\SISPRU\Scripts\activate.bat"
) else (
    echo [ERROR] No se encontro el entorno virtual en C:\entornos\SISPRU
    pause
    exit /b 1
)
cd /d "%~dp0"
REM Abrir VS Code en este directorio
code .
cmd
