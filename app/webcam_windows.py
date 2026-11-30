"""Webcam virtual con nombre propio en Windows: registra Unity Capture (vendor/unitycapture) como "Open Liveview".

El registro necesita permisos de administrador: Windows muestra su ventana de permiso (UAC) y el usuario la acepta.
"""
import os
import sys
import time

NOMBRE = "Open Liveview"
CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor", "unitycapture")
# categoria DirectShow "dispositivos de entrada de video": ahi aparecen las webcams que ven Zoom, Meet, OBS...
CATEGORIA = r"SOFTWARE\Classes\CLSID\{860BB310-5D01-11d0-BD3B-00A0C911CE86}\Instance"
_cache = {"t": 0.0, "valor": None}


def disponible():
    return sys.platform == "win32" and os.path.isfile(os.path.join(CARPETA, "UnityCaptureFilter64.dll"))


def instalada():
    """True si hay una webcam registrada con el nombre Open Liveview (se revisa como mucho cada 2 s)."""
    if not disponible():
        return None
    if time.time() - _cache["t"] < 2:
        return _cache["valor"]
    import winreg
    encontrada = False
    for vista in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CATEGORIA, 0, winreg.KEY_READ | vista) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                            if winreg.QueryValueEx(sub, "FriendlyName")[0] == NOMBRE:
                                encontrada = True
                    except OSError:
                        pass
        except OSError:
            pass
    _cache.update(t=time.time(), valor=encontrada)
    return encontrada


def _como_admin(argumentos):
    """Ejecuta regsvr32 con los dos archivos, pidiendo permiso de administrador (UAC). No espera."""
    import ctypes
    ordenes = " && ".join(f'regsvr32 /s {argumentos} "{dll}"' for dll in ("UnityCaptureFilter32.dll", "UnityCaptureFilter64.dll"))
    _cache["t"] = 0.0
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", f'/c cd /d "{CARPETA}" && {ordenes}', None, 0)
    return r > 32          # <= 32: error o el usuario cancelo


def instalar():
    return disponible() and _como_admin(f'"/i:UnityCaptureName={NOMBRE}"')


def desinstalar():
    return disponible() and _como_admin("/u")
