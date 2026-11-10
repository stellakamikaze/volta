# Volta Celeste su Windows: costruisce questo checkout e lo installa accanto a Herdr.
# Cartella: %LOCALAPPDATA%\Programs\volta-celeste. Voce "Volta Celeste" nel menu Start.
# Non tocca Herdr in Programs\herdr-app né il PATH: config, core e mod restano quelli di Herdr.
$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") { throw "Questo installatore vuole Windows." }

$repo = Split-Path $PSScriptRoot -Parent
. "$repo\scripts\install-windows.ps1"

Push-Location $repo
try {
    if (-not $env:LIBCLANG_PATH -and (Test-Path "C:\Program Files\LLVM\bin\libclang.dll")) {
        $env:LIBCLANG_PATH = "C:\Program Files\LLVM\bin"
    }
    if (-not $env:VOLTA_SALTA_BUILD) {
        cargo build --release --locked --target-dir target
        if ($LASTEXITCODE) { throw "Build fallito (exit $LASTEXITCODE)." }
    }
    $dir = Join-Path $env:LOCALAPPDATA "Programs\volta-celeste"
    Install-HerdrAppFiles "target\release\herdr-app.exe" "assets\icons\herdr-ui-icon-clean.svg" $dir
    Copy-Item -LiteralPath "assets\icons\codex\volta-celeste.ico" -Destination "$dir\volta-celeste.ico"
} finally {
    Pop-Location
}

$menu = Join-Path ([Environment]::GetFolderPath("Programs")) "Volta Celeste.lnk"
$link = (New-Object -ComObject WScript.Shell).CreateShortcut($menu)
$link.TargetPath = Join-Path $dir "herdr-app.exe"
$link.WorkingDirectory = $env:USERPROFILE
$link.IconLocation = Join-Path $dir "volta-celeste.ico"
$link.Description = "La finestra di Arturo: le sessioni di tutte le macchine"
$link.Save()
Write-Host "Volta Celeste installata in $dir"
