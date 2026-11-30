"""Conexion con la camara por USB (Windows -> WSL con usbipd; Mac/Linux directo) y webcam virtual."""
import os
import subprocess
import sys
import time

import camara
import usb_camara

USBIPD = r"C:\Program Files\usbipd-win\usbipd.exe"
USB = {"preferida": None, "id": None}   # camara encontrada por USB ("vvvv:pppp"); --usb fija una
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


NOMBRE_WEBCAM = "Open Liveview"


def abrir_camara_virtual(w, h):
    """Webcam virtual. En Windows prefiere Unity Capture registrado como "Open Liveview" (ese es el nombre que ven
    Zoom, Meet, Discord...); si no esta instalado, usa OBS Virtual Camera. macOS: OBS. Linux: v4l2loopback."""
    import pyvirtualcam
    if camara.ES_WINDOWS:
        intentos = [("unitycapture", NOMBRE_WEBCAM), ("obs", None)]
    elif sys.platform == "darwin":
        intentos = [("obs", None)]
    else:
        intentos = [("v4l2loopback", None)]
    error = None
    for backend, dispositivo in intentos:
        try:
            return pyvirtualcam.Camera(width=w, height=h, fps=30, backend=backend, device=dispositivo)
        except Exception as e:      # ese controlador no esta instalado: probar el siguiente
            error = e
    raise RuntimeError(f"instala Unity Capture u OBS ({error})")


def abrir_carpeta(ruta):
    if camara.ES_WINDOWS:
        os.startfile(ruta)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ruta])


def ejecutar(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=SIN_VENTANA)
        return r.returncode, (r.stdout + r.stderr)
    except Exception as e:
        return -1, str(e)


def camara_en_linux():
    _, salida = ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "lsusb"], 30)
    return usb_camara.buscar(salida, USB["id"] or USB["preferida"]) is not None


def camara_en_windows():
    """Busca la camara en usbipd. Devuelve (id, compartida) o (None, False)."""
    _, salida = ejecutar([USBIPD, "list"], 30)
    ident = usb_camara.buscar(salida, USB["preferida"])
    if not ident:
        return None, False
    linea = next((l for l in salida.splitlines() if ident in l.lower()), "")
    return ident, "not shared" not in linea.lower()


def conectar_camara(avisar):
    """Pasa la camara de Windows a Linux (WSL) con usbipd y verifica que Linux la vea.
    En Mac/Linux no hace falta: solo se libera la camara si el sistema la tiene tomada."""
    if not camara.ES_WINDOWS:
        if sys.platform == "darwin":
            ejecutar(["killall", "PTPCamera"], 10)          # macOS abre la camara solo (Fotos / Captura de Imagen)
        else:
            ejecutar(["pkill", "-f", "gvfs-gphoto2-volume-monitor"], 10)   # GNOME la monta como disco
        return True
    ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "pkill", "-f", "gphoto"], 30)  # sesiones viejas
    if camara_en_linux():
        return True
    ident, compartida = camara_en_windows()
    if not ident:
        avisar("error: no veo la camara por USB. Enciendela y revisa el cable.")
        return False
    USB["id"] = ident
    if not compartida:
        avisar(f"error: la camara {ident} no esta compartida con WSL. Ejecuta install.bat otra vez "
               f"(o como administrador: usbipd bind --hardware-id {ident})")
        return False
    avisar("conectando la camara a Linux...")
    for _intento in range(4):
        ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "true"], 60)   # asegurar que WSL este arriba
        ejecutar([USBIPD, "detach", "--hardware-id", ident], 30)
        time.sleep(1)
        codigo, salida = ejecutar([USBIPD, "attach", "--wsl", "--hardware-id", ident], 60)
        for _ in range(10):
            if camara_en_linux():
                return True
            time.sleep(0.5)
        time.sleep(2)
    avisar("error: no pude pasar la camara a Linux. " + salida.strip().splitlines()[-1][:120] if salida.strip()
           else "error: no pude pasar la camara a Linux.")
    return False
