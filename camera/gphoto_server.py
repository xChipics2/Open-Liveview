#!/usr/bin/env python3
"""
Servidor de camara de Open Liveview (python-gphoto2; en Windows corre DENTRO de WSL/Ubuntu).
Funciona con cualquier camara compatible con gphoto2; compat.py detecta que puede hacer cada una.

Mantiene una sola conexion abierta con la camara y:
  - envia la vista en vivo continuamente por stdout
  - recibe ordenes por stdin, sin cortar la vista en vivo:
        af                 -> autoenfoque (medio disparo)
        shoot <carpeta>    -> toma una foto real y la guarda en <carpeta> (ruta de Linux, ej. /mnt/c/...)
        quit               -> termina

Protocolo de salida (binario): 1 byte de tipo + 4 bytes de largo (little endian) + datos
    b"F" = cuadro JPEG de la vista en vivo
    b"M" = mensaje de texto UTF-8 (estado, errores, foto guardada)
"""
import datetime
import os
import queue
import struct
import sys
import threading
import time

import gphoto2 as gp

import compat
import eventos_camara as ev
import tarjeta_sd as ts
import ajustes_camara as aj   # mismo directorio (lo encuentra porque Python agrega la carpeta del script)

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
        pass   # la app ya se cerro; el cierre ordenado de la camara sigue su curso


def leer_ordenes():
    for linea in sys.stdin:
        ordenes.put(linea.strip())
    ordenes.put("quit")


def poner(cam, nombre, valor):
    """Cambia un solo ajuste (mas rapido y fiable en vista en vivo que reescribir toda la configuracion)."""
    try:
        w = cam.get_single_config(nombre)
        w.set_value(valor)
        cam.set_single_config(nombre, w)
    except gp.GPhoto2Error as e:
        if e.code != gp.GP_ERROR_NOT_SUPPORTED:
            raise
        cfg = cam.get_config()
        cfg.get_child_by_name(nombre).set_value(valor)
        cam.set_config(cfg)


def descargar(cam, ruta, carpeta, base):
    ext = os.path.splitext(ruta.name)[1].lower()
    destino = os.path.join(carpeta, base + ext)
    cam.file_get(ruta.folder, ruta.name, gp.GP_FILE_TYPE_NORMAL).save(destino)
    return os.path.basename(destino)


