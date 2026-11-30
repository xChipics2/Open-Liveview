"""Encuentra la camara entre los dispositivos USB (Windows: `usbipd list`; WSL/Linux: `lsusb`).

Se reconoce por el fabricante (MARCAS en camera/ajustes_camara.py) y se descartan otros aparatos de esas marcas
(impresoras Canon, mandos de PlayStation de Sony...). Con `--usb VID:PID` se puede indicar una camara concreta.
"""
import re

from ajustes_camara import MARCAS

NO_CAMARA = re.compile(r"print|scan|pixma|selphy|imageclass|lbp|\b(mg|mx|ts|tr|g)\d{3,4}\b|controller|dualsense|"
                       r"headset|keyboard|mouse|audio|bluetooth|wireless|hub|storage|card reader", re.I)
ID = re.compile(r"\b([0-9a-f]{4}):([0-9a-f]{4})\b", re.I)


def es_camara(vid, descripcion):
    return vid.lower() in MARCAS and not NO_CAMARA.search(descripcion or "")


def buscar(salida, preferida=None):
    """Devuelve 'vvvv:pppp' de la primera camara en la salida de usbipd list / lsusb (o None)."""
    for linea in salida.splitlines():
        m = ID.search(linea)
        if not m:
            continue
        ident = f"{m.group(1)}:{m.group(2)}".lower()
        if preferida:
            if ident == preferida.lower():
                return ident
            continue
        if es_camara(m.group(1), linea[m.end():]):
            return ident
    return None
