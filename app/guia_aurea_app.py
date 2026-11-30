"""
Guia Aurea (app) - interfaz en WebView2 para la Canon M50 Mark II via gphoto2 en WSL.

- Vista en vivo (MJPEG) con guias de composicion dibujadas en la interfaz (SVG nitido a cualquier tamano)
- Autoenfoque y disparo real sin congelar la ventana
- Camara virtual (OBS Virtual Camera) para Zoom, Discord, OBS, navegador...
- Galeria de las ultimas fotos

Uso:  py guia_aurea_app.py            (ventana WebView2)
      py guia_aurea_app.py --navegador (abrir en el navegador en vez de WebView2)
"""
import argparse
import json
import mimetypes
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import cv2

AQUI = os.path.dirname(os.path.abspath(__file__))          # app/
RAIZ = os.path.dirname(AQUI)                                # raiz del proyecto (web/, camera/, vendor/)
sys.path.insert(0, AQUI)
import camara  # noqa: E402
import rutas_extra  # noqa: E402
import secuencias  # noqa: E402
import guias_cv  # noqa: E402

CARPETA_FOTOS = os.path.join(os.path.expanduser("~"), "Pictures", "GuiaAurea")
INDEX = os.path.join(RAIZ, "web", "index.html")
USBIPD = r"C:\Program Files\usbipd-win\usbipd.exe"
ID_CAMARA = "04a9:32f9"   # Canon EOS M50 Mark II
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# Actualizacion en caliente: archivos cuyo cambio reinicia el servidor de camara / recarga la interfaz
ARCHIVOS_SERVIDOR = [os.path.join(RAIZ, "camera", n) for n in ("gphoto_server.py", "ajustes_camara.py", "camara_simulada.py", "eventos_camara.py",
                                                    "tarjeta_sd.py", "tarjeta_simulada.py")]


def archivos_web():
    web = os.path.dirname(INDEX)
    return [INDEX] + [os.path.join(web, d, f) for d in ("css", "js") if os.path.isdir(os.path.join(web, d))
                      for f in os.listdir(os.path.join(web, d))]


def firma_archivos(rutas):
    """Numero que cambia cuando cambia cualquiera de los archivos (fecha de modificacion + tamano)."""
    total = 0
    for r in rutas:
        try:
            st = os.stat(r)
            total += int(st.st_mtime * 1000) + st.st_size
        except OSError:
            pass
    return total


NOMBRE_WEBCAM = "Open Liveview"


def abrir_camara_virtual(w, h):
    """Webcam virtual. En Windows prefiere Unity Capture registrado como "Open Liveview" (ese es el nombre que ven
    Zoom, Meet, Discord...); si no esta instalado, usa OBS Virtual Camera. macOS: OBS. Linux: v4l2loopback."""
    import pyvirtualcam
    if camara.ES_WINDOWS:
        intentos = [("unitycapture", NOMBRE_WEBCAM), ("obs", None)]
    elif sys.platform == "darwin":
        intentos = [("obs", None)]
    else:
        intentos = [("v4l2loopback", None)]
    error = None
    for backend, dispositivo in intentos:
        try:
            return pyvirtualcam.Camera(width=w, height=h, fps=30, backend=backend, device=dispositivo)
        except Exception as e:      # ese controlador no esta instalado: probar el siguiente
            error = e
    raise RuntimeError(f"instala Unity Capture u OBS ({error})")


def abrir_carpeta(ruta):
    if camara.ES_WINDOWS:
        os.startfile(ruta)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ruta])


def ejecutar(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=SIN_VENTANA)
        return r.returncode, (r.stdout + r.stderr)
    except Exception as e:
        return -1, str(e)


def camara_en_linux():
    _, salida = ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "lsusb"], 30)
    return ID_CAMARA in salida.lower()


def camara_en_windows():
    _, salida = ejecutar([USBIPD, "list"], 30)
    return ID_CAMARA in salida.lower()


def conectar_camara(avisar):
    """Pasa la camara de Windows a Linux (WSL) con usbipd y verifica que Linux la vea.
    En Mac/Linux no hace falta: solo se libera la camara si el sistema la tiene tomada."""
    if not camara.ES_WINDOWS:
        if sys.platform == "darwin":
            ejecutar(["killall", "PTPCamera"], 10)          # macOS abre la camara solo (Fotos / Captura de Imagen)
        else:
            ejecutar(["pkill", "-f", "gvfs-gphoto2-volume-monitor"], 10)   # GNOME la monta como disco
        return True
    ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "pkill", "-f", "gphoto"], 30)  # sesiones viejas
    if camara_en_linux():
        return True
    if not camara_en_windows():
        avisar("error: no veo la camara por USB. Enciendela y revisa el cable.")
        return False
    avisar("conectando la camara a Linux...")
    for _intento in range(4):
        ejecutar(["wsl", "-d", camara.WSL_DISTRO, "-u", "root", "--", "true"], 60)   # asegurar que WSL este arriba
        ejecutar([USBIPD, "detach", "--hardware-id", ID_CAMARA], 30)
        time.sleep(1)
        codigo, salida = ejecutar([USBIPD, "attach", "--wsl", "--hardware-id", ID_CAMARA], 60)
        for _ in range(10):
            if camara_en_linux():
                return True
            time.sleep(0.5)
        time.sleep(2)
    avisar("error: no pude pasar la camara a Linux. " + salida.strip().splitlines()[-1][:120] if salida.strip()
           else "error: no pude pasar la camara a Linux.")
    return False


