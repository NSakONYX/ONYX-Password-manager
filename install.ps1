$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $RepoDir "venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvExe = Join-Path $VenvDir "Scripts\onyx-keychain.exe"
$VenvMaturin = Join-Path $VenvDir "Scripts\maturin.exe"

if (Get-Command py -ErrorAction SilentlyContinue) {
    $SysPython = "py"; $PyArgs = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $SysPython = "python"; $PyArgs = @()
} else {
    throw "Nie znaleziono Pythona w PATH."
}

if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Nie znaleziono cargo (Rust). Zainstaluj z https://rustup.rs/ (wymaga tez C++ Build Tools)."
}

# Usun ewentualna wczesniejsza instalacje z globalnego Pythona
$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$null = & $SysPython @PyArgs -m pip show onyx-vault 2>$null
$hasGlobal = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $prevEAP
if ($hasGlobal) {
    Write-Host "[0/5] Usuwam stara instalacje onyx-vault z globalnego Pythona..."
    & $SysPython @PyArgs -m pip uninstall -y onyx-vault | Out-Null
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "[1/5] Tworzenie venv..."
    & $SysPython @PyArgs -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw "Nie udalo sie utworzyc venv." }
}

Write-Host "[2/5] Instalacja zaleznosci..."
& $VenvPython -m pip install -r (Join-Path $RepoDir "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Blad pip install -r requirements.txt." }
if (-not (Test-Path $VenvMaturin)) {
    & $VenvPython -m pip install maturin
    if ($LASTEXITCODE -ne 0) { throw "Blad instalacji maturin." }
}

Write-Host "[3/5] Kompilacja onyx_core (Rust)..."
$env:VIRTUAL_ENV = $VenvDir
Push-Location (Join-Path $RepoDir "onyx_core")
try {
    & $VenvMaturin develop --release
    if ($LASTEXITCODE -ne 0) { throw "Blad kompilacji Rust (sprawdz Visual Studio C++ Build Tools)." }
} finally {
    Pop-Location
}

Write-Host "[4/5] Instalacja onyx-vault w venv..."
& $VenvPython -m pip install -e $RepoDir
if ($LASTEXITCODE -ne 0) { throw "Blad pip install -e ." }

Write-Host "[5/5] Konfiguracja globalnej komendy onyx-keychain..."
$BinDir = Join-Path $env:USERPROFILE ".local\bin"
New-Item -ItemType Directory -Force $BinDir | Out-Null
$CmdFile = Join-Path $BinDir "onyx-keychain.cmd"
$CmdContent = "@echo off`r`nchcp 65001 >nul`r`n`"$VenvExe`" %*`r`n"
[System.IO.File]::WriteAllText($CmdFile, $CmdContent, (New-Object System.Text.UTF8Encoding($false)))

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$Parts = @()
if ($UserPath) { $Parts = $UserPath -split ";" | Where-Object { $_ -ne "" } }
if ($Parts -notcontains $BinDir) {
    [Environment]::SetEnvironmentVariable("Path", (($Parts + $BinDir) -join ";"), "User")
    Write-Host "Dodano $BinDir do PATH uzytkownika - otworz nowe okno terminala."
}

Write-Host "`nGotowe! Odpal w nowym terminalu: onyx-keychain"
