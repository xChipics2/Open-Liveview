"""
Conexion con la camara: LectorGphoto habla con el servidor de camara (gphoto_server.py dentro de WSL,
o camara_simulada.py en Windows) por stdin/stdout. Tambien: registro de eventos y rutas de WSL.
Protocolo y datos de la camara: ver CLAUDE.md.
"""
import base64
import datetime
import json
import os
import struct
import subprocess
import sys
import threading

import cv2
import numpy as np

WSL_DISTRO = "Ubuntu"


class LectorGphoto:
    """Camara por gphoto2 en WSL usando gphoto_server.py: una sola conexion abierta,
    vista en vivo continua y ordenes (enfocar / disparar) que NO congelan la ventana."""

    def __init__(self, decodificar=True, simulada=False):
        self.simulada = simulada    # True = usar camara_simulada.py (sin camara, sin WSL)
        self.frame = None
        self.jpeg = None            # ultimo cuadro tal como llega de la camara (JPEG)
        self.n_cuadros = 0
        self._decodificado = False
        self.decodificar = decodificar   # False = no gastar CPU decodificando (la app web usa el JPEG)
        self.proc = None
        self.lock = threading.Lock()
        self.mensajes = []          # mensajes de estado que llegan del servidor
        self.historial = []         # todos los mensajes (la app web los lee por posicion)
        self.ocupado = False        # True mientras enfoca o dispara
        self.ajustes = {}           # ultimo "ajustes:" del servidor {clave: {valor, opciones, solo_lectura}}
        self.ajustes_version = 0    # sube cada vez que llegan ajustes nuevos (la UI solo los pide si cambio)
        self.estado_camara = {}     # ultimo "estado:" {bateria, disparos, modo, lente}
        self.modo_simulado = "P"    # modo del dial de la camara simulada
        self.marca_simulada = "canon"
        self.capacidades = {}       # ultimo "capacidades:" {modelo, af, zoom_sensor, tocar_af, foco_manual}
        self.sd_lista, self.sd_version = [], 0   # archivos de la tarjeta SD (ultimo "sd:")
        self.sd_minis = {}          # ruta -> JPEG de la miniatura (como mucho 400)
        self.carpeta_importar = None   # funcion -> carpeta de Windows para las fotos del boton fisico

    def iniciar(self):
        aqui = CARPETA_CAMARA
        if self.simulada:
            cmd = [sys.executable, os.path.join(aqui, "camara_simulada.py"), "--modo", self.modo_simulado, "--marca", self.marca_simulada]
        elif ES_WINDOWS:
            cmd = ["wsl", "-d", WSL_DISTRO, "-u", "root", "--", "python3", a_ruta_wsl(os.path.join(aqui, "gphoto_server.py"))]
        else:
            cmd = [sys.executable, "-u", os.path.join(aqui, "gphoto_server.py")]
        self.proc = subprocess.Popen(cmd,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     bufsize=0, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._leer, daemon=True).start()

    def _exacto(self, n):
        datos = b""
        while len(datos) < n:
            parte = self.proc.stdout.read(n - len(datos))
            if not parte:
                return None
            datos += parte
        return datos

    def _leer(self):
        while self.proc and self.proc.poll() is None:
            cab = self._exacto(5)
            if cab is None:
                break
            tipo, largo = cab[:1], struct.unpack("<I", cab[1:])[0]
            datos = self._exacto(largo)
            if datos is None:
                break
            if tipo == b"F":
                with self.lock:
                    self.jpeg = datos          # cuadro original (para la app web, sin recomprimir)
                    self.n_cuadros += 1
                    self._decodificado = False
                if self.decodificar:
                    img = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
                    if img is not None:
                        with self.lock:
                            self.frame = img
                            self._decodificado = True
            elif tipo == b"M":
                texto = datos.decode("utf-8", "replace")
                # ajustes y estado se guardan aparte (llegan seguido; no deben llenar el historial)
                if texto.startswith("ajustes: "):
                    try:
                        self.ajustes = json.loads(texto[9:])
                        self.ajustes_version += 1
                    except ValueError:
                        pass
                    continue
                if texto.startswith("capacidades: "):
                    try:
                        self.capacidades = json.loads(texto[13:])
                    except ValueError:
                        pass
                    continue
                if texto.startswith("sd: "):
                    try:
                        self.sd_lista = json.loads(texto[4:])
                        self.sd_version += 1
                    except ValueError:
                        pass
                    continue
                if texto.startswith("sd_mini: "):
                    try:
                        ruta, b64 = texto[9:].split(" ", 1)
                        if len(self.sd_minis) >= 400:
                            self.sd_minis.pop(next(iter(self.sd_minis)))
                        self.sd_minis[ruta] = base64.b64decode(b64)
                    except ValueError:
                        pass
                    continue
                if texto.startswith("estado: "):
                    try:
                        self.estado_camara = json.loads(texto[8:])
                    except ValueError:
                        pass
                    continue
                if texto == "camara conectada" and self.carpeta_importar:
                    carpeta = self.carpeta_importar()
                    os.makedirs(carpeta, exist_ok=True)
                    self._orden("importar " + a_ruta_wsl(carpeta))
                if texto.startswith(("enfoque listo", "foto guardada", "error")):
                    self.ocupado = False
                with self.lock:
                    self.mensajes.append(texto)
                    self.historial.append(texto)
                registrar(texto)

    def leer(self):
        with self.lock:
            return (self.frame is not None), (None if self.frame is None else self.frame.copy())

    read = leer   # misma interfaz que cv2.VideoCapture

    def leer_decodificado(self):
        """Decodifica bajo pedido el ultimo JPEG (para la camara virtual cuando decodificar=False)."""
        with self.lock:
            datos, listo, img = self.jpeg, self._decodificado, self.frame
        if datos is None:
            return None
        if listo and img is not None:
            return img
        img = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
        with self.lock:
            self.frame, self._decodificado = img, True
        return img

    def mensaje(self):
        """Devuelve el mensaje de estado mas reciente (o None)."""
        with self.lock:
            if not self.mensajes:
                return None
            m = self.mensajes[-1]
            self.mensajes.clear()
            return m

    def _orden(self, texto):
        if self.proc and self.proc.poll() is None:
            self.proc.stdin.write((texto + chr(10)).encode("utf-8"))
            self.proc.stdin.flush()

    def enfocar(self):
        """Autoenfoque sin cortar la vista en vivo (no bloquea)."""
        if not self.ocupado:
            self.ocupado = True
            self._orden("af")

    def enfocar_en(self, x, y):
        """Tocar para enfocar: mueve el punto de AF a (x, y) (0-1) y enfoca ahi (no bloquea)."""
        self.ocupado = True
        self._orden(f"af_punto {x:.4f} {y:.4f}")

    def poner_ajuste(self, clave, valor):
        """Cambia un ajuste de la camara (iso, aperture...). El resultado llega como mensaje y como ajustes nuevos."""
        valor = str(valor).replace("\n", " ").strip()
        self._orden(f"poner {clave} {valor}")

    def mover_foco(self, direccion, tamano, veces=1):
        """Enfoque manual motorizado: direccion Near|Far, tamano 1-3 (fino a grueso)."""
        self._orden(f"foco {direccion} {tamano} {int(veces)}")

    def sd(self, orden, *args):
        """Ordenes de la tarjeta SD: listar | mini <ruta> | descargar <ruta> <carpeta Windows> | borrar <ruta>."""
        if orden == "descargar":
            os.makedirs(args[1], exist_ok=True)
            args = (args[0], a_ruta_wsl(args[1]))
        self._orden(" ".join(("sd_" + orden,) + tuple(args)))

    def sincronizar_hora(self):
        self._orden("sincronizar_hora")

    def disparar(self, carpeta_windows):
        """Foto real guardada en la carpeta de Windows (no bloquea)."""
        if not self.ocupado:
            self.ocupado = True
            os.makedirs(carpeta_windows, exist_ok=True)
            self._orden("shoot " + a_ruta_wsl(carpeta_windows))

    def detener(self):
        if self.proc and self.proc.poll() is None:
            self._orden("quit")
            try:
                self.proc.wait(timeout=10)   # dar tiempo a la camara para cerrar su sesion PTP
            except subprocess.TimeoutExpired:
                if self.simulada or not ES_WINDOWS:
                    self.proc.kill()
                    self.proc = None
                    return
                subprocess.run(["wsl", "-d", WSL_DISTRO, "-u", "root", "--", "pkill", "-f", "gphoto_server.py"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                self.proc.kill()
        self.proc = None

    def release(self):
        self.detener()


RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_CAMARA = os.path.join(RAIZ, "camera")     # lo que habla con la camara (gphoto_server.py, simulada)
ES_WINDOWS = sys.platform == "win32"   # en Windows la camara se usa desde WSL; en Mac/Linux, directo


REGISTRO = os.path.join(RAIZ, "guia_aurea.log")


def registrar(texto):
    """Anota eventos en guia_aurea.log (se recorta solo para no crecer sin limite)."""
    try:
        if os.path.exists(REGISTRO) and os.path.getsize(REGISTRO) > 512 * 1024:
            with open(REGISTRO, "r", encoding="utf-8", errors="replace") as f:
                resto = f.readlines()[-2000:]
            with open(REGISTRO, "w", encoding="utf-8") as f:
                f.writelines(resto)
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + texto + "\n")
    except OSError:
        pass


def a_ruta_wsl(ruta_windows):
    """Convierte una ruta de Windows (C:/Users/x/Pictures) a ruta de WSL (/mnt/c/Users/x/Pictures).
    En Mac/Linux el servidor corre en el mismo sistema: la ruta no cambia."""
    if not ES_WINDOWS:
        return os.path.abspath(ruta_windows)
    unidad, resto = os.path.splitdrive(os.path.abspath(ruta_windows))
    return "/mnt/" + unidad[0].lower() + resto.replace("\\", "/")
