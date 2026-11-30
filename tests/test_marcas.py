"""Soporte de otras marcas: deteccion por USB, nombres de modo y la interfaz con una camara 'generica'."""
import os
import subprocess
import sys
import time

import pytest
from conftest import RAIZ, Cliente

import usb_camara
from ajustes_camara import normalizar_modo

USBIPD = """Connected:
BUSID  VID:PID    DEVICE                                                        STATE
1-3    04a9:1795  Canon MG3600 series                                           Not shared
1-4    054c:09cc  Wireless Controller                                           Not shared
2-1    04b0:0442  Nikon Z 6                                                     Shared
"""


def test_detecta_camara_y_descarta_impresoras_y_mandos():
    assert usb_camara.buscar(USBIPD) == "04b0:0442"
    assert usb_camara.buscar("Bus 001 Device 004: ID 04a9:32f9 Canon, Inc. Canon Digital Camera") == "04a9:32f9"
    assert usb_camara.buscar("1-1 046d:085c C922 Pro Stream Webcam  Not shared") is None
    assert usb_camara.buscar(USBIPD, preferida="04a9:1795") == "04a9:1795"      # --usb manda


def test_modos_de_otras_marcas():
    assert [normalizar_modo(m) for m in ("A", "S", "M", "P", "Av", "Shutter Priority", "Auto")] == \
        ["AV", "TV", "Manual", "P", "AV", "TV", "Auto"]


@pytest.fixture(scope="module")
def app_generica(tmp_path_factory):
    proc = subprocess.Popen([sys.executable, os.path.join(RAIZ, "open_liveview.py"), "--simulada", "--marca-simulada", "generica",
                             "--sin-ventana", "--fotos", str(tmp_path_factory.mktemp("fotos_gen"))],
                            stdout=subprocess.PIPE, text=True, cwd=RAIZ)
    cli = Cliente(proc.stdout.readline().split()[1])
    t = time.time()
    while not cli.get("/api/estado")["capacidades"] and time.time() - t < 30:
        time.sleep(0.3)
    yield cli
    proc.terminate()
    proc.wait(10)


def test_camara_generica_informa_lo_que_puede_hacer(app_generica):
    caps = app_generica.get("/api/estado")["capacidades"]
    assert caps["modelo"].startswith("Nikon") and caps["af"] == "drive"
    assert caps["zoom_sensor"] is False and caps["foco_manual"] is None
    n = app_generica.get("/api/estado")["total"]
    app_generica.post("/api/enfocar", {})
    app_generica.esperar_mensaje("enfoque listo", desde=n)
    n = app_generica.get("/api/estado")["total"]
    app_generica.post("/api/disparar")
    app_generica.esperar_mensaje("foto guardada", desde=n)
