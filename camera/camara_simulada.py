#!/usr/bin/env python3
"""
Camara simulada para Guia Aurea: habla EXACTAMENTE el mismo protocolo que gphoto_server.py,
pero sin camara, sin WSL y sin USB. Sirve para probar la app y la interfaz en cualquier momento.

Simula:
  - vista en vivo a 30 fps (960x640, 3:2) con una escena de prueba y un elemento en movimiento
  - dos planos de profundidad: el "sujeto" (centro-derecha) y el fondo. Tocar para enfocar
    enfoca el plano tocado y desenfoca el otro, como una camara real.
  - zoom del sensor 5x / 10x (cuadros de 1200x800 con mas detalle)
  - autoenfoque, disparo (guarda un JPEG) y los mismos mensajes que el servidor real

Uso (lo lanza la app con --simulada; tambien se puede usar a mano):
  py camera/camara_simulada.py [--video archivo.mp4]

Protocolo: igual que gphoto_server.py (ordenes por stdin, salida binaria por stdout).
"""
import argparse
import datetime
import json
import os
import queue
import struct
import sys
import threading
import time

import math

import cv2
import numpy as np

import ajustes_camara as aj
from tarjeta_simulada import SDSimulada

ISOS = ["Auto"] + [str(v) for v in (100, 125, 160, 200, 250, 320, 400, 500, 640, 800, 1000, 1250, 1600, 2000, 2500,
                                    3200, 4000, 5000, 6400, 8000, 10000, 12800, 16000, 25600)]
APERTURAS = ["4", "4.5", "5", "5.6", "6.3", "7.1", "8", "9", "10", "11", "13", "14", "16", "18", "20", "22", "25", "29", "32"]
VELOCIDADES = ["30", "15", "8", "4", "2", "1", "0.5", "1/4", "1/8", "1/15", "1/30", "1/60", "1/125", "1/250", "1/500",
               "1/1000", "1/2000", "1/4000"]
COMP = ["-3", "-2.6", "-2.3", "-2", "-1.6", "-1.3", "-1", "-0.6", "-0.3", "0", "0.3", "0.6", "1", "1.3", "1.6", "2", "2.3", "2.6", "3"]


def ajustes_simulados(modo):
    """Mismos ajustes y opciones que la M50 Mark II real."""
    manual_ap = modo in ("Manual", "AV")
    manual_ve = modo in ("Manual", "TV")
    r = lambda valor, opciones: {"valor": valor, "opciones": opciones, "solo_lectura": False}
    return {
        "iso": r("400", ISOS),
        "aperture": r("5.6", APERTURAS if manual_ap else ["5.6"]),
        "shutterspeed": r("1/60", VELOCIDADES if manual_ve else ["1/60"]),
        "exposurecompensation": r("0", COMP),
        "whitebalance": r("Auto", ["Auto", "AWB White", "Daylight", "Shadow", "Cloudy", "Tungsten", "Fluorescent",
                                   "Flash", "Manual", "Color Temperature"]),
        "colortemperature": r("5200", [str(k) for k in range(2500, 10001, 100)]),
        "imageformat": r("RAW", ["L", "M", "S1", "RAW + L", "RAW", "cRAW + L", "cRAW"]),
        "capturetarget": r("Internal RAM", ["Internal RAM", "Memory card"]),
        "afmethod": r("LiveFace", ["LiveFace", "LiveSpotAF", "Live", "LiveZone"]),
        "focusmode": r("One Shot", ["One Shot", "AI Servo"]),
        "meteringmode": r("Evaluative", ["Evaluative", "Partial", "Spot", "Center-weighted average"]),
        "picturestyle": r("Neutral", ["Auto", "Standard", "Portrait", "Landscape", "Fine detail", "Neutral",
                                      "Faithful", "Monochrome"]),
        "drivemode": r("Single", ["Single", "Continuous high speed", "Continuous low speed", "Timer 10 sec",
                                  "Timer 2 sec", "Continuous timer"]),
        "aeb": r("off", ["off", "+/- 1/3", "+/- 2/3", "+/- 1", "+/- 1 1/3", "+/- 1 2/3", "+/- 2"]),
        "artist": {"valor": "", "solo_lectura": False},
        "copyright": {"valor": "", "solo_lectura": False},
    }


