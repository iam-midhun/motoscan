param(
    [switch]$Console
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    Write-Host "Creating the project virtual environment..."
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create .venv. Install Python 3.10+ and ensure the Windows py launcher is available."
    }
}

Write-Host "Installing application and build dependencies..."
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Updating pip failed." }
& $Python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Installing build dependencies failed." }

$WindowMode = if ($Console) { "--console" } else { "--windowed" }
Write-Host "Building MotoScan for Windows ($WindowMode)..."
& $Python -m PyInstaller --noconfirm --clean --onedir $WindowMode --name MotoScan main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed. Re-run with -Console and review the error output." }

$Executable = Join-Path $ProjectRoot "dist\MotoScan\MotoScan.exe"
Write-Host "Build complete: $Executable"
Write-Host "Distribute the entire dist\MotoScan folder, not only MotoScan.exe."
