@echo off
rem Open Liveview - actualizar a la ultima version (cierra la app antes)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\update_windows.ps1"
