param(
    [ValidateSet("onefile", "onedir", "installer")]
    [string]$Mode = "onefile",
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    $SysPy = Get-Command python -ErrorAction SilentlyContinue
    if ($SysPy) {
        $Python = $SysPy.Source
    } else {
        throw "Python executable not found. Create .venv and install requirements.txt first."
    }
}

if (-not $SkipTests) {
    Write-Host "Running unit tests..."
    & $Python -m unittest discover -s (Join-Path $Root "tests") -v
    if ($LASTEXITCODE -ne 0) {
        throw "Unit tests failed. Aborting build."
    }
}

Write-Host "Generating multi-resolution app.ico..."
$env:QT_QPA_PLATFORM = "offscreen"
& $Python (Join-Path $Root "scripts\generate_icon.py")
if ($LASTEXITCODE -ne 0) {
    throw "Icon generation failed."
}

& $Python -m pip show pyinstaller *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing PyInstaller..."
    & $Python -m pip install "pyinstaller>=6.0"
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install PyInstaller."
    }
}

$SpecPath = Join-Path $Root "packaging\MoyuSalaryCard.spec"
$PyMode = if ($Mode -eq "onefile") { "onefile" } else { "onedir" }

Push-Location $Root
try {
    $env:BUILD_MODE = $PyMode
    & $Python -m PyInstaller --noconfirm --clean $SpecPath
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed."
    }

    if ($Mode -eq "onefile") {
        Write-Host "Portable EXE ready: $Root\dist\MoyuSalaryCard.exe"
    } elseif ($Mode -eq "onedir") {
        Write-Host "Portable folder ready: $Root\dist\MoyuSalaryCard\"
    } else {
        $Iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if (-not $Iscc) {
            $Candidate = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
            if (Test-Path $Candidate) {
                $Iscc = Get-Command $Candidate
            }
        }
        if (-not $Iscc) {
            throw "Inno Setup 6 (ISCC.exe) not found. Install Inno Setup 6 or run with -Mode onefile / -Mode onedir."
        }
        & $Iscc.Source (Join-Path $Root "packaging\MoyuSalaryCard.iss")
        if ($LASTEXITCODE -ne 0) {
            throw "Inno Setup compilation failed."
        }
        Write-Host "Installer ready in: $Root\release\"
    }
}
finally {
    Remove-Item Env:BUILD_MODE -ErrorAction SilentlyContinue
    Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    Pop-Location
}
