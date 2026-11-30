"""Intervalometro + timelapse y bracketing HDR con la camara simulada."""
import os
import time


def _esperar_fin(cli, timeout=60):
    t = time.time()
    while time.time() - t < timeout:
        s = cli.get("/api/estado")["secuencia"]
        if not s["activo"] and s.get("tipo"):
            return s
        time.sleep(0.4)
    raise AssertionError("la secuencia no termino")


def test_intervalometro_con_video(app_simulada):
    r = app_simulada.post("/api/secuencia", {"tipo": "intervalo", "intervalo": 0.5, "cantidad": 3,
                                             "video": True, "fps": 10, "deflicker": True})
    assert r["ok"], r
    s = _esperar_fin(app_simulada)
    carpeta = os.path.join(app_simulada.fotos, s["carpeta"])
    fotos = [f for f in os.listdir(carpeta) if f.lower().endswith(".jpg")]
    assert len(fotos) == 3
    assert any(f.endswith(".mp4") for f in os.listdir(carpeta))


def test_bracketing_con_fusion(app_simulada):
    r = app_simulada.post("/api/secuencia", {"tipo": "bracketing", "fotos": 3, "paso": 1, "fusionar": True})
    assert r["ok"], r
    s = _esperar_fin(app_simulada)
    assert os.path.exists(os.path.join(app_simulada.fotos, s["carpeta"], "hdr_fusion.jpg"))


def test_no_dos_secuencias_a_la_vez(app_simulada):
    app_simulada.post("/api/secuencia", {"tipo": "intervalo", "intervalo": 2, "cantidad": 3, "video": False})
    r = app_simulada.post("/api/secuencia", {"tipo": "bracketing", "fotos": 3, "paso": 1})
    assert not r["ok"]
    app_simulada.post("/api/secuencia/detener", {})
    _esperar_fin(app_simulada)


def test_apilado_de_enfoque(app_simulada):
    assert app_simulada.post("/api/foco", {"dir": "Near", "tamano": "3", "veces": 2})["ok"]
    r = app_simulada.post("/api/secuencia", {"tipo": "apilado", "fotos": 4, "pasos": 3, "tamano": "3", "fusionar": True})
    assert r["ok"], r
    s = _esperar_fin(app_simulada)
    assert s["paso"] == 4
    assert os.path.exists(os.path.join(app_simulada.fotos, s["carpeta"], "apilado_fusion.jpg"))


def test_importar_foto_del_boton_fisico(tmp_path):
    import eventos_camara as ev

    class GP:
        GP_EVENT_FILE_ADDED, GP_EVENT_TIMEOUT = 2, 1

    class Cam:
        eventos = [(2, "IMG_0001.JPG"), (1, None)]

        def wait_for_event(self, ms):
            return self.eventos.pop(0) if self.eventos else (1, None)

    avisos = []
    imp = ev.Importador()
    imp.carpeta = str(tmp_path)
    imp.revisar(Cam(), GP, lambda cam, dato, carpeta, base: base + ".jpg", avisos.append)
    assert avisos and avisos[0].startswith("foto importada: foto_")
