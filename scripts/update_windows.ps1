# Open Liveview - update to the latest version from GitHub (keeps your photos and settings)
# Run it with update.bat. Close Open Liveview first.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Zip = "https://github.com/xChipics2/Open-Liveview/archive/refs/heads/main.zip"
Write-Host "Open Liveview - update" -ForegroundColor Cyan

try {
    if ((Test-Path "$Root\.git") -and (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Host "`n==> git pull" -ForegroundColor Yellow
        & git -C $Root pull --ff-only
        if ($LASTEXITCODE -ne 0) { throw "git pull failed (local changes?)" }
    } else {
        Write-Host "`n==> Downloading the latest version" -ForegroundColor Yellow
        $tmp = Join-Path $env:TEMP "open-liveview-update"
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        New-Item -ItemType Directory $tmp | Out-Null
        Invoke-WebRequest $Zip -OutFile "$tmp\main.zip" -UseBasicParsing
        Expand-Archive "$tmp\main.zip" -DestinationPath $tmp
        $src = Get-ChildItem $tmp -Directory | Select-Object -First 1
        Copy-Item "$($src.FullName)\*" $Root -Recurse -Force
        Remove-Item $tmp -Recurse -Force
    }
    Write-Host "`n==> Python packages" -ForegroundColor Yellow
    & py -m pip install -r "$Root\requirements.txt" -q
    Write-Host "`nUpdated. Open Open Liveview again." -ForegroundColor Green
} catch {
    Write-Host "`nUpdate failed: $_" -ForegroundColor Red
}
Read-Host "Press Enter to close"
