# Volta su Windows: costruisce questo checkout e lo installa accanto a Herdr.
# Cartella: %LOCALAPPDATA%\Programs\volta-celeste (nome di prima del 12/11, resta). Voce "Volta" nel menu Start.
# Non tocca Herdr in Programs\herdr-app né il PATH: config, core e mod restano quelli di Herdr.
$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") { throw "Questo installatore vuole Windows." }

$repo = Split-Path $PSScriptRoot -Parent
. "$repo\scripts\install-windows.ps1"

# Prima di sostituire l'app, il banco della sostituzione e del ripristino di Install-HerdrAppFiles: nessuna CI ha un
# runner Windows, e un ripristino rotto lascerebbe la persona senza app. Gira in una cartella temporanea.
& ([Diagnostics.Process]::GetCurrentProcess().MainModule.FileName) -NoProfile -ExecutionPolicy Bypass -File "$repo\scripts\test-install-windows.ps1"
if ($LASTEXITCODE) { throw "Banco dell'installatore rosso (exit $LASTEXITCODE): l'app installata resta com'era." }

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

$programmi = [Environment]::GetFolderPath("Programs")
# La voce di prima del 12/11/2026 si chiamava "Volta Celeste": la tolgo, così nel menu ce n'è una sola.
Remove-Item -LiteralPath (Join-Path $programmi "Volta Celeste.lnk") -ErrorAction SilentlyContinue
$menu = Join-Path $programmi "Volta.lnk"
$link = (New-Object -ComObject WScript.Shell).CreateShortcut($menu)
$link.TargetPath = Join-Path $dir "herdr-app.exe"
$link.WorkingDirectory = $env:USERPROFILE
$link.IconLocation = Join-Path $dir "volta-celeste.ico"
$link.Description = "La finestra di Arturo: le sessioni di tutte le macchine"
$link.Save()
Write-Host "Volta installata in $dir"
