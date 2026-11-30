"""Fase 3 (lado WSL): enfoque manual motorizado e importacion de fotos tomadas con el boton fisico.

Lo usa gphoto_server.py. Separado para que el servidor no crezca.
"""
import datetime
import time

TAMANOS = ("1", "2", "3")


PASOS_NUMERICOS = {"1": 10, "2": 60, "3": 300}      # Nikon: manualfocusdrive es un numero de pasos (+ lejos, - cerca)


def mover_foco(cam, poner, direccion, tamano, veces, tipo="canon"):
    """Canon: manualfocusdrive = 'Near N' / 'Far N' (N = 1 fino, 2 medio, 3 grueso). Nikon: pasos numericos.
    Requiere vista en vivo y lente en AF."""
    if direccion not in ("Near", "Far") or tamano not in TAMANOS:
        raise ValueError("foco: usa Near|Far y tamano 1-3")
    if not tipo:
        raise ValueError("esta camara no permite mover el foco por USB")
    for _ in range(max(1, min(200, int(veces)))):
        if tipo == "rango":
            poner(cam, "manualfocusdrive", PASOS_NUMERICOS[tamano] * (1 if direccion == "Far" else -1))
        else:
            poner(cam, "manualfocusdrive", f"{direccion} {tamano}")
        time.sleep(0.12)                       # el motor necesita un momento entre pasos
    if tipo == "rango":
        return
    try:
        poner(cam, "manualfocusdrive", "None")
    except Exception:
        pass


class Importador:
    """Revisa los eventos de la camara cada medio segundo: si aparece un archivo que no pedimos
    (se disparo con el boton fisico), lo descarga a la carpeta de fotos."""

    def __init__(self):
        self.carpeta = None
        self.proximo = 0.0

    def revisar(self, cam, gp, descargar, mensaje):
        if not self.carpeta or time.time() < self.proximo:
            return
        self.proximo = time.time() + 0.5
        base = None
        guardados = []
        for _ in range(6):
            tipo, dato = cam.wait_for_event(1)
            if tipo == gp.GP_EVENT_FILE_ADDED:
                base = base or datetime.datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f")[:-3]
                guardados.append(descargar(cam, dato, self.carpeta, base))
            elif tipo == gp.GP_EVENT_TIMEOUT:
                break
        if guardados:
            mensaje("foto importada: " + ", ".join(guardados))
