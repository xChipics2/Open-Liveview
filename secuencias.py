"""
Fase 3: secuencias de disparo que corren en el proceso principal (siguen aunque la ventana se recargue).

- Intervalometro: N fotos cada X segundos -> video timelapse (con deflicker opcional).
- Bracketing HDR: varias fotos con distinta exposicion -> fusion automatica (Mertens, sin tone mapping).

Cada secuencia se guarda en su propia carpeta: <fotos>/<tipo>_<AAAAMMDD_HHMMSS>/
Necesita JPG (formato L o RAW + L) para el video y la fusion; con solo RAW guarda las fotos y avisa.
"""
import datetime
import glob
import math
import os
import threading
import time

import cv2
import numpy as np


def _segundos(v):
    try:
        if "/" in v:
            a, b = v.split("/")
            return float(a) / float(b)
        return float(v)
    except (ValueError, ZeroDivisionError):
        return 0.0


def _mas_cercano(opciones, objetivo, f):
    return min(opciones, key=lambda o: abs(f(o) - objetivo))


class Secuenciador:
    def __init__(self, cam, carpeta_fotos, avisar):
        self.cam = cam
        self.carpeta_fotos = carpeta_fotos      # funcion o texto (la carpeta puede cambiar con --fotos)
        self.avisar = avisar
        self.hilo = None
        self.cancelar = threading.Event()
        self.estado = {"activo": False}

    # ---------- utilidades ----------
    def _carpeta_base(self):
        return self.carpeta_fotos() if callable(self.carpeta_fotos) else self.carpeta_fotos

    def _nueva_carpeta(self, tipo):
        c = os.path.join(self._carpeta_base(), f"{tipo}_{datetime.datetime.now():%Y%m%d_%H%M%S}")
        os.makedirs(c, exist_ok=True)
        return c

    def _actualizar(self, **k):
        self.estado.update(k)

    def disparar_y_esperar(self, carpeta, timeout=40):
        """Dispara y espera el mensaje 'foto guardada' (o error). Devuelve la lista de archivos o None."""
        t = time.time()
        while self.cam.ocupado and time.time() - t < 10:       # esperar a que termine un enfoque/disparo previo
            time.sleep(0.05)
        n = len(self.cam.historial)
        self.cam.ocupado = False
        self.cam.disparar(carpeta)
        while time.time() - t < timeout and not self.cancelar.is_set():
            for m in self.cam.historial[n:]:
                if m.startswith("foto guardada:"):
                    return [s.strip() for s in m.split(":", 1)[1].split(",") if s.strip()]
                if m.startswith("error"):
                    return None
            time.sleep(0.05)
        return None

    def _poner_y_esperar(self, clave, valor, timeout=6):
        if (self.cam.ajustes.get(clave) or {}).get("valor") == valor:
            return True
        v0 = self.cam.ajustes_version
        self.cam.poner_ajuste(clave, valor)
        t = time.time()
        while time.time() - t < timeout:
            if self.cam.ajustes_version != v0 and (self.cam.ajustes.get(clave) or {}).get("valor") == valor:
                return True
            time.sleep(0.05)
        return False

    def _lanzar(self, objetivo, *args):
        if self.estado.get("activo"):
            return False
        self.cancelar.clear()
        self.estado = {"activo": True}
        self.hilo = threading.Thread(target=self._envolver, args=(objetivo, args), daemon=True)
        self.hilo.start()
        return True

    def _envolver(self, objetivo, args):
        try:
            objetivo(*args)
        except Exception as e:     # una secuencia nunca debe tumbar la app
            self._actualizar(mensaje=f"error: {e}")
            self.avisar(f"error: la secuencia fallo ({e})")
        finally:
            self._actualizar(activo=False, proxima=None)

    def detener(self):
        self.cancelar.set()

    def mover_foco_y_esperar(self, direccion, tamano, veces, timeout=30):
        n = len(self.cam.historial)
        self.cam.mover_foco(direccion, tamano, veces)
        t = time.time()
        while time.time() - t < timeout:
            for m in self.cam.historial[n:]:
                if m == "foco movido":
                    return True
                if m.startswith("error"):
                    return False
            time.sleep(0.05)
        return False

    def iniciar_apilado(self, fotos=10, pasos=2, tamano="1", fusionar=True):
        from apilado import apilar
        fotos, pasos = max(2, min(100, int(fotos))), max(1, min(50, int(pasos)))
        return self._lanzar(apilar, self, fotos, pasos, tamano if tamano in ("1", "2", "3") else "1", bool(fusionar))

    # ---------- intervalometro + timelapse ----------
    def iniciar_intervalo(self, intervalo, cantidad, video=True, fps=24, deflicker=True):
        intervalo, cantidad = max(0.0, float(intervalo)), max(1, int(cantidad))
        return self._lanzar(self._intervalo, intervalo, cantidad, bool(video), int(fps), bool(deflicker))

    def _intervalo(self, intervalo, cantidad, video, fps, deflicker):
        carpeta = self._nueva_carpeta("timelapse")
        self._actualizar(tipo="intervalo", paso=0, total=cantidad, carpeta=os.path.basename(carpeta),
                         mensaje="Intervalómetro en marcha")
        self.avisar(f"secuencia: intervalometro de {cantidad} fotos cada {intervalo:g} s")
        inicio = time.time()
        for i in range(cantidad):
            objetivo = inicio + i * intervalo
            while time.time() < objetivo and not self.cancelar.is_set():
                self._actualizar(proxima=round(objetivo - time.time(), 1))
                time.sleep(0.1)
            if self.cancelar.is_set():
                break
            self._actualizar(proxima=0, mensaje=f"Foto {i + 1} de {cantidad}")
            if self.disparar_y_esperar(carpeta) is None and not self.cancelar.is_set():
                self.avisar("error: una foto del intervalometro fallo; sigo con la siguiente")
            self._actualizar(paso=i + 1)
        hechas = self.estado.get("paso", 0)
        resultado = ""
        if video and hechas >= 2 and not self.cancelar.is_set():
            self._actualizar(mensaje="Creando el video timelapse…", proxima=None)
            resultado = crear_timelapse(carpeta, fps, deflicker)
        fin = "detenido" if self.cancelar.is_set() else "terminado"
        txt = f"Intervalómetro {fin}: {hechas} fotos" + (f" · video {os.path.basename(resultado)}" if resultado else "")
        self._actualizar(mensaje=txt, resultado=resultado)
        self.avisar("secuencia: " + txt)

    # ---------- bracketing HDR ----------
    def iniciar_bracketing(self, fotos=3, paso_ev=1.0, fusionar=True):
        fotos = max(3, min(9, int(fotos) | 1))       # impar: la del medio es la exposicion normal
        return self._lanzar(self._bracketing, fotos, float(paso_ev), bool(fusionar))

    def _bracketing(self, fotos, paso_ev, fusionar):
        aj = self.cam.ajustes
        modo = (self.cam.estado_camara or {}).get("modo")
        usar_vel = modo == "Manual" and len((aj.get("shutterspeed") or {}).get("opciones") or []) > 1
        clave = "shutterspeed" if usar_vel else "exposurecompensation"
        info = aj.get(clave)
        if not info or not info.get("opciones") or len(info["opciones"]) < 2:
            raise RuntimeError("la cámara no permite variar la exposición en este modo")
        original = info["valor"]
        evs = [paso_ev * (k - fotos // 2) for k in range(fotos)]
        carpeta = self._nueva_carpeta("hdr")
        self._actualizar(tipo="bracketing", paso=0, total=fotos, carpeta=os.path.basename(carpeta), mensaje="Bracketing en marcha")
        self.avisar(f"secuencia: bracketing de {fotos} fotos a ±{paso_ev:g} EV ({'velocidad' if usar_vel else 'compensacion'})")
        try:
            for i, ev in enumerate(evs):
                if self.cancelar.is_set():
                    break
                if usar_vel:
                    base = math.log2(_segundos(original) or 1 / 60)
                    valor = _mas_cercano(info["opciones"], base + ev, lambda o: math.log2(_segundos(o) or 1e-6))
                else:
                    valor = _mas_cercano(info["opciones"], float(original) + ev, float)
                self._actualizar(mensaje=f"Foto {i + 1} de {fotos} ({ev:+g} EV)")
                self._poner_y_esperar(clave, valor)
                self.disparar_y_esperar(carpeta)
                self._actualizar(paso=i + 1)
        finally:
            self._poner_y_esperar(clave, original)             # dejar la camara como estaba
        resultado = ""
        if fusionar and not self.cancelar.is_set():
            self._actualizar(mensaje="Fusionando las exposiciones…")
            resultado = fusionar_hdr(carpeta)
        txt = f"Bracketing terminado: {self.estado.get('paso', 0)} fotos" + (f" · fusión {os.path.basename(resultado)}" if resultado else "")
        self._actualizar(mensaje=txt, resultado=resultado)
        self.avisar("secuencia: " + txt)


# ---------- procesado (funciones puras, faciles de probar) ----------
def _jpgs(carpeta):
    return sorted(f for f in glob.glob(os.path.join(carpeta, "*")) if f.lower().endswith((".jpg", ".jpeg"))
                  and not os.path.basename(f).startswith(("hdr_fusion", "timelapse")))


def crear_timelapse(carpeta, fps=24, deflicker=True, ancho=1920):
    """Une los JPG de la carpeta en un MP4. Deflicker: iguala el brillo de cada cuadro a la media movil."""
    fotos = _jpgs(carpeta)
    if len(fotos) < 2:
        return ""
    prim = cv2.imread(fotos[0])
    h, w = prim.shape[:2]
    alto = int(round(h * ancho / w / 2) * 2)
    brillos = []
    for f in fotos:
        im = cv2.imread(f, cv2.IMREAD_REDUCED_GRAYSCALE_4)
        brillos.append(float(im.mean()) if im is not None else 128.0)
    salida = os.path.join(carpeta, f"timelapse_{len(fotos)}f_{fps}fps.mp4")
    vw = cv2.VideoWriter(salida, cv2.VideoWriter_fourcc(*"mp4v"), fps, (ancho, alto))
    for i, f in enumerate(fotos):
        im = cv2.imread(f)
        if im is None:
            continue
        im = cv2.resize(im, (ancho, alto), interpolation=cv2.INTER_AREA)
        if deflicker and brillos[i] > 1:
            vecinos = brillos[max(0, i - 3):i + 4]
            im = cv2.convertScaleAbs(im, alpha=(sum(vecinos) / len(vecinos)) / brillos[i])
        vw.write(im)
    vw.release()
    return salida


def fusionar_hdr(carpeta):
    """Fusion de exposiciones (Mertens): resultado natural, sin necesidad de datos de exposicion."""
    fotos = _jpgs(carpeta)
    if len(fotos) < 2:
        return ""
    imgs = [cv2.imread(f) for f in fotos]
    imgs = [i for i in imgs if i is not None]
    h, w = imgs[0].shape[:2]
    imgs = [cv2.resize(i, (w, h)) if i.shape[:2] != (h, w) else i for i in imgs]
    cv2.createAlignMTB().process(imgs, imgs)            # corrige pequenos movimientos entre fotos
    res = cv2.createMergeMertens().process(imgs)
    salida = os.path.join(carpeta, "hdr_fusion.jpg")
    cv2.imwrite(salida, np.clip(res * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    return salida
