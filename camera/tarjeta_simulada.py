"""Tarjeta SD de la camara simulada (mismo protocolo que tarjeta_sd.py)."""
import base64
import json
import os

import cv2

CARPETA = "/store_00020001/DCIM/100CANON"


class SDSimulada:
    def __init__(self, escena):
        self.esc = escena
        self.archivos = [f"{CARPETA}/IMG_{n:04d}.{ext}" for n in range(1, 7) for ext in ("JPG", "CR3")]

    def atender(self, orden, mensaje, ruta_windows):
        partes = orden.split(" ", 2)
        cmd = partes[0]
        if cmd == "sd_listar":
            mensaje("sd: " + json.dumps([{"ruta": r} for r in sorted(self.archivos, reverse=True)]))
        elif cmd == "sd_mini":
            if partes[1] not in self.archivos:
                mensaje("error: tarjeta SD: no existe " + partes[1])
                return True
            ok, jpg = cv2.imencode(".jpg", cv2.resize(self.esc.foto(), (160, 107)))
            mensaje(f"sd_mini: {partes[1]} " + base64.b64encode(jpg.tobytes()).decode("ascii"))
        elif cmd == "sd_descargar":
            destino = ruta_windows(partes[2])
            os.makedirs(destino, exist_ok=True)
            nombre = partes[1].rsplit("/", 1)[1]
            cv2.imwrite(os.path.join(destino, nombre if nombre.endswith("JPG") else nombre + ".jpg"), self.esc.foto())
            mensaje("sd descargado: " + nombre)
        elif cmd == "sd_borrar":
            if partes[1] in self.archivos:
                self.archivos.remove(partes[1])
            mensaje("sd borrado: " + partes[1])
        else:
            return False
        return True
