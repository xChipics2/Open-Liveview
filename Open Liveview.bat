@echo off
rem Open Liveview (sin consola). La propia app conecta la camara, reintenta si falla y muestra el estado.
start "" pyw "%~dp0open_liveview.py" %*
