"""Actualizacion en caliente: cambiar el codigo del servidor de camara o de la interfaz NO requiere cerrar la app."""
import os
import time

from conftest import RAIZ


def _tocar(ruta):
    """Simula una edicion: adelanta la fecha de modificacion. Devuelve la original para restaurarla."""
    st = os.stat(ruta)
    os.utime(ruta, (st.st_atime, st.st_mtime + 5))
    return st


def test_servidor_se_reinicia_solo(app_simulada):
    ruta = os.path.join(RAIZ, "camera", "ajustes_camara.py")
    n = app_simulada.get("/api/estado")["total"]
    st = _tocar(ruta)
    try:
        msgs = app_simulada.esperar_mensaje("actualizando el servidor", desde=n, timeout=20)
        app_simulada.esperar_mensaje("camara conectada", desde=n + len(msgs) - 1, timeout=30)
        t = time.time()
        while not app_simulada.get("/api/estado")["conectada"] and time.time() - t < 20:
            time.sleep(0.3)
        assert app_simulada.get("/api/estado")["conectada"]
    finally:
        m = app_simulada.get("/api/estado")["total"]
        os.utime(ruta, (st.st_atime, st.st_mtime))
        # la restauracion provoca OTRO reinicio: esperarlo entero antes de seguir con otras pruebas
        msgs = app_simulada.esperar_mensaje("actualizando el servidor", desde=m, timeout=20)
        app_simulada.esperar_mensaje("camara conectada", desde=m + len(msgs) - 1, timeout=30)
        t = time.time()
        while not app_simulada.get("/api/estado")["conectada"] and time.time() - t < 30:
            time.sleep(0.3)


def test_version_web_cambia_al_editar_la_interfaz(app_simulada):
    ruta = os.path.join(RAIZ, "web", "js", "paneles.js")
    antes = app_simulada.get("/api/estado")["version_web"]
    st = _tocar(ruta)
    try:
        assert app_simulada.get("/api/estado")["version_web"] != antes
    finally:
        os.utime(ruta, (st.st_atime, st.st_mtime))
    assert app_simulada.get("/api/estado")["version_web"] == antes
