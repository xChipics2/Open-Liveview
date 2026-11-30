"""Rutas HTTP extra: explorador de la tarjeta SD y webcam virtual con nombre propio.

guia_aurea_app.py llama a get()/post() antes de sus propias rutas; si devuelven True, la peticion ya se atendio.
"""
from urllib.parse import unquote

import webcam_windows

APP = None
BASE = None            # funcion -> carpeta raiz de las fotos (~/Pictures/GuiaAurea o --fotos)
_pedidas = set()       # miniaturas ya pedidas a la camara


def configurar(app, base):
    global APP, BASE
    APP, BASE = app, base


def carpeta_fotos():
    """Carpeta donde se guardan las fotos."""
    return BASE()


def _bytes(h, cuerpo, tipo, codigo=200):
    h.send_response(codigo)
    h.send_header("Content-Type", tipo)
    h.send_header("Content-Length", str(len(cuerpo)))
    h.send_header("Cache-Control", "no-store")
    h.end_headers()
    h.wfile.write(cuerpo)


def get(h, url):
    p = url.path
    if p == "/api/webcam":
        h._json({"disponible": webcam_windows.disponible(), "instalada": webcam_windows.instalada()})
    elif p == "/api/sd":
        h._json({"version": APP.cam.sd_version, "lista": APP.cam.sd_lista})
    elif p.startswith("/sd_mini/"):
        ruta = unquote(p[len("/sd_mini"):])
        datos = APP.cam.sd_minis.get(ruta)
        if datos:
            _bytes(h, datos, "image/jpeg")
        else:
            if ruta not in _pedidas and not APP.cam.ocupado:
                _pedidas.add(ruta)
                APP.cam.sd("mini", ruta)
            _bytes(h, b"", "text/plain", 404)
    else:
        return False
    return True


def _rutas_sd(datos):
    validas = {a["ruta"] for a in APP.cam.sd_lista}
    return [r for r in datos.get("rutas", []) if r in validas]      # solo rutas que la camara listo


def post(h, url, datos):
    p = url.path
    if p == "/api/webcam":
        ok = webcam_windows.instalar() if datos.get("accion") == "instalar" else webcam_windows.desinstalar()
        h._json({"ok": bool(ok)})
    elif p == "/api/sd/listar":
        _pedidas.clear()
        APP.cam.sd("listar")
        h._json({"ok": True})
    elif p == "/api/sd/descargar":
        rutas = _rutas_sd(datos)
        for r in rutas:
            APP.cam.sd("descargar", r, carpeta_fotos())
        h._json({"ok": True, "n": len(rutas)})
    elif p == "/api/sd/borrar":
        rutas = _rutas_sd(datos)            # la interfaz pide confirmacion antes de llamar aqui
        for r in rutas:
            APP.cam.sd("borrar", r)
            APP.cam.sd_minis.pop(r, None)
        APP.cam.sd_lista = [a for a in APP.cam.sd_lista if a["ruta"] not in rutas]
        APP.cam.sd_version += 1
        h._json({"ok": True, "n": len(rutas)})
    else:
        return False
    return True
