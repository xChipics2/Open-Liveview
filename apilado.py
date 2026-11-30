"""Fase 3: apilado de enfoque (focus stacking) con el enfoque manual motorizado de la camara.

Uso: enfocar a mano (o con los botones ◀ ▶) el punto MAS CERCANO, y la secuencia va alejando el foco
`pasos` veces de tamano `tamano` entre foto y foto. Al final fusiona lo mas nitido de cada una.
"""
import glob
import os

import cv2
import numpy as np


def apilar(sec, fotos, pasos, tamano, fusionar):
    carpeta = sec._nueva_carpeta("apilado")
    sec._actualizar(tipo="apilado", paso=0, total=fotos, carpeta=os.path.basename(carpeta), mensaje="Apilado en marcha")
    sec.avisar(f"secuencia: apilado de enfoque de {fotos} fotos ({pasos} pasos de tamaño {tamano} entre fotos)")
    for i in range(fotos):
        if sec.cancelar.is_set():
            break
        sec._actualizar(mensaje=f"Foto {i + 1} de {fotos}")
        if sec.disparar_y_esperar(carpeta) is None and sec.cancelar.is_set():
            break
        sec._actualizar(paso=i + 1)
        if i < fotos - 1 and not sec.mover_foco_y_esperar("Far", tamano, pasos):
            sec.avisar("error: no pude mover el foco (pon el lente en AF y la cámara en vista en vivo)")
            break
    resultado = ""
    if fusionar and sec.estado.get("paso", 0) >= 2 and not sec.cancelar.is_set():
        sec._actualizar(mensaje="Fusionando el enfoque…")
        resultado = fusionar_enfoque(carpeta)
    txt = f"Apilado terminado: {sec.estado.get('paso', 0)} fotos" + (f" · fusión {os.path.basename(resultado)}" if resultado else "")
    sec._actualizar(mensaje=txt, resultado=resultado)
    sec.avisar("secuencia: " + txt)


def _alinear(ref_gris, img):
    """Alinea img con la referencia (el cambio de foco cambia un poco el tamano: 'focus breathing')."""
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    escala = 1000 / max(gris.shape)
    a = cv2.resize(ref_gris, None, fx=escala, fy=escala)
    b = cv2.resize(gris, None, fx=escala, fy=escala)
    m = np.eye(2, 3, dtype=np.float32)
    try:
        _, m = cv2.findTransformECC(a, b, m, cv2.MOTION_AFFINE,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4), None, 5)
    except cv2.error:
        return img
    m[:, 2] /= escala
    h, w = ref_gris.shape
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def fusionar_enfoque(carpeta):
    """Por cada pixel elige la foto con mas detalle (laplaciano suavizado). Devuelve la ruta o ''."""
    rutas = sorted(r for r in glob.glob(os.path.join(carpeta, "*.jpg")) + glob.glob(os.path.join(carpeta, "*.JPG"))
                   if not os.path.basename(r).startswith("apilado_fusion"))
    if len(rutas) < 2:
        return ""
    ref = cv2.imread(rutas[0])
    ref_gris = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    mejor = ref.copy()
    mejor_nitidez = None
    for r in rutas:
        img = ref if r == rutas[0] else _alinear(ref_gris, cv2.imread(r))
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        nit = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(gris, (3, 3), 0), cv2.CV_32F, ksize=3)), (0, 0), 4)
        if mejor_nitidez is None:
            mejor_nitidez = nit
            continue
        mascara = nit > mejor_nitidez
        mejor[mascara] = img[mascara]
        mejor_nitidez = np.maximum(mejor_nitidez, nit)
    salida = os.path.join(carpeta, "apilado_fusion.jpg")
    cv2.imwrite(salida, mejor, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return salida
