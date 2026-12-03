# Open Liveview - Windows installer
# Installs the Python packages, gphoto2 inside WSL (Ubuntu), usbipd-win, registers the virtual webcam
# named "Open Liveview" and creates a desktop shortcut. Run it with install.bat (asks for admin once).

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
# Camera makers (USB vendor id): Canon, Nikon, Sony, Fujifilm, Panasonic, OM System/Olympus, Pentax, Leica, Sigma, GoPro
$CameraVendors = "04a9", "04b0", "054c", "04cb", "04da", "07b4", "25fb", "0a17", "1a98", "1003", "2672"
$NotCamera = "print|scan|pixma|selphy|imageclass|lbp|controller|dualsense|headset|keyboard|mouse|audio|bluetooth|wireless|hub|storage|card reader"
$WebcamName = "Open Liveview"

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Yellow }
function Ok($text)   { Write-Host "    OK  $text" -ForegroundColor Green }
function Warn($text) { Write-Host "    !!  $text" -ForegroundColor Red }

# 0) administrator (needed for WSL, usbipd and the webcam driver)
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$($MyInvocation.MyCommand.Path)`""
    exit
}
Write-Host "Open Liveview - installer" -ForegroundColor Cyan

# 1) Python
Step "Python"
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) {
    Warn "Python not found. Install Python 3.12+ from https://www.python.org/downloads/ (tick 'Add python.exe to PATH') and run this again."
    Read-Host "Press Enter to exit"; exit 1
}
& py -m pip install --upgrade pip -q
& py -m pip install -r "$Root\requirements.txt" -q
if ($LASTEXITCODE -eq 0) { Ok "Python packages" } else { Warn "pip failed (see the messages above)" }

# 2) WSL + Ubuntu + gphoto2
Step "WSL (Ubuntu) and gphoto2"
$distros = (& wsl -l -q 2>$null) -replace "`0", ""
if (-not ($distros -match "^Ubuntu")) {
    & wsl --install -d Ubuntu
    Warn "Ubuntu was just installed. Restart Windows if asked, open 'Ubuntu' once to create your user, then run install.bat again."
    Read-Host "Press Enter to exit"; exit 0
}
& wsl -d Ubuntu -u root -- sh -c "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq gphoto2 python3-gphoto2 usbutils"
if ($LASTEXITCODE -eq 0) { Ok "gphoto2 in Ubuntu" } else { Warn "Could not install gphoto2 in Ubuntu" }

# 3) usbipd-win (passes the USB camera to WSL)
Step "usbipd-win"
$usbipd = "C:\Program Files\usbipd-win\usbipd.exe"
if (-not (Test-Path $usbipd)) {
    & winget install --exact --id dorssel.usbipd-win --silent --accept-package-agreements --accept-source-agreements
}
if (Test-Path $usbipd) {
    Ok "usbipd-win"
    # share every connected camera with WSL (any brand supported by gphoto2)
    $found = 0
    foreach ($line in (& $usbipd list)) {
        if ($line -match '\b([0-9a-f]{4}):([0-9a-f]{4})\b\s+(.+?)\s{2,}') {
            $vid = $Matches[1]; $id = "$($Matches[1]):$($Matches[2])"; $name = $Matches[3]
            if ($CameraVendors -contains $vid -and $name -notmatch $NotCamera) {
                & $usbipd bind --hardware-id $id 2>$null
                Ok "Camera shared with WSL: $name ($id)"; $found++
            }
        }
    }
    if ($found -eq 0) { Warn "No camera connected now. Plug it in, turn it on and run install.bat again (or: usbipd bind --hardware-id VID:PID)" }
} else { Warn "usbipd-win was not installed (install it from https://github.com/dorssel/usbipd-win/releases)" }

# 4) virtual webcam named "Open Liveview" (Unity Capture, MIT, shipped in vendor\unitycapture)
Step "Virtual webcam '$WebcamName'"
$uc = Join-Path $Root "vendor\unitycapture"
$okCam = $true
foreach ($dll in "UnityCaptureFilter32.dll", "UnityCaptureFilter64.dll") {
    $p = Start-Process regsvr32 -ArgumentList "/s `"/i:UnityCaptureName=$WebcamName`" `"$uc\$dll`"" -Wait -PassThru
    if ($p.ExitCode -ne 0) { $okCam = $false }
}
if ($okCam) { Ok "Zoom, Meet, Discord and OBS will list the webcam '$WebcamName'" } else { Warn "Could not register the webcam" }

# 5) desktop shortcut
Step "Desktop shortcut"
$pyw = (Get-Command pyw -ErrorAction SilentlyContinue).Source
if ($pyw) {
    $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Open Liveview.lnk")
    $lnk.TargetPath = $pyw
    $lnk.Arguments = "`"$Root\open_liveview.py`""
    $lnk.WorkingDirectory = $Root
    $lnk.Save()
    Ok "Open Liveview.lnk"
}

Write-Host "`nDone. Open 'Open Liveview' from the desktop (camera on, in P/Av/Tv/M)." -ForegroundColor Cyan
Read-Host "Press Enter to close"
