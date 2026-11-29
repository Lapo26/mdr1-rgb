# Builds build\dist\MDR1RGB (PyInstaller) and build\installer\MDR1RGB-Setup-<version>.exe (Inno Setup).
# Needs: pip install pyinstaller, and Inno Setup 6.
$ErrorActionPreference = 'Continue'   # native tools write progress to stderr; exit codes are checked instead
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
Set-Location $root

$version = (python -c "import mdr1rgb; print(mdr1rgb.VERSION)").Trim()
Write-Host "MDR1 RGB $version"

python -m unittest discover -s tests -t .
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }

python -m PyInstaller --noconfirm --clean --windowed --name MDR1RGB `
    --icon "$root\assets\mdr1_rgb.ico" `
    --add-data "$root\assets;assets" `
    --collect-submodules mdr1rgb.effects `
    --exclude-module PIL --exclude-module numpy --exclude-module unittest `
    --distpath "$root\build\dist" --workpath "$root\build\work" --specpath "$root\build" `
    "$root\run.pyw"
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 not found' }
& $iscc "/DAppVersion=$version" "$root\installer\mdr1rgb.iss"
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }
Get-Item "$root\build\installer\MDR1RGB-Setup-$version.exe"