def _segundos(v):
    try:
        if "/" in v:
            a, b = v.split("/")
            return float(a) / float(b)
        return float(v)
    except ValueError:
        return 1 / 60


def ganancia(aj_):
    """Brillo relativo segun la exposicion (para que los medidores y zebras reaccionen a los ajustes)."""
    iso = aj_["iso"]["valor"]
    ev = math.log2((400 if iso == "Auto" else float(iso)) / 400)
    ev += math.log2(_segundos(aj_["shutterspeed"]["valor"]) / (1 / 60))
    ev -= 2 * math.log2(float(aj_["aperture"]["valor"]) / 5.6)
    ev += float(aj_["exposurecompensation"]["valor"])
    return 2 ** max(-4.0, min(4.0, ev))

ANCHO, ALTO = 2400, 1600          # resolucion interna de la escena (para que el zoom tenga detalle)
VISTA = (960, 640)                # vista en vivo normal
VISTA_ZOOM = (1200, 800)          # vista con zoom del sensor (como la M50 Mark II)
SUJETO = (0.62, 0.55, 0.42)       # centro x, y y radio relativo (al alto) del plano "cercano"

salida = sys.stdout.buffer
candado = threading.Lock()
ordenes = queue.Queue()


def enviar(tipo, datos):
    with candado:
        salida.write(tipo + struct.pack("<I", len(datos)) + datos)
        salida.flush()


def mensaje(texto):
    try:
        enviar(b"M", texto.encode("utf-8", "replace"))
    except (OSError, ValueError):
        pass


def leer_ordenes():
    for linea in sys.stdin:
        ordenes.put(linea.strip())
    ordenes.put("quit")


def escena_base():
    """Escena de prueba con textura fina (para peaking), degradados (zebras/falso color) y colores (vectorscopio)."""
    img = np.zeros((ALTO, ANCHO, 3), np.uint8)
    # fondo: degradado de sombras a luces + pared con textura
    y = np.linspace(0, 1, ALTO)[:, None]
    x = np.linspace(0, 1, ANCHO)[None, :]
    base = (40 + 150 * x * (0.6 + 0.4 * y)).astype(np.float32)
    img[..., 0] = np.clip(base * 0.95, 0, 255)
    img[..., 1] = np.clip(base * 0.85, 0, 255)
    img[..., 2] = np.clip(base * 0.90, 0, 255)
    rng = np.random.default_rng(7)
    ruido = rng.normal(0, 6, (ALTO, ANCHO, 1)).astype(np.float32)
    img = np.clip(img.astype(np.float32) + ruido, 0, 255).astype(np.uint8)
    # carta de colores arriba a la izquierda
    colores = [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0), (40, 90, 160), (255, 255, 255)]
    for i, c in enumerate(colores):
        x0 = 120 + i * 150
        cv2.rectangle(img, (x0, 120), (x0 + 130, 250), c, -1)
    # cuadricula de lineas finas en el fondo (detalle para el zoom)
    for gx in range(80, 900, 24):
        cv2.line(img, (gx, 380), (gx, 1450), (200, 200, 200), 1)
    cv2.putText(img, "BACKGROUND  -  Open Liveview simulated camera", (110, 1530), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (230, 230, 230), 3, cv2.LINE_AA)
    # zona casi quemada (para zebras) arriba a la derecha
    cv2.rectangle(img, (1950, 80), (2330, 330), (252, 252, 252), -1)
    cv2.putText(img, "LIGHT", (2060, 230), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (200, 200, 200), 5, cv2.LINE_AA)
    return img


