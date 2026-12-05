# ===============================================================================
# Iconos y accesos de SISPRU (estructura propia, sin tocar otros proyectos)
# ===============================================================================
# Asigna el icono de carpeta con desktop.ini y crea/actualiza los accesos del
# escritorio. Todos los iconos se referencian SOLO desde C:\Proyectos\SISPRU\iconos.

param(
    [string]$RutaRepo = "C:\Proyectos\SISPRU",
    [string]$RutaDesktop = [Environment]::GetFolderPath("Desktop")
)

$ErrorActionPreference = "Continue"

$CarpetaIconos = Join-Path $RutaRepo "iconos"
$Base = Join-Path $RutaDesktop "RSA_Programacion\6_SISPRU"

Write-Host "===============================================================================" -ForegroundColor Cyan
Write-Host "  CONFIGURANDO ICONOS Y ACCESOS DE SISPRU" -ForegroundColor Cyan
Write-Host "===============================================================================" -ForegroundColor Cyan

function Set-FolderIcon {
    param([string]$Path, [string]$IconFile)
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $icono = Join-Path $CarpetaIconos $IconFile
    if (-not (Test-Path -LiteralPath $icono)) {
        Write-Host "  [!] Falta el icono $icono" -ForegroundColor Yellow
        return
    }

    $ini = Join-Path $Path "desktop.ini"
    if (Test-Path -LiteralPath $ini) { attrib -h -s -r "$ini" 2>$null }
    $contenido = "[.ShellClassInfo]`r`nIconResource=$icono,0`r`nIconFile=$icono`r`nIconIndex=0`r`n"
    [System.IO.File]::WriteAllText($ini, $contenido, [System.Text.Encoding]::Default)
    attrib +h +s "$ini"
    attrib +r "$Path"
    Write-Host "  [+] Icono de carpeta: $(Split-Path $Path -Leaf) -> $IconFile" -ForegroundColor Green
}

$WshShell = New-Object -ComObject WScript.Shell
function Set-Shortcut {
    param(
        [string]$Folder,
        [string]$Name,
        [string]$TargetPath,
        [string]$IconFile,
        [string]$Description = ""
    )
    if (-not (Test-Path -LiteralPath $Folder)) {
        New-Item -ItemType Directory -Path $Folder -Force | Out-Null
    }
    $lnk = Join-Path $Folder "$Name.lnk"
    $icono = Join-Path $CarpetaIconos $IconFile

    $acceso = $WshShell.CreateShortcut($lnk)
    $acceso.TargetPath = $TargetPath
    $acceso.WorkingDirectory = Split-Path $TargetPath -Parent
    if (Test-Path -LiteralPath $icono) { $acceso.IconLocation = "$icono, 0" }
    if ($Description) { $acceso.Description = $Description }
    $acceso.Save()
    Write-Host "    - Acceso: $Name -> $IconFile" -ForegroundColor White
}

# Carpeta del repositorio (icono de carpeta, como los dir_* de la suite)
Set-FolderIcon $RutaRepo "dir_sispru.ico"

# Accesos del escritorio
Set-Shortcut $Base "SISPRU (Aplicacion)" (Join-Path $RutaRepo "lanzar_sispru.bat") "sispru.ico" "SISPRU - Aplicacion"
Set-Shortcut $Base "Carpeta SISPRU" $RutaRepo "dir_sispru.ico" "Carpeta del proyecto SISPRU"
Set-Shortcut $Base "Entorno SISPRU (VS Code + Python 3.11)" (Join-Path $RutaRepo "SISPRU.bat") "sispru_entorno.ico" "Entorno de desarrollo de SISPRU"

# Refrescar el Explorador
try {
    Add-Type -TypeDefinition @"
    using System;
    using System.Runtime.InteropServices;
    public class ShellRefreshSispru {
        [DllImport("shell32.dll")]
        public static extern void SHChangeNotify(int wEventId, int uFlags, IntPtr dwItem1, IntPtr dwItem2);
    }
"@
    [ShellRefreshSispru]::SHChangeNotify(0x08000000, 0x0000, [IntPtr]::Zero, [IntPtr]::Zero)
} catch {}

Write-Host "`n[OK] Iconos de SISPRU configurados." -ForegroundColor Green