def disparar(cam, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    base = datetime.datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f")[:-3]   # milisegundos: sin choques en rafagas
    guardados = [descargar(cam, cam.capture(gp.GP_CAPTURE_IMAGE), carpeta, base)]
    # si la camara guarda RAW + JPEG, el segundo archivo llega como evento
    fin = time.time() + 2.0
    while time.time() < fin:
        tipo, dato = cam.wait_for_event(200)
        if tipo == gp.GP_EVENT_FILE_ADDED:
            guardados.append(descargar(cam, dato, carpeta, base))
        elif tipo == gp.GP_EVENT_TIMEOUT and len(guardados) > 0:
            break
    return guardados


# Coordenadas del zoom nativo (calibrado en la M50 Mark II): eoszoomposition es la esquina superior
# izquierda de la ventana ampliada, en pixeles del sensor (6000 x 4000). La camara la limita a [0, 1 - 1/zoom].
ZOOM_AREA = (6000, 4000)
ESTADO_ZOOM = {"nivel": "1", "af_original": None}


def leer(cam, nombre):
    return cam.get_single_config(nombre).get_value()


def aplicar_zoom(cam, orden):
    """orden: 'zoom <nivel> <x 0-1> <y 0-1>' -> zoom real del sensor (1, 5 o 10) centrado en ese punto."""
    try:
        _, nivel, fx, fy = orden.split()
        nivel = nivel if nivel in ("1", "5", "10") else "1"
        if nivel == "1":
            if ESTADO_ZOOM["nivel"] != "1":
                poner(cam, "eoszoom", "1")
                restaurar_af(cam)
            ESTADO_ZOOM["nivel"] = "1"
            mensaje("zoom nativo: 1x")
            return
        # En AF Cara+Seguimiento Canon bloquea la ampliacion: pasar a AF de 1 punto mientras dure el zoom
        if ESTADO_ZOOM["af_original"] is None:
            try:
                af = leer(cam, "afmethod")
                if af == "LiveFace":
                    poner(cam, "afmethod", "Live")
                    ESTADO_ZOOM["af_original"] = af
                    time.sleep(0.3)
            except gp.GPhoto2Error:
                pass
        z = float(nivel)
        aw, ah = ZOOM_AREA
        x0 = min(max(float(fx) - 0.5 / z, 0.0), 1.0 - 1.0 / z)
        y0 = min(max(float(fy) - 0.5 / z, 0.0), 1.0 - 1.0 / z)
        if ESTADO_ZOOM["nivel"] != nivel:
            poner(cam, "eoszoom", nivel)
            ESTADO_ZOOM["nivel"] = nivel
            time.sleep(0.2)
        poner(cam, "eoszoomposition", f"{int(x0 * aw)},{int(y0 * ah)}")
        mensaje(f"zoom nativo: {nivel}x")
    except gp.GPhoto2Error as e:
        mensaje(f"error: la camara no permitio el zoom nativo ({e})")
    except Exception as e:
        mensaje(f"error: zoom nativo ({e})")


def poner_punto_af(cam, fx, fy):
    """Mueve el punto de AF (el mismo recuadro que usa la lupa) para que quede centrado en (fx, fy).
    Requiere AF de 1 punto: si la camara esta en Cara+Seguimiento se cambia (y se restaura al cerrar)."""
    if ESTADO_ZOOM["af_original"] is None:
        try:
            af = leer(cam, "afmethod")
            if af == "LiveFace":
                poner(cam, "afmethod", "Live")
                ESTADO_ZOOM["af_original"] = af
                time.sleep(0.3)
        except gp.GPhoto2Error:
            pass
    z = 5.0   # el recuadro de AF/lupa cubre ~1/5 del cuadro
    aw, ah = ZOOM_AREA
    x0 = min(max(fx - 0.5 / z, 0.0), 1.0 - 1.0 / z)
    y0 = min(max(fy - 0.5 / z, 0.0), 1.0 - 1.0 / z)
    poner(cam, "eoszoomposition", f"{int(x0 * aw)},{int(y0 * ah)}")


def restaurar_af(cam):
    if ESTADO_ZOOM["af_original"]:
        try:
            poner(cam, "afmethod", ESTADO_ZOOM["af_original"])
        except gp.GPhoto2Error:
            pass
        ESTADO_ZOOM["af_original"] = None


def probar_zoom(cam):
    """Diagnostico: reporta los valores que acepta la camara para el zoom nativo."""
    for n in ("eoszoom", "eoszoomposition"):
        try:
            w = cam.get_config().get_child_by_name(n)
            opciones = [w.get_choice(i) for i in range(w.count_choices())] if w.get_type() in (gp.GP_WIDGET_RADIO, gp.GP_WIDGET_MENU) else []
            mensaje(f"diag {n}: tipo={w.get_type()} valor={w.get_value()} opciones={opciones}")
        except Exception as e:
            mensaje(f"diag {n}: {e}")


def informar_energia(cam):
    """Informa (sin cambiar nada) las opciones de energia que expone la camara y el nivel de bateria."""
    try:
        cfg = cam.get_config()
    except gp.GPhoto2Error:
        return
    hallados = []

    def recorrer(w):
        for i in range(w.count_children()):
            c = w.get_child(i)
            n = c.get_name()
            if any(k in n.lower() for k in ("power", "battery", "sleep")):
                try:
                    hallados.append(f"{n}={c.get_value()}")
                except gp.GPhoto2Error:
                    hallados.append(n)
            recorrer(c)
    recorrer(cfg)
    mensaje("energia: " + (", ".join(hallados) if hallados else "sin opciones"))


def reiniciar_usb():
    """Reinicia el puerto USB de la camara (como desconectar y conectar el cable), sin tocar la camara.
    Saca a la camara de una sesion PTP colgada que dejo un cierre brusco anterior."""
    USBDEVFS_RESET = 0x5514
    for d in os.listdir("/sys/bus/usb/devices"):
        base = os.path.join("/sys/bus/usb/devices", d)
        try:
            if open(os.path.join(base, "idVendor")).read().strip() not in aj.MARCAS:
                continue
            bus = int(open(os.path.join(base, "busnum")).read())
            dev = int(open(os.path.join(base, "devnum")).read())
        except OSError:
            continue
        try:
            import fcntl
            with open(f"/dev/bus/usb/{bus:03d}/{dev:03d}", "wb") as f:
                fcntl.ioctl(f, USBDEVFS_RESET, 0)
            return True
        except OSError:
            return False
    return False


class Cerrar(Exception):
    pass


def al_senal(*_):
    raise Cerrar()


def main():
    import signal
    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, al_senal)
    threading.Thread(target=leer_ordenes, daemon=True).start()
    cam = gp.Camera()
    for intento in range(6):
        try:
            cam.init()
            break
        except gp.GPhoto2Error as e:
            mensaje(f"esperando camara ({e})")
            if intento in (1, 3):            # la camara no responde: reiniciar su puerto USB
                if reiniciar_usb():
                    mensaje("reiniciando la conexion USB de la camara")
                time.sleep(3)
                cam = gp.Camera()
            else:
                time.sleep(1.5)
    else:
        mensaje("error: la camara no responde. Apagala y enciendela.")
        return
    try:
        poner(cam, "viewfinder", 1)
    except gp.GPhoto2Error:
        pass
    caps = compat.detectar(cam, gp)
    mensaje("camara conectada")
    mensaje(compat.mensaje_capacidades(caps))
    informar_energia(cam)
    # Mientras la app esta abierta, la camara no debe apagarse sola. Se guarda el valor original
    # y se restaura al cerrar (si el programa se cierra a la fuerza, se queda desactivado).
    autoapagado_original = None
    try:
        autoapagado_original = leer(cam, "autopoweroff")
        if autoapagado_original != "0":
            poner(cam, "autopoweroff", "0")
            mensaje(f"autoapagado desactivado mientras la app esta abierta (estaba en {autoapagado_original} s)")
    except gp.GPhoto2Error:
        autoapagado_original = None

    importador = ev.Importador()
    soltar_af = 0.0     # momento en que hay que soltar el medio disparo
    errores = 0
    ajustes = {}
    proximo_estado, modo_previo = 0.0, None   # el primer estado (y sus ajustes) se envia enseguida
    while True:
        try:
            # 1) atender ordenes pendientes
            while not ordenes.empty():
                orden = ordenes.get_nowait()
                if orden == "quit":
                    raise SystemExit
                if orden == "af" or (orden.startswith("af_punto ") and not caps["tocar_af"]):
                    espera = compat.af_presionar(cam, caps, poner)
                    if espera is None:
                        mensaje("error: esta camara no permite enfocar a distancia")
                    else:
                        soltar_af = time.time() + espera
                        mensaje("enfocando")
                elif orden.startswith("af_punto "):
                    # tocar para enfocar: mover el punto de AF y enfocar ahi
                    _, fx, fy = orden.split()
                    if soltar_af:
                        compat.af_soltar(cam, caps, poner)
                        soltar_af = 0.0
                    if ESTADO_ZOOM["nivel"] == "1":
                        poner_punto_af(cam, float(fx), float(fy))
                        time.sleep(0.15)
                    soltar_af = time.time() + compat.af_presionar(cam, caps, poner)
                    mensaje("enfocando")
                elif orden == "ajustes":
                    ajustes = aj.leer_ajustes(cam, gp)
                    mensaje(aj.mensaje_ajustes(ajustes))
                elif orden.startswith("poner "):
                    # poner <clave> <valor...>  (el valor puede tener espacios, p. ej. "RAW + L")
                    partes = orden.split(" ", 2)
                    clave, valor = partes[1], (partes[2] if len(partes) > 2 else "")
                    error = aj.validar(clave, valor, ajustes)
                    if error:
                        mensaje("error: " + error)
                    else:
                        try:
                            poner(cam, ajustes.get(clave, {}).get("gp", clave), valor)   # nombre real en esta marca
                            mensaje(f"ajuste: {clave}={valor}")
                        except gp.GPhoto2Error as e:
                            mensaje(f"error: la camara no acepto {clave}={valor} ({e})")
                        ajustes = aj.leer_ajustes(cam, gp)     # las opciones pueden cambiar (p. ej. WB -> K)
                        mensaje(aj.mensaje_ajustes(ajustes))
                elif orden == "sincronizar_hora":
                    try:
                        poner(cam, "syncdatetime", 1)
                        mensaje("hora sincronizada")
                    except gp.GPhoto2Error as e:
                        mensaje(f"error: no pude sincronizar la hora ({e})")
                elif orden.startswith("zoom "):
                    if caps["zoom_sensor"]:
                        aplicar_zoom(cam, orden)
                    else:
                        mensaje("zoom nativo: 1x")      # sin zoom del sensor: la interfaz usa el zoom digital
                elif orden.startswith("foco "):
                    _, direccion, tamano, veces = orden.split()
                    try:
                        ev.mover_foco(cam, poner, direccion, tamano, veces, caps["foco_manual"])
                        mensaje("foco movido")
                    except (gp.GPhoto2Error, ValueError) as e:
                        mensaje(f"error: no pude mover el foco ({e}). Pon el lente en AF.")
                elif orden.startswith("sd_"):
                    ts.atender(cam, gp, orden, mensaje)
                elif orden.startswith("importar "):
                    importador.carpeta = orden[9:].strip() or None
                    os.makedirs(importador.carpeta, exist_ok=True)
                elif orden.startswith("probar_zoom"):
                    probar_zoom(cam)
                elif orden.startswith("shoot "):
                    if soltar_af:
                        compat.af_soltar(cam, caps, poner)
                        soltar_af = 0.0
                    mensaje("disparando")
                    archivos = disparar(cam, orden[6:].strip())
                    mensaje("foto guardada: " + ", ".join(archivos))
                    try:
                        poner(cam, "viewfinder", 1)
                    except gp.GPhoto2Error:
                        pass
            # 2) soltar el medio disparo cuando ya enfoco
            if soltar_af and time.time() >= soltar_af:
                compat.af_soltar(cam, caps, poner)
                soltar_af = 0.0
                mensaje("enfoque listo")
            # 3) estado de la camara cada ~4 s (bateria, disparos, modo del dial); si cambia el modo, reenviar ajustes
            if time.time() >= proximo_estado:
                proximo_estado = time.time() + 4.0
                estado = aj.leer_estado(cam, gp)
                mensaje(aj.mensaje_estado(estado))
                if estado.get("modo") != modo_previo:
                    modo_previo = estado.get("modo")
                    ajustes = aj.leer_ajustes(cam, gp)
                    mensaje(aj.mensaje_ajustes(ajustes))
            # 3b) fotos tomadas con el boton fisico de la camara
            importador.revisar(cam, gp, descargar, mensaje)
            # 4) siguiente cuadro de la vista en vivo
            archivo = cam.capture_preview()
            enviar(b"F", bytes(memoryview(archivo.get_data_and_size())))
            errores = 0
        except (SystemExit, Cerrar):
            break
        except gp.GPhoto2Error as e:
            errores += 1
            if errores in (1, 10):
                mensaje(f"error de camara: {e}")
            time.sleep(0.3 if errores < 10 else 1.0)
        except (BrokenPipeError, OSError, ValueError):
            break   # la app se cerro: salir del bucle y cerrar la sesion con la camara de forma ordenada
    # cierre ordenado: que ninguna senal lo interrumpa a mitad
    import signal
    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, signal.SIG_IGN)
    try:
        if ESTADO_ZOOM["nivel"] != "1":
            poner(cam, "eoszoom", "1")
    except gp.GPhoto2Error:
        pass
    restaurar_af(cam)
    try:
        if autoapagado_original and autoapagado_original != "0":
            poner(cam, "autopoweroff", autoapagado_original)   # restaurar el valor que tenia la camara
    except gp.GPhoto2Error:
        pass
    try:
        poner(cam, "viewfinder", 0)
    except gp.GPhoto2Error:
        pass
    cam.exit()


if __name__ == "__main__":
    main()
