"""Fase 2: leer y cambiar ajustes de la camara (validacion + app con camara simulada en modo P)."""
import time

import ajustes_camara as aj

AJ = {"iso": {"valor": "400", "opciones": ["Auto", "400", "800"], "solo_lectura": False},
      "aperture": {"valor": "4", "opciones": ["4"], "solo_lectura": False},
      "artist": {"valor": "", "solo_lectura": False}}


def test_validar():
    assert aj.validar("iso", "800", AJ) is None
    assert "no valido" in aj.validar("iso", "999", AJ)
    assert "no permitido" in aj.validar("autoexposuremode", "Manual", AJ)   # el dial no se cambia por USB
    assert aj.validar("artist", "Alejandro", AJ) is None
    assert "largo" in aj.validar("artist", "x" * 100, AJ)


def _esperar_ajustes(cli, cond, timeout=8):
    t = time.time()
    while time.time() - t < timeout:
        a = cli.get("/api/ajustes")["ajustes"]
        if cond(a):
            return a
        time.sleep(0.2)
    raise AssertionError("los ajustes no cambiaron")


def test_ajustes_y_estado_llegan(app_simulada):
    a = _esperar_ajustes(app_simulada, lambda a: "iso" in a)
    assert "800" in a["iso"]["opciones"]
    assert len(a["aperture"]["opciones"]) == 1            # modo P: la camara elige la apertura
    t = time.time()
    while not app_simulada.get("/api/estado")["camara"] and time.time() - t < 8:
        time.sleep(0.3)
    cam = app_simulada.get("/api/estado")["camara"]
    assert cam["modo"] == "P" and cam["bateria"]


def test_cambiar_iso(app_simulada):
    n = app_simulada.get("/api/estado")["total"]
    app_simulada.post("/api/ajuste", {"clave": "iso", "valor": "800"})
    app_simulada.esperar_mensaje("ajuste: iso=800", desde=n)
    _esperar_ajustes(app_simulada, lambda a: a["iso"]["valor"] == "800")
    app_simulada.post("/api/ajuste", {"clave": "iso", "valor": "400"})
    _esperar_ajustes(app_simulada, lambda a: a["iso"]["valor"] == "400")


def test_valor_invalido_da_error(app_simulada):
    n = app_simulada.get("/api/estado")["total"]
    app_simulada.post("/api/ajuste", {"clave": "iso", "valor": "123456"})
    app_simulada.esperar_mensaje("error", desde=n)
