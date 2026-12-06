# Build FM27 Intelligence Windows x64 standalone app, Portable ZIP, and Inno Setup installer.
param(
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    $py = "python"
}

$version = (& $py -c "from backend.version import APP_VERSION; print(APP_VERSION)").Trim()
$numVersion = (& $py -c "from backend.version import APP_NUMERIC_VERSION; print(APP_NUMERIC_VERSION)").Trim()
Write-Host "Building FM27 Intelligence v$version ..." -ForegroundColor Cyan

# Ensure icon exists
if (-not (Test-Path (Join-Path $root "assets\icon.ico"))) {
    & $py (Join-Path $root "scripts\generate_icon.py")
}

# Build PyInstaller onedir bundle
& $py -m PyInstaller --clean --noconfirm (Join-Path $root "FM27Intelligence.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

# Create Portable ZIP using Python zipfile (fast, quiet, high compression)
$outDir = Join-Path $root "installer\output"
New-Item -ItemType Directory -Force $outDir | Out-Null
$zipPath = Join-Path $outDir "FM27-Intelligence-$version-Windows-x64-Portable.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
& $py -c "import pathlib, zipfile; src=pathlib.Path(r'dist\FM27Intelligence'); z=zipfile.ZipFile(r'$zipPath','w',zipfile.ZIP_DEFLATED,compresslevel=9); [z.write(f, f.relative_to(src)) for f in src.rglob('*') if f.is_file()]; z.close()"
if ($LASTEXITCODE -ne 0) { throw "Portable ZIP creation failed." }
Write-Host "Portable ZIP: $zipPath" -ForegroundColor Green

# Build Inno Setup installer if ISCC is available
if (-not $SkipInstaller) {
    $iscc = @(
        (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

    if ($iscc) {
        & $iscc "/DMyAppVersion=$version" "/DMyAppNumericVersion=$numVersion" (Join-Path $root "installer\setup.iss")
        if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
        Write-Host "Installer EXE created in: $outDir" -ForegroundColor Green
    } else {
        Write-Host "Inno Setup 6 (ISCC.exe) not found locally - skipped Setup.exe (GitHub Actions builds it automatically)." -ForegroundColor Yellow
    }
}
