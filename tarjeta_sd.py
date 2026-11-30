"""Fase 3 (lado de la camara): explorador de la tarjeta SD.

Ordenes (las atiende gphoto_server.py):
  sd_listar                       -> "sd: [{"ruta": "/store_00020001/DCIM/100CANON/IMG_0001.JPG"}, ...]"
  sd_mini <ruta>                  -> "sd_mini: <ruta> <jpeg en base64>"  (miniatura que guarda la camara)
  sd_descargar <ruta> <carpeta>   -> "sd descargado: <archivo>"
  sd_borrar <ruta>                -> "sd borrado: <ruta>"
"""
import base64
import json
import os

MAXIMO = 3000


def _partir(ruta):
    carpeta, nombre = ruta.rsplit("/", 1)
    return carpeta or "/", nombre


def listar(cam):
    archivos = []

    def recorrer(carpeta):
        if len(archivos) >= MAXIMO:
            return
        for nombre, _ in cam.folder_list_files(carpeta):
            archivos.append({"ruta": carpeta.rstrip("/") + "/" + nombre})
        for sub, _ in cam.folder_list_folders(carpeta):
            recorrer(carpeta.rstrip("/") + "/" + sub)

    recorrer("/")
    archivos.sort(key=lambda a: a["ruta"], reverse=True)     # Canon numera en orden: lo mas nuevo primero
    return archivos



def atender(cam, gp, orden, mensaje):
    """Devuelve True si la orden era de este modulo."""
    partes = orden.split(" ", 2)
    cmd = partes[0]
    try:
        if cmd == "sd_listar":
            mensaje("sd: " + json.dumps(listar(cam)))
        elif cmd == "sd_mini":
            carpeta, nombre = _partir(partes[1])
            archivo = cam.file_get(carpeta, nombre, gp.GP_FILE_TYPE_PREVIEW)   # guardar en variable (memoryview)
            datos = bytes(memoryview(archivo.get_data_and_size()))
            mensaje(f"sd_mini: {partes[1]} " + base64.b64encode(datos).decode("ascii"))
        elif cmd == "sd_descargar":
            carpeta, nombre = _partir(partes[1])
            os.makedirs(partes[2], exist_ok=True)
            cam.file_get(carpeta, nombre, gp.GP_FILE_TYPE_NORMAL).save(os.path.join(partes[2], nombre))
            mensaje("sd descargado: " + nombre)
        elif cmd == "sd_borrar":
            carpeta, nombre = _partir(partes[1])
            cam.file_delete(carpeta, nombre)
            mensaje("sd borrado: " + partes[1])
        else:
            return False
    except gp.GPhoto2Error as e:
        mensaje(f"error: tarjeta SD: {e}")
    return True
