#!/usr/bin/env sh
# Open Liveview - installer for macOS and Linux
set -e
cd "$(dirname "$0")"
say() { printf '\n==> %s\n' "$1"; }

case "$(uname -s)" in
  Darwin)
    say "Homebrew packages (libgphoto2)"
    command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
    brew install python libgphoto2 pkg-config
    say "Python environment (.venv)"
    python3 -m venv .venv
    ;;
  Linux)
    say "System packages (gphoto2, WebKit, v4l2loopback)"
    if command -v apt-get >/dev/null; then
      sudo apt-get update
      sudo apt-get install -y python3 python3-venv python3-gphoto2 gphoto2 gir1.2-webkit2-4.1 python3-gi v4l2loopback-dkms || true
    elif command -v dnf >/dev/null; then
      sudo dnf install -y python3 gphoto2 python3-gphoto2 webkit2gtk4.1 python3-gobject akmod-v4l2loopback || true
    elif command -v pacman >/dev/null; then
      sudo pacman -S --needed --noconfirm python gphoto2 libgphoto2 python-gphoto2 webkit2gtk-4.1 python-gobject v4l2loopback-dkms || true
    fi
    say "Virtual webcam 'Open Liveview' (v4l2loopback)"
    echo 'options v4l2loopback devices=1 exclusive_caps=1 card_label="Open Liveview"' | sudo tee /etc/modprobe.d/open-liveview.conf >/dev/null
    echo v4l2loopback | sudo tee /etc/modules-load.d/open-liveview.conf >/dev/null
    sudo modprobe -r v4l2loopback 2>/dev/null || true
    sudo modprobe v4l2loopback && echo "    OK  webcam 'Open Liveview'" || echo "    !!  v4l2loopback not loaded (reboot and try again)"
    say "Python environment (.venv)"
    python3 -m venv --system-site-packages .venv
    ;;
  *) echo "Unsupported system. On Windows run install.bat"; exit 1 ;;
esac

. .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
chmod +x open_liveview.sh
say "Done. Run ./open_liveview.sh"
