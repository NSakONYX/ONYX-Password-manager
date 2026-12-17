$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $RepoDir "venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvExe = Join-Path $VenvDir "Scripts\onyx-keychain.exe"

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

if (-not (Test-Path $VenvPython)) {
    Write-Host "[1/3] Tworzenie venv..."
    & $SysPython @PyArgs -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw "Nie udalo sie utworzyc venv." }
}

Write-Host "[2/3] Instalacja ONYX Keychain przez pip..."
& $VenvPython -m pip install $RepoDir
if ($LASTEXITCODE -ne 0) { throw "Nie udalo sie zainstalowac ONYX Keychain." }

Write-Host "[3/3] Konfiguracja globalnej komendy onyx-keychain..."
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
