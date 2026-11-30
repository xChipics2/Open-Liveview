"""Fixtures comunes: la app con la camara SIMULADA, sin ventana (no toca la camara real ni la app abierta)."""
import json
import os
import subprocess
import sys
import time
import urllib.request

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(RAIZ, "app"), os.path.join(RAIZ, "camera")]
SALIDA = os.path.join(RAIZ, "tests", "salida")


class Cliente:
    def __init__(self, url):
        self.url = url

    def get(self, ruta):
        return json.load(urllib.request.urlopen(self.url + ruta.lstrip("/"), timeout=10))

    def post(self, ruta, datos=None):
        req = urllib.request.Request(self.url + ruta.lstrip("/"), data=json.dumps(datos or {}).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=10))

    def esperar_mensaje(self, texto, desde=0, timeout=10):
        t = time.time()
        while time.time() - t < timeout:
            msgs = self.get(f"/api/estado?desde={desde}")["mensajes"]
            if any(m.startswith(texto) for m in msgs):
                return msgs
            time.sleep(0.2)
        raise AssertionError(f"no llego el mensaje '{texto}'")


@pytest.fixture(scope="session")
def app_simulada(tmp_path_factory):
    """Arranca guia_aurea_app.py --simulada --sin-ventana y devuelve un cliente HTTP."""
    fotos = tmp_path_factory.mktemp("fotos")
    proc = subprocess.Popen([sys.executable, os.path.join(RAIZ, "open_liveview.py"), "--simulada", "--sin-ventana",
                             "--fotos", str(fotos)], stdout=subprocess.PIPE, text=True, cwd=RAIZ)
    linea = proc.stdout.readline()
    assert linea.startswith("URL"), f"la app no arranco: {linea!r}"
    cli = Cliente(linea.split()[1])
    cli.fotos = fotos
    t = time.time()
    while time.time() - t < 30:
        e = cli.get("/api/estado")
        if e["conectada"] and e["fps"] > 0:
            break
        time.sleep(0.3)
    yield cli
    proc.terminate()
    proc.wait(10)


@pytest.fixture(scope="session")
def salida():
    os.makedirs(SALIDA, exist_ok=True)
    return SALIDA
