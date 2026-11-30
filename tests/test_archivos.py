"""Fase 3: explorador de la tarjeta SD (camara simulada)."""
import time
import urllib.request


def _esperar(cond, timeout=10):
    t = time.time()
    while time.time() - t < timeout:
        r = cond()
        if r:
            return r
        time.sleep(0.2)
    raise AssertionError("no paso a tiempo")


def test_tarjeta_sd_listar_miniatura_descargar_borrar(app_simulada):
    v0 = app_simulada.get("/api/sd")["version"]
    app_simulada.post("/api/sd/listar")
    sd = _esperar(lambda: (lambda r: r if r["version"] != v0 else None)(app_simulada.get("/api/sd")))
    assert len(sd["lista"]) == 12
    ruta = sd["lista"][0]["ruta"]

    def mini():
        try:
            return urllib.request.urlopen(app_simulada.url + "sd_mini" + ruta, timeout=5).read()
        except OSError:
            return None
    assert _esperar(mini)[:2] == b"\xff\xd8"
    n = app_simulada.get("/api/estado")["total"]
    assert app_simulada.post("/api/sd/descargar", {"rutas": [ruta, "/no/existe.JPG"]})["n"] == 1
    app_simulada.esperar_mensaje("sd descargado", desde=n)
    assert app_simulada.post("/api/sd/borrar", {"rutas": [ruta]})["n"] == 1
    assert all(a["ruta"] != ruta for a in app_simulada.get("/api/sd")["lista"])
