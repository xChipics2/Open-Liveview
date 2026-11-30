"""Compatibilidad entre marcas (lado de la camara). Cada camara gphoto2 expone ajustes distintos:
aqui se detecta que puede hacer la conectada y se usa la orden que corresponde a su marca.

  Canon EOS / PowerShot : eosremoterelease (AF con medio disparo), eoszoom + eoszoomposition (zoom del sensor y
                          punto de AF), manualfocusdrive "Near 1".."Far 3"
  Nikon                 : autofocusdrive (AF), manualfocusdrive con pasos numericos
  Sony, Fujifilm, Panasonic, Olympus...: vista en vivo, disparo y ajustes; el AF remoto depende del modelo

"capacidades: {json}" le dice a la interfaz que mostrar.
"""
import json


def _existe(cam, gp, nombre):
    try:
        return cam.get_single_config(nombre)
    except gp.GPhoto2Error:
        return None


def modelo(cam):
    try:
        return cam.get_abilities().model or "Camera"
    except Exception:
        return "Camera"


def detectar(cam, gp):
    w_foco = _existe(cam, gp, "manualfocusdrive")
    foco = None
    if w_foco is not None:
        foco = "rango" if w_foco.get_type() == gp.GP_WIDGET_RANGE else "canon"
    af = "canon" if _existe(cam, gp, "eosremoterelease") else ("drive" if _existe(cam, gp, "autofocusdrive") else None)
    zoom = bool(_existe(cam, gp, "eoszoom") and _existe(cam, gp, "eoszoomposition"))
    return {"modelo": modelo(cam), "af": af, "zoom_sensor": zoom, "tocar_af": zoom and af == "canon", "foco_manual": foco}


def mensaje_capacidades(caps):
    return "capacidades: " + json.dumps(caps, ensure_ascii=False)


def af_presionar(cam, caps, poner):
    """Empieza a enfocar. Devuelve cuantos segundos esperar antes de af_soltar (o None si no hay AF remoto)."""
    if caps.get("af") == "canon":
        poner(cam, "eosremoterelease", "Press Half")
        return 1.2
    if caps.get("af") == "drive":
        poner(cam, "autofocusdrive", 1)
        return 1.0
    return None


def af_soltar(cam, caps, poner):
    if caps.get("af") == "canon":
        poner(cam, "eosremoterelease", "Release Half")
    elif caps.get("af") == "drive":
        try:
            poner(cam, "autofocusdrive", 0)
        except Exception:
            pass
