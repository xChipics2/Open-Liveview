"""
Ajustes de la camara que la app puede leer y cambiar (fase 2). Lo usan gphoto_server.py (en WSL, con gphoto2)
y camara_simulada.py (sin gphoto2): por eso este modulo NO importa gphoto2 al cargar.

Mensajes que produce el servidor:
  "ajustes: {json}"  -> {clave: {"valor": v, "opciones": [...], "solo_lectura": bool}}
  "estado: {json}"   -> {"bateria", "disparos", "modo", "lente"}
"""
import json

# Ajustes editables que muestra la app (ver CLAUDE.md: el modo del dial NO se cambia por USB)
AJUSTES = ("iso", "aperture", "shutterspeed", "exposurecompensation", "whitebalance", "colortemperature",
           "imageformat", "capturetarget", "afmethod", "focusmode", "meteringmode", "picturestyle",
           "drivemode", "aeb", "artist", "copyright")
# Estado de solo lectura que se informa periodicamente
# "modo": la M50m2 reporta la posicion real del dial en autoexposuremodedial (autoexposuremode puede quedarse en P);
# se prueba en orden y se usa el primero que exista.
ESTADO = {"bateria": ("batterylevel",), "disparos": ("availableshots",),
          "modo": ("autoexposuremodedial", "autoexposuremode", "expprogram", "exposureprogram"), "lente": ("lensname",)}
# Otras marcas llaman distinto a algunos ajustes: se prueba en orden (la app siempre usa el nombre de la izquierda)
ALIAS = {"aperture": ("aperture", "f-number"), "shutterspeed": ("shutterspeed", "shutterspeed2"),
         "whitebalance": ("whitebalance",), "afmethod": ("afmethod", "liveviewaffocus", "focusarea"),
         "picturestyle": ("picturestyle", "picturecontrol", "filmsimulation", "creativestyle"),
         "drivemode": ("drivemode", "capturemode", "stillcapturemode")}
# Fabricantes de camaras (id de vendedor USB): para encontrar la camara entre los dispositivos USB
MARCAS = {"04a9": "Canon", "04b0": "Nikon", "054c": "Sony", "04cb": "Fujifilm", "04da": "Panasonic",
          "07b4": "OM System / Olympus", "25fb": "Pentax", "0a17": "Pentax", "1a98": "Leica", "1003": "Sigma",
          "2672": "GoPro"}
# Modo de exposicion: cada marca lo nombra distinto; la app usa P / AV / TV / Manual
MODOS = {"a": "AV", "av": "AV", "aperture priority": "AV", "s": "TV", "tv": "TV", "shutter priority": "TV",
         "m": "Manual", "manual": "Manual", "p": "P", "program": "P"}
TEXTO_LIBRE = ("artist", "copyright")      # se aceptan textos, el resto debe ser una de las opciones


def leer_ajustes(cam, gp):
    """Valor y opciones de cada ajuste (los que la camara no tenga se omiten)."""
    out = {}
    for clave in AJUSTES:
        w = nombre = None
        for nombre in ALIAS.get(clave, (clave,)):
            try:
                w = cam.get_single_config(nombre)
                break
            except gp.GPhoto2Error:
                continue
        if w is None:
            continue
        d = {"valor": w.get_value(), "solo_lectura": bool(w.get_readonly())}
        if nombre != clave:
            d["gp"] = nombre          # nombre real en esta camara (para cambiarlo)
        if w.get_type() in (gp.GP_WIDGET_RADIO, gp.GP_WIDGET_MENU):
            d["opciones"] = [w.get_choice(i) for i in range(w.count_choices())]
        out[clave] = d
    return out


def leer_estado(cam, gp):
    out = {}
    for nombre, claves in ESTADO.items():
        out[nombre] = None
        for clave in claves:
            try:
                out[nombre] = cam.get_single_config(clave).get_value()
                if nombre == "modo":
                    out[nombre] = normalizar_modo(out[nombre])
                break
            except gp.GPhoto2Error:
                continue
    return out


def normalizar_modo(valor):
    """'A' (Nikon/Sony), 'Aperture Priority', 'Av'... -> 'AV'. Los que no se reconocen quedan igual."""
    return MODOS.get(str(valor).strip().lower(), valor)


def validar(clave, valor, ajustes):
    """Devuelve un texto de error o None si el cambio es valido segun las opciones conocidas."""
    if clave not in AJUSTES:
        return f"ajuste no permitido: {clave}"
    if clave in TEXTO_LIBRE:
        return None if len(valor) <= 64 else "texto demasiado largo"
    info = ajustes.get(clave)
    if info is None:
        return f"la camara no tiene el ajuste {clave}"
    if info.get("solo_lectura"):
        return f"{clave} es de solo lectura"
    if "opciones" in info and valor not in info["opciones"]:
        return f"valor no valido para {clave}: {valor}"
    return None


def mensaje_ajustes(ajustes):
    return "ajustes: " + json.dumps(ajustes, ensure_ascii=False)


def mensaje_estado(estado):
    return "estado: " + json.dumps(estado, ensure_ascii=False)
