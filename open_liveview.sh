#!/usr/bin/env sh
# Open Liveview en macOS / Linux (usa el entorno .venv si existe)
cd "$(dirname "$0")"
[ -f .venv/bin/activate ] && . .venv/bin/activate
exec python3 open_liveview.py "$@"
