"""La app completa con la camara simulada: servidor HTTP, vista en vivo, enfoque, zoom y disparo."""
import os
import time
import urllib.request

import cv2
import numpy as np


def _cuadro(cli):
    """Lee un cuadro del stream MJPEG."""
    r = urllib.request.urlopen(cli.url + "stream", timeout=10)
    buf = b""
    while True:
        buf += r.read(32768)
        a = buf.find(b"\xff\xd8")
        b = buf.find(b"\xff\xd9", a + 2)
        if a >= 0 and b > a:
            r.close()
            return cv2.imdecode(np.frombuffer(buf[a:b + 2], np.uint8), cv2.IMREAD_COLOR)


def test_conectada_a_30_fps(app_simulada):
    e = app_simulada.get("/api/estado")
    assert e["conectada"]
    t = time.time()                      # la medicion de fps se estabiliza en 1-2 s (p. ej. tras un reinicio)
    while app_simulada.get("/api/estado")["fps"] < 20 and time.time() - t < 6:
        time.sleep(0.5)
    assert app_simulada.get("/api/estado")["fps"] >= 20


def test_stream_entrega_cuadros_3_2(app_simulada):
    img = _cuadro(app_simulada)
    assert img.shape[:2] == (640, 960)


def test_tocar_para_enfocar(app_simulada):
    n = app_simulada.get("/api/estado")["total"]
    app_simulada.post("/api/enfocar", {"x": 0.62, "y": 0.55})
    app_simulada.esperar_mensaje("enfoque listo", desde=n)


def test_zoom_del_sensor_cambia_resolucion(app_simulada):
    app_simulada.post("/api/zoom", {"nivel": 5, "x": 0.6, "y": 0.5})
    time.sleep(0.8)
    assert _cuadro(app_simulada).shape[:2] == (800, 1200)
    app_simulada.post("/api/zoom", {"nivel": 1, "x": 0.5, "y": 0.5})
    time.sleep(0.8)
    assert _cuadro(app_simulada).shape[:2] == (640, 960)


def test_disparo_guarda_foto(app_simulada):
    n = app_simulada.get("/api/estado")["total"]
    app_simulada.post("/api/disparar")
    msgs = app_simulada.esperar_mensaje("foto guardada", desde=n)
    nombre = [m for m in msgs if m.startswith("foto guardada")][0].split(":", 1)[1].strip()
    assert os.path.isfile(os.path.join(app_simulada.fotos, nombre))
    assert nombre in app_simulada.get("/api/estado")["fotos"]


def test_archivos_web_y_bloqueo_de_rutas(app_simulada):
    for ruta in ("css/app.css", "js/estado.js", "js/guias.js", "js/asistentes.js", "js/interfaz.js"):
        assert urllib.request.urlopen(app_simulada.url + ruta, timeout=5).status == 200
    for malo in ("js/../../camara.py", "js/..%2F..%2Fcamara.py", "css/noexiste.css"):
        try:
            urllib.request.urlopen(app_simulada.url + malo, timeout=5)
            raise AssertionError(f"debio fallar: {malo}")
        except urllib.error.HTTPError as e:
            assert e.code == 404
