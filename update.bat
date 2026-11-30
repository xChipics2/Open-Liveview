@echo off
rem Open Liveview - actualizar a la ultima version (cierra la app antes)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_windows.ps1"
