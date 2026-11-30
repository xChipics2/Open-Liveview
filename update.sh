#!/usr/bin/env sh
# Open Liveview - update to the latest version (close the app first)
set -e
cd "$(dirname "$0")"
if [ -d .git ] && command -v git >/dev/null; then
  git pull --ff-only
else
  tmp=$(mktemp -d)
  curl -fsSL https://github.com/xChipics2/Open-Liveview/archive/refs/heads/main.zip -o "$tmp/main.zip"
  unzip -q "$tmp/main.zip" -d "$tmp"
  cp -R "$tmp"/Open-Liveview-main/. .
  rm -rf "$tmp"
fi
[ -f .venv/bin/activate ] && . .venv/bin/activate
pip install -r requirements.txt -q
chmod +x open_liveview.sh install.sh update.sh
echo "Updated. Run ./open_liveview.sh"
