@echo off
rem Guia Aurea (app con interfaz WebView2) para la Canon M50 Mark II via gphoto2 en WSL.
rem La propia app conecta la camara a Linux, reintenta si falla y muestra el estado en pantalla.
start "" pyw "%~dp0guia_aurea_app.py" %*
