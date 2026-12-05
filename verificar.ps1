# verificar.ps1 - verificación previa a cualquier entrega de SISPRU.
#
# Ejecuta, en este orden:
#   1. Compilación de todo el código Python (detecta errores de sintaxis).
#   2. Batería completa de pruebas.
#   3. Arranque de la interfaz en modo offscreen (detecta fallos de carga de .ui).
#
# Devuelve 0 solo si las tres etapas pasan. No modifica archivos del proyecto
# salvo los que generan las propias pruebas en directorios temporales.

param(
    [string]$Entorno = 'C:\entornos\SISPRU'
)

# Los comandos nativos (python, pytest) escriben avisos en stderr; con
# ErrorActionPreference = 'Stop' eso se convierte en error fatal. Se comprueba
# el codigo de salida de cada etapa de forma explicita.
$ErrorActionPreference = 'Continue'
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $Entorno 'Scripts\python.exe'
$pytest = Join-Path $Entorno 'Scripts\pytest.exe'
$fallos = @()

Write-Host '=== SISPRU: verificacion previa ===' -ForegroundColor Cyan

if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "[ERROR] No se encontro el interprete: $python" -ForegroundColor Red
    exit 2
}

# 1. Compilacion
Write-Host '[1/3] Compilando codigo...' -ForegroundColor Yellow
& $python -m compileall -q (Join-Path $raiz 'src'), (Join-Path $raiz 'alembic') 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    $fallos += 'compilacion'
    Write-Host '[FALLO] Errores de sintaxis.' -ForegroundColor Red
} else {
    Write-Host '      OK' -ForegroundColor Green
}

# 2. Pruebas
Write-Host '[2/3] Ejecutando pruebas...' -ForegroundColor Yellow
$env:QT_QPA_PLATFORM = 'offscreen'
$salida = & $pytest -q 2>&1
$codigo = $LASTEXITCODE
$resumen = ($salida | Select-Object -Last 1)
if ($codigo -ne 0) {
    $fallos += 'pruebas'
    Write-Host "[FALLO] $resumen" -ForegroundColor Red
    $salida | Select-Object -Last 15 | ForEach-Object { Write-Host "      $_" }
} else {
    Write-Host "      OK - $resumen" -ForegroundColor Green
}

# 3. Arranque de la interfaz
Write-Host '[3/3] Arrancando interfaz en offscreen...' -ForegroundColor Yellow
$arranque = @'
import sys
from PySide6.QtWidgets import QApplication
from src.aplicacion import VentanaPrincipalSispru

app = QApplication(sys.argv)
ventana = VentanaPrincipalSispru()
ventana.show()
app.processEvents()
print("pestanas:", ventana.pestanas.count())
ventana.close()
app.processEvents()
'@
Push-Location $raiz
try {
    $resultado = $arranque | & $python - 2>&1
    $codigoArranque = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($codigoArranque -ne 0) {
    $fallos += 'arranque'
    Write-Host '[FALLO] La interfaz no arranco.' -ForegroundColor Red
    $resultado | Select-Object -Last 10 | ForEach-Object { Write-Host "      $_" }
} else {
    $linea = ($resultado | Where-Object { $_ -like 'pestanas:*' } | Select-Object -Last 1)
    Write-Host "      OK - $linea" -ForegroundColor Green
}

# Recordatorio de los pasos que dependen del usuario (demostracion).
$pendientes = Join-Path $raiz 'PENDIENTES_USUARIO.md'
if (Test-Path -LiteralPath $pendientes) {
    $texto = Get-Content -LiteralPath $pendientes -Raw
    $abiertos = ([regex]::Matches($texto, '- \[ \]')).Count
    $cerrados = ([regex]::Matches($texto, '- \[x\]')).Count
    Write-Host "Recordatorio: PENDIENTES_USUARIO.md -> $abiertos pendientes, $cerrados completados." -ForegroundColor Yellow
}

Write-Host ''
if ($fallos.Count -eq 0) {
    Write-Host 'RESULTADO: todo en verde.' -ForegroundColor Green
    exit 0
}
Write-Host "RESULTADO: fallaron -> $($fallos -join ', ')" -ForegroundColor Red
exit 1