def capa_sujeto():
    """Plano cercano: disco con texto fino y tono de piel (para la linea de piel del vectorscopio)."""
    cx, cy, r = int(SUJETO[0] * ANCHO), int(SUJETO[1] * ALTO), int(SUJETO[2] * ALTO)
    capa = np.zeros((ALTO, ANCHO, 3), np.uint8)
    mascara = np.zeros((ALTO, ANCHO), np.float32)
    cv2.circle(capa, (cx, cy), r, (120, 150, 205), -1, cv2.LINE_AA)       # tono piel (BGR)
    cv2.circle(mascara, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    for k, texto in enumerate(("SUBJECT", "focus here", "fine text 0123456789")):
        escala = (2.6, 1.6, 1.0)[k]
        (tw, th), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, 2)
        cv2.putText(capa, texto, (cx - tw // 2, cy - 90 + k * 110), cv2.FONT_HERSHEY_SIMPLEX, escala, (30, 30, 40), 2, cv2.LINE_AA)
    for i in range(16):   # rayos finos
        a = i * np.pi / 8
        cv2.line(capa, (cx, cy + 260), (int(cx + 190 * np.cos(a)), int(cy + 260 + 190 * np.sin(a))), (30, 30, 40), 2, cv2.LINE_AA)
    return capa, cv2.GaussianBlur(mascara, (0, 0), 2)[..., None]


NIVELES = (0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0)   # desenfoques precalculados (sigma en pixeles de la escena)


class Escena:
    """Precalcula cada plano con varios niveles de desenfoque (una vez, al arrancar) para que
    generar cada cuadro sea solo recortar, escalar y mezclar: 30 fps sin esfuerzo."""

    def __init__(self, video=None):
        self.video = cv2.VideoCapture(video) if video else None
        fondo = escena_base()
        sujeto, mascara = capa_sujeto()
        blur = lambda im, s: cv2.GaussianBlur(im, (0, 0), s) if s > 0 else im
        self.fondos = [blur(fondo, s) for s in NIVELES]
        self.sujetos = [blur(sujeto, s) for s in NIVELES]
        self.mascaras = [blur(mascara[..., 0], max(s, 1.0))[..., None] for s in NIVELES]
        # versiones ya reducidas para la vista normal (la mas usada)
        red = lambda im: cv2.resize(im, VISTA, interpolation=cv2.INTER_AREA)
        self.fondos_v = [red(f) for f in self.fondos]
        self.sujetos_v = [red(s) for s in self.sujetos]
        self.mascaras_v = [red(m)[..., None] for m in self.mascaras]
        self.foco = "nada"        # "nada" | "sujeto" | "fondo"
        self.nitidez = 0.0        # 0 = desenfocado, 1 = enfocado (transicion suave al enfocar)
        self.t0 = time.time()
        self.pos = 0.5            # enfoque manual: 0 = cerca, 1 = lejos (sujeto nitido en 0.3, fondo en 0.8)

    @staticmethod
    def _nivel(sigma):
        return int(np.argmin([abs(sigma - n) for n in NIVELES]))

    def _sigmas(self):
        b = NIVELES[-1]
        if self.foco == "sujeto":
            return b * (1 - self.nitidez), b * (0.4 + 0.6 * self.nitidez)
        if self.foco == "fondo":
            return b * (0.4 + 0.6 * self.nitidez), b * (1 - self.nitidez)
        if self.foco == "manual":
            return b * min(1, abs(self.pos - 0.3) * 4), b * min(1, abs(self.pos - 0.8) * 4)
        return b * 0.6, b * 0.6

    def _cuadro_video(self, zoom, cx, cy):
        ok, f = self.video.read()
        if not ok:
            self.video.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, f = self.video.read()
        f = cv2.resize(f, (ANCHO, ALTO)) if ok else self.fondos[0]
        return _ventana(f, zoom, cx, cy)

    def render(self, zoom=1, cx=0.5, cy=0.5):
        """Cuadro listo para enviar: vista normal (960x640) o ventana de zoom del sensor (1200x800)."""
        if self.video is not None:
            return self._cuadro_video(zoom, cx, cy)
        s_suj, s_fon = self._sigmas()
        i_suj, i_fon = self._nivel(s_suj), self._nivel(s_fon)
        if zoom <= 1:
            fon, suj, m = self.fondos_v[i_fon], self.sujetos_v[i_suj], self.mascaras_v[i_suj]
            escala = VISTA[0] / ANCHO
        else:   # recortar las tres capas, mezclar al tamano del recorte y escalar una sola vez
            w, h = int(ANCHO / zoom), int(ALTO / zoom)
            x0 = int(min(max(cx - 0.5 / zoom, 0.0), 1.0 - 1.0 / zoom) * ANCHO)
            y0 = int(min(max(cy - 0.5 / zoom, 0.0), 1.0 - 1.0 / zoom) * ALTO)
            sl = (slice(y0, y0 + h), slice(x0, x0 + w))
            m = self.mascaras[i_suj][sl]
            mezcla = (self.fondos[i_fon][sl].astype(np.float32) * (1 - m) + self.sujetos[i_suj][sl].astype(np.float32) * m).astype(np.uint8)
            return cv2.resize(mezcla, VISTA_ZOOM, interpolation=cv2.INTER_CUBIC)
        img = (fon.astype(np.float32) * (1 - m) + suj.astype(np.float32) * m).astype(np.uint8)
        if escala:   # elementos vivos solo en la vista normal (para notar que se mueve)
            t = time.time() - self.t0
            px = int(VISTA[0] * (0.15 + 0.1 * np.sin(t * 1.3)))
            cv2.circle(img, (px, int(VISTA[1] * 0.82)), 14, (60, 200, 255), -1, cv2.LINE_AA)
            cv2.putText(img, datetime.datetime.now().strftime("%H:%M:%S.%f")[:-4], (VISTA[0] - 230, VISTA[1] - 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        return img

    def foto(self):
        """Foto a resolucion completa de la escena con el enfoque actual."""
        s_suj, s_fon = self._sigmas()
        i_suj, i_fon = self._nivel(s_suj), self._nivel(s_fon)
        m = self.mascaras[i_suj]
        return (self.fondos[i_fon].astype(np.float32) * (1 - m) + self.sujetos[i_suj].astype(np.float32) * m).astype(np.uint8)

    def plano_en(self, fx, fy):
        cx, cy, r = SUJETO
        return "sujeto" if ((fx - cx) * ANCHO) ** 2 + ((fy - cy) * ALTO) ** 2 <= (r * ALTO) ** 2 else "fondo"


def _ventana(img, zoom, cx, cy):
    """Ventana de zoom del sensor centrada en (cx, cy), limitada a los bordes como la camara real."""
    if zoom <= 1:
        return cv2.resize(img, VISTA, interpolation=cv2.INTER_AREA)
    alto, ancho = img.shape[:2]
    w, h = int(ancho / zoom), int(alto / zoom)
    x0 = int(min(max(cx - 0.5 / zoom, 0.0), 1.0 - 1.0 / zoom) * ancho)
    y0 = int(min(max(cy - 0.5 / zoom, 0.0), 1.0 - 1.0 / zoom) * alto)
    return cv2.resize(img[y0:y0 + h, x0:x0 + w], VISTA_ZOOM, interpolation=cv2.INTER_CUBIC)


def ruta_windows(ruta):
    """/mnt/c/Users/x -> C:\\Users\\x (la app manda rutas de WSL)."""
    if ruta.startswith("/mnt/") and len(ruta) > 6:
        return ruta[5].upper() + ":" + ruta[6:].replace("/", os.sep)
    return ruta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", help="usar un video en bucle en vez de la escena de prueba")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--modo", default="P", choices=["P", "AV", "TV", "Manual"], help="modo del dial simulado")
    ap.add_argument("--marca", default="canon", choices=["canon", "generica"],
                    help="canon = M50 Mark II (todo); generica = otra marca sin zoom del sensor, punto AF ni foco manual")
    args = ap.parse_args()

    threading.Thread(target=leer_ordenes, daemon=True).start()
    esc = Escena(args.video)
    zoom, zx, zy = 1, 0.5, 0.5
    af_hasta = 0.0
    importar = None
    sd = SDSimulada(esc)
    periodo = 1.0 / args.fps
    canon = args.marca == "canon"
    caps = {"modelo": "Canon EOS M50m2 (simulated)" if canon else "Nikon Z 6 (simulated)", "af": "canon" if canon else "drive",
            "zoom_sensor": canon, "tocar_af": canon, "foco_manual": "canon" if canon else None}
    mensaje("camara conectada")
    mensaje("capacidades: " + json.dumps(caps))
    mensaje("energia: autopoweroff=60 (simulada), batterylevel=100%")
    mensaje("autoapagado desactivado mientras la app esta abierta (estaba en 60 s)")
    ajustes = ajustes_simulados(args.modo)
    estado = {"bateria": "100%", "disparos": "35849", "modo": args.modo, "lente": "EF-S55-250mm f/4-5.6 IS II (simulado)"}
    mensaje(aj.mensaje_ajustes(ajustes))
    proximo_estado = 0.0
    sig = time.time()
    while True:
        while not ordenes.empty():
            orden = ordenes.get_nowait()
            if orden == "quit":
                return
            if orden == "af" or orden.startswith("af_punto "):
                if orden.startswith("af_punto ") and zoom == 1:
                    _, fx, fy = orden.split()
                    esc.foco = esc.plano_en(float(fx), float(fy))
                elif esc.foco == "nada":
                    esc.foco = esc.plano_en(zx, zy)
                esc.nitidez = 0.0
                af_hasta = time.time() + 0.6
                mensaje("enfocando")
            elif orden == "ajustes":
                mensaje(aj.mensaje_ajustes(ajustes))
            elif orden.startswith("poner "):
                partes = orden.split(" ", 2)
                clave, valor = partes[1], (partes[2] if len(partes) > 2 else "")
                error = aj.validar(clave, valor, ajustes)
                if error:
                    mensaje("error: " + error)
                else:
                    ajustes[clave]["valor"] = valor
                    mensaje(f"ajuste: {clave}={valor}")
                    mensaje(aj.mensaje_ajustes(ajustes))
            elif orden == "sincronizar_hora":
                mensaje("hora sincronizada")
            elif orden.startswith("zoom ") and not caps["zoom_sensor"]:
                mensaje("zoom nativo: 1x")
            elif orden.startswith("foco ") and not caps["foco_manual"]:
                mensaje("error: no pude mover el foco (esta camara no permite mover el foco por USB)")
            elif orden.startswith("zoom "):
                _, nivel, fx, fy = orden.split()
                zoom = int(nivel) if nivel in ("1", "5", "10") else 1
                zx, zy = float(fx), float(fy)
                mensaje(f"zoom nativo: {zoom}x")
            elif orden.startswith("foco "):
                _, direccion, tamano, veces = orden.split()
                d = {"1": 0.01, "2": 0.04, "3": 0.12}.get(tamano, 0.01) * int(veces) * (-1 if direccion == "Near" else 1)
                esc.foco, esc.pos = "manual", min(1.0, max(0.0, esc.pos + d))
                time.sleep(0.05 * int(veces))
                mensaje("foco movido")
            elif orden.startswith("sd_"):
                sd.atender(orden, mensaje, ruta_windows)
            elif orden.startswith("importar "):
                importar = ruta_windows(orden[9:].strip())
            elif orden == "boton_fisico" and importar:          # solo pruebas: simula el disparador de la camara
                os.makedirs(importar, exist_ok=True)
                nombre = datetime.datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f")[:-3] + ".jpg"
                cv2.imwrite(os.path.join(importar, nombre), esc.foto(), [cv2.IMWRITE_JPEG_QUALITY, 92])
                mensaje("foto importada: " + nombre)
            elif orden.startswith("shoot "):
                mensaje("disparando")
                carpeta = ruta_windows(orden[6:].strip())
                os.makedirs(carpeta, exist_ok=True)
                nombre = datetime.datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f")[:-3] + ".jpg"   # con milisegundos
                foto = esc.foto()
                g = ganancia(ajustes)
                if abs(g - 1) > 0.01:
                    foto = cv2.convertScaleAbs(foto, alpha=g)      # la foto refleja la exposicion (bracketing)
                cv2.imwrite(os.path.join(carpeta, nombre), foto, [cv2.IMWRITE_JPEG_QUALITY, 92])
                time.sleep(0.4)
                mensaje("foto guardada: " + nombre)
        # transicion del enfoque
        if af_hasta:
            esc.nitidez = min(1.0, esc.nitidez + 0.12)
            if time.time() >= af_hasta:
                esc.nitidez = 1.0
                af_hasta = 0.0
                mensaje("enfoque listo")
        if time.time() >= proximo_estado:
            proximo_estado = time.time() + 4.0
            mensaje(aj.mensaje_estado(estado))
        cuadro = esc.render(zoom, zx, zy)
        g = ganancia(ajustes)
        if abs(g - 1) > 0.01:
            cuadro = cv2.convertScaleAbs(cuadro, alpha=g)
        ok, jpg = cv2.imencode(".jpg", cuadro, [cv2.IMWRITE_JPEG_QUALITY, 85])
        try:
            enviar(b"F", jpg.tobytes())
        except (OSError, ValueError):
            return
        sig += periodo
        espera = sig - time.time()
        if espera > 0:
            time.sleep(espera)
        else:
            sig = time.time()


if __name__ == "__main__":
    main()