class App:
    def __init__(self):
        self.cam = camara.LectorGphoto(decodificar=False)
        self.estado_guias = guias_cv.estado_inicial()      # para dibujar guias en la camara virtual
        self.modo_virtual = 0                        # 0 apagada, 1 limpia, 2 con guias
        self.vcam = None
        self.error_virtual = ""
        self.fps = 0.0
        self.cerrando = False

    def avisar(self, texto):
        with self.cam.lock:
            self.cam.historial.append(texto)
        camara.registrar(texto)

    # ---------- conexion con la camara (con reintentos) ----------
    def vigilante(self):
        """Conecta la camara y arranca el servidor; si se cae o no llega imagen, lo vuelve a intentar."""
        firma_servidor = firma_archivos(ARCHIVOS_SERVIDOR)
        while not self.cerrando:
            # si cambio el codigo del servidor de camara, reiniciarlo (sin cerrar la app ni tocar la camara)
            nueva = firma_archivos(ARCHIVOS_SERVIDOR)
            if nueva != firma_servidor:
                firma_servidor = nueva
                if self.cam.proc is not None:
                    self.avisar("actualizando el servidor de la camara...")
                    self.cam.detener()
                    self.cam.jpeg = None
            vivo = self.cam.proc is not None and self.cam.proc.poll() is None
            if vivo and self.cam.jpeg is not None:
                n = self.cam.n_cuadros
                time.sleep(5)
                if self.cam.n_cuadros == n and not self.cam.ocupado and not self.cerrando:
                    self.avisar("error: la camara dejo de enviar imagen, reconectando...")
                    self.cam.detener()
                    self.cam.jpeg = None
                continue
            if vivo:            # arrancando: esperar la primera imagen
                t = time.time()
                while time.time() - t < 20 and self.cam.jpeg is None and self.cam.proc and self.cam.proc.poll() is None:
                    time.sleep(0.3)
                if self.cam.jpeg is None and not self.cerrando:
                    self.avisar("error: la camara no envia imagen. Revisa que este encendida y en modo P.")
                    self.cam.detener()
                    time.sleep(3)
                continue
            # no hay servidor: conectar y arrancar (la camara simulada no necesita USB ni WSL)
            if self.cam.simulada or conectar_camara(self.avisar):
                self.cam.iniciar()
            else:
                time.sleep(5)

    # ---------- camara virtual ----------
    def bucle_virtual(self):
        ultimo = -1
        while not self.cerrando:
            if self.modo_virtual == 0:
                if self.vcam is not None:
                    self.vcam.close()
                    self.vcam = None
                time.sleep(0.1)
                continue
            n = self.cam.n_cuadros
            if n == ultimo:
                time.sleep(0.005)
                continue
            ultimo = n
            img = self.cam.leer_decodificado()
            if img is None:
                continue
            h, w = img.shape[:2]
            if self.vcam is None or (self.vcam.width, self.vcam.height) != (w, h):
                if self.vcam is not None:
                    self.vcam.close()
                try:
                    self.vcam = abrir_camara_virtual(w, h)
                    self.error_virtual = ""
                except Exception as e:
                    self.vcam = None
                    self.modo_virtual = 0
                    self.error_virtual = f"No pude abrir la camara virtual: {e}"
                    continue
            if self.modo_virtual == 2:
                e = dict(self.estado_guias)
                e["sin_barra"] = True
                img = guias_cv.dibujar_guias(img, e)
            self.vcam.send(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

    def bucle_fps(self):
        previo, t = self.cam.n_cuadros, time.time()
        while not self.cerrando:
            time.sleep(1)
            n, ahora = self.cam.n_cuadros, time.time()
            self.fps = (n - previo) / (ahora - t)
            previo, t = n, ahora

    def fotos(self, cuantas=12):
        c = rutas_extra.carpeta_fotos()
        if not os.path.isdir(c):
            return []
        archivos = [f for f in os.listdir(c) if os.path.isfile(os.path.join(c, f))
                    and not f.endswith((".json", ".xmp"))]
        archivos.sort(key=lambda f: os.path.getmtime(os.path.join(c, f)), reverse=True)
        return archivos[:cuantas]


APP = App()
APP.sec = secuencias.Secuenciador(APP.cam, lambda: CARPETA_FOTOS, APP.avisar)
APP.cam.carpeta_importar = rutas_extra.carpeta_fotos     # fotos tomadas con el boton de la camara


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        url = urlparse(self.path)
        if rutas_extra.get(self, url):
            return
        if url.path in ("/", "/index.html"):
            with open(INDEX, "rb") as f:
                cuerpo = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)
        elif url.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=cuadro")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            ultimo = -1
            try:
                while not APP.cerrando:
                    n = APP.cam.n_cuadros
                    if n == ultimo or APP.cam.jpeg is None:
                        time.sleep(0.005)
                        continue
                    ultimo, datos = n, APP.cam.jpeg
                    self.wfile.write(b"--cuadro\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(datos)).encode() + b"\r\n\r\n" + datos + b"\r\n")
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        elif url.path == "/api/estado":
            desde = int(parse_qs(url.query).get("desde", ["0"])[0])
            hist = APP.cam.historial
            img = APP.cam.jpeg is not None
            self._json({
                "conectada": img,
                "fps": round(APP.fps, 1),
                "ocupado": APP.cam.ocupado,
                "mensajes": hist[desde:],
                "total": len(hist),
                "virtual": APP.modo_virtual,
                "camara": APP.cam.estado_camara,          # bateria, disparos, modo del dial, lente
                "ajustes_version": APP.cam.ajustes_version,
                "version_web": firma_archivos(archivos_web()),   # si cambia, la pagina se recarga sola
                "secuencia": APP.sec.estado,
                "error_virtual": APP.error_virtual,
                "fotos": APP.fotos(),
            })
        elif url.path == "/api/ajustes":
            self._json({"version": APP.cam.ajustes_version, "ajustes": APP.cam.ajustes})
        elif url.path.startswith(("/css/", "/js/")):
            # archivos de la interfaz (solo dentro de web/, sin salir de la carpeta)
            ruta = os.path.normpath(os.path.join(os.path.dirname(INDEX), url.path.lstrip("/")))
            if not ruta.startswith(os.path.dirname(INDEX) + os.sep) or not os.path.isfile(ruta):
                self._json({"error": "no encontrado"}, 404)
                return
            with open(ruta, "rb") as f:
                cuerpo = f.read()
            tipo = "text/css" if ruta.endswith(".css") else "text/javascript"
            self.send_response(200)
            self.send_header("Content-Type", tipo + "; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)
        elif url.path.startswith("/fotos/"):
            nombre = os.path.basename(unquote(url.path[len("/fotos/"):]))
            ruta = os.path.join(rutas_extra.carpeta_fotos(), nombre)
            if not os.path.isfile(ruta):
                self._json({"error": "no existe"}, 404)
                return
            with open(ruta, "rb") as f:
                cuerpo = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(ruta)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
        else:
            self._json({"error": "no encontrado"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        largo = int(self.headers.get("Content-Length") or 0)
        datos = json.loads(self.rfile.read(largo) or b"{}") if largo else {}
        if rutas_extra.post(self, url, datos):
            return
        if url.path == "/api/enfocar":
            if "x" in datos and "y" in datos:
                APP.cam.enfocar_en(float(datos["x"]), float(datos["y"]))
            else:
                APP.cam.enfocar()
            self._json({"ok": True})
        elif url.path == "/api/disparar":
            APP.cam.disparar(rutas_extra.carpeta_fotos())
            self._json({"ok": True})
        elif url.path == "/api/ajuste":
            # {"clave": "iso", "valor": "800"} -> el servidor valida contra las opciones de la camara
            APP.cam.poner_ajuste(str(datos.get("clave", "")), str(datos.get("valor", "")))
            self._json({"ok": True})
        elif url.path == "/api/borrar_fotos":
            # solo nombres de archivo dentro de la carpeta de fotos (nada de rutas)
            borrados = []
            for nombre in datos.get("nombres", []):
                limpio = os.path.basename(str(nombre))
                ruta = os.path.join(rutas_extra.carpeta_fotos(), limpio)
                if limpio and os.path.isfile(ruta):
                    os.remove(ruta)
                    borrados.append(limpio)
            camara.registrar("fotos borradas: " + ", ".join(borrados))
            self._json({"ok": True, "borrados": borrados})
        elif url.path == "/api/secuencia":
            tipo = datos.get("tipo")
            if tipo == "intervalo":
                ok = APP.sec.iniciar_intervalo(datos.get("intervalo", 5), datos.get("cantidad", 10),
                                               datos.get("video", True), datos.get("fps", 24), datos.get("deflicker", True))
            elif tipo == "bracketing":
                ok = APP.sec.iniciar_bracketing(datos.get("fotos", 3), datos.get("paso", 1), datos.get("fusionar", True))
            elif tipo == "apilado":
                ok = APP.sec.iniciar_apilado(datos.get("fotos", 10), datos.get("pasos", 2), str(datos.get("tamano", "1")),
                                             datos.get("fusionar", True))
            else:
                ok = False
            self._json({"ok": ok, "error": None if ok else "ya hay una secuencia en marcha o el tipo no existe"})
        elif url.path == "/api/foco":
            d, t = datos.get("dir"), str(datos.get("tamano", "1"))
            ok = d in ("Near", "Far") and t in ("1", "2", "3")
            if ok:
                APP.cam.mover_foco(d, t, max(1, min(50, int(datos.get("veces", 1)))))
            self._json({"ok": ok})
        elif url.path == "/api/secuencia/detener":
            APP.sec.detener()
            self._json({"ok": True})
        elif url.path == "/api/sincronizar_hora":
            APP.cam.sincronizar_hora()
            self._json({"ok": True})
        elif url.path == "/api/zoom":
            nivel = int(datos.get("nivel", 1))
            x, y = float(datos.get("x", 0.5)), float(datos.get("y", 0.5))
            APP.cam._orden(f"zoom {nivel} {x:.4f} {y:.4f}")
            self._json({"ok": True})
        elif url.path == "/api/virtual":
            APP.modo_virtual = int(datos.get("modo", 0)) % 3
            self._json({"ok": True, "virtual": APP.modo_virtual})
        elif url.path == "/api/guias":
            # la interfaz informa la plantilla elegida para dibujarla tambien en la camara virtual
            e = APP.estado_guias
            if datos.get("plantilla") is not None:
                guias_cv.aplicar_plantilla(e, int(datos["plantilla"]))
            for k in ("orient", "prop", "grosor"):
                if k in datos:
                    e[k] = int(datos[k])
            self._json({"ok": True})
        elif url.path == "/api/abrir_carpeta":
            os.makedirs(rutas_extra.carpeta_fotos(), exist_ok=True)
            abrir_carpeta(rutas_extra.carpeta_fotos())
            self._json({"ok": True})
        else:
            self._json({"error": "no encontrado"}, 404)


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--navegador", action="store_true", help="abrir en el navegador en vez de WebView2")
    ap.add_argument("--virtual", action="store_true", help="arrancar con la camara virtual encendida (imagen limpia)")
    ap.add_argument("--simulada", action="store_true", help="usar la camara simulada (sin camara, sin WSL) para pruebas")
    ap.add_argument("--modo-simulado", default="P", choices=["P", "AV", "TV", "Manual"], help="modo del dial simulado")
    ap.add_argument("--sin-ventana", action="store_true", help="solo el servidor (para pruebas automaticas); imprime la URL")
    ap.add_argument("--puerto", type=int, default=0, help="puerto fijo (por defecto uno libre)")
    ap.add_argument("--fotos", help="carpeta donde guardar las fotos (por defecto Imagenes\\GuiaAurea)")
    args = ap.parse_args()

    global CARPETA_FOTOS
    if args.fotos:
        CARPETA_FOTOS = os.path.abspath(args.fotos)
    rutas_extra.configurar(APP, lambda: CARPETA_FOTOS)
    APP.cam.simulada = args.simulada
    APP.cam.modo_simulado = args.modo_simulado
    APP.modo_virtual = 1 if args.virtual else 0
    camara.registrar("---- app iniciada ----")
    threading.Thread(target=APP.vigilante, daemon=True).start()
    threading.Thread(target=APP.bucle_virtual, daemon=True).start()
    threading.Thread(target=APP.bucle_fps, daemon=True).start()

    puerto = args.puerto or puerto_libre()
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{puerto}/"

    try:
        if args.sin_ventana:
            print("URL", url, flush=True)
            while True:
                time.sleep(1)
        elif args.navegador:
            import webbrowser
            webbrowser.open(url)
            print("Abierto en el navegador:", url, "- Ctrl+C para salir")
            while True:
                time.sleep(1)
        else:
            import webview
            webview.create_window("Open Liveview", url, width=1400, height=880,
                                  min_size=(900, 600), background_color="#111214")
            webview.start(gui="edgechromium" if camara.ES_WINDOWS else None)
    except KeyboardInterrupt:
        pass
    finally:
        camara.registrar("cerrando la app")
        APP.cerrando = True
        if APP.vcam is not None:
            APP.vcam.close()
        APP.cam.detener()
        camara.registrar("app cerrada")
        servidor.shutdown()


if __name__ == "__main__":
    main()
