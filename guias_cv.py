"""
Guias de composicion dibujadas con OpenCV (para la camara virtual "con guias").
La interfaz web dibuja las mismas guias en SVG (web/js/guias.js); mantener ambas en sincronia.
"""
import math

import cv2
import numpy as np


PHI = (1 + 5 ** 0.5) / 2
INV = 1 / PHI          # 0.618
INV2 = 1 - INV         # 0.382

COLOR_AUREA = (0, 215, 255)    # dorado (BGR)
COLOR_TERCIOS = (255, 255, 255)
COLOR_DIAG = (255, 200, 120)
COLOR_MARCO = (80, 80, 255)

PROPORCIONES = [("Completa", None), ("3:2", 3 / 2), ("4:5", 4 / 5), ("1:1", 1.0), ("9:16", 9 / 16), ("16:9", 16 / 9)]


def area_recorte(w, h, prop):
    """Rectangulo (x, y, w, h) centrado con la proporcion pedida dentro del cuadro."""
    if prop is None:
        return 0, 0, w, h
    if w / h > prop:
        nw = int(round(h * prop))
        return (w - nw) // 2, 0, nw, h
    nh = int(round(w / prop))
    return 0, (h - nh) // 2, w, nh


def puntos_espiral(pasos=12, muestras=40):
    """Espiral aurea en un rectangulo normalizado de ancho PHI y alto 1 (coordenadas con y hacia abajo)."""
    x, y, w, h = 0.0, 0.0, PHI, 1.0
    pts = []
    for i in range(pasos):
        d = i % 4
        if d == 0:      # cuadrado a la izquierda
            s = h; c = (x + s, y + s); p0 = (x, y + s); p1 = (x + s, y); x, w = x + s, w - s
        elif d == 1:    # cuadrado arriba
            s = w; c = (x, y + s); p0 = (x, y); p1 = (x + s, y + s); y, h = y + s, h - s
        elif d == 2:    # cuadrado a la derecha
            s = h; c = (x + w - s, y); p0 = (x + w, y); p1 = (x + w - s, y + s); w = w - s
        else:           # cuadrado abajo
            s = w; c = (x + s, y + h - s); p0 = (x + s, y + h); p1 = (x, y + h - s); h = h - s
        a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
        a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi   # cuarto de vuelta mas corto
        for k in range(muestras + 1):
            a = a0 + da * k / muestras
            pts.append((c[0] + s * math.cos(a), c[1] + s * math.sin(a)))
    return pts


ESPIRAL = puntos_espiral()


def dibujar_espiral(img, rx, ry, rw, rh, orientacion, grosor):
    fh = orientacion in (1, 2)   # voltear horizontal
    fv = orientacion in (2, 3)   # voltear vertical
    vertical = rh > rw
    pts = []
    for u, v in ESPIRAL:
        nx, ny = u / PHI, v              # 0..1
        if vertical:                     # en cuadros verticales se gira 90 grados
            nx, ny = ny, nx
        if fh:
            nx = 1 - nx
        if fv:
            ny = 1 - ny
        pts.append((rx + nx * rw, ry + ny * rh))
    arr = np.array(pts, dtype=np.float32).reshape(-1, 1, 2)
    cv2.polylines(img, [np.round(arr * 16).astype(np.int32)], False, COLOR_AUREA, grosor, cv2.LINE_AA, shift=4)


def linea(img, p0, p1, color, grosor):
    cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), color, grosor, cv2.LINE_AA)


def dibujar_guias(frame, estado):
    img = frame.copy()
    h, w = img.shape[:2]
    g = estado["grosor"]
    rx, ry, rw, rh = area_recorte(w, h, PROPORCIONES[estado["prop"]][1])

    if estado["ocultar"]:
        return img

    if PROPORCIONES[estado["prop"]][1] is not None:   # oscurecer lo que queda fuera del recorte
        sombra = img.copy()
        sombra[:] = (sombra * 0.35).astype(np.uint8)
        sombra[ry:ry + rh, rx:rx + rw] = img[ry:ry + rh, rx:rx + rw]
        img = sombra
        cv2.rectangle(img, (rx, ry), (rx + rw - 1, ry + rh - 1), COLOR_MARCO, g, cv2.LINE_AA)

    if estado["tercios"]:
        for f in (1 / 3, 2 / 3):
            linea(img, (rx + rw * f, ry), (rx + rw * f, ry + rh), COLOR_TERCIOS, g)
            linea(img, (rx, ry + rh * f), (rx + rw, ry + rh * f), COLOR_TERCIOS, g)

    if estado["aurea"]:
        for f in (INV2, INV):
            linea(img, (rx + rw * f, ry), (rx + rw * f, ry + rh), COLOR_AUREA, g)
            linea(img, (rx, ry + rh * f), (rx + rw, ry + rh * f), COLOR_AUREA, g)

    if estado["diagonales"]:
        tl, tr, bl, br = (rx, ry), (rx + rw, ry), (rx, ry + rh), (rx + rw, ry + rh)
        linea(img, tl, br, COLOR_DIAG, g)
        linea(img, tr, bl, COLOR_DIAG, g)
        # perpendiculares desde las otras esquinas (metodo de triangulos aureos)
        for (a, b), q in (((tl, br), tr), ((tl, br), bl), ((tr, bl), tl), ((tr, bl), br)):
            ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
            t = ((q[0] - ax) * dx + (q[1] - ay) * dy) / (dx * dx + dy * dy)
            linea(img, q, (ax + t * dx, ay + t * dy), COLOR_DIAG, g)

    if estado["centro"]:
        cx, cy, L = rx + rw / 2, ry + rh / 2, min(rw, rh) * 0.04
        linea(img, (cx - L, cy), (cx + L, cy), COLOR_TERCIOS, g)
        linea(img, (cx, cy - L), (cx, cy + L), COLOR_TERCIOS, g)

    if estado["dinamica"]:
        dibujar_simetria_dinamica(img, rx, ry, rw, rh, g)

    if estado["armadura"]:
        dibujar_armadura(img, rx, ry, rw, rh, g)

    if estado["rectangulos"]:
        dibujar_rectangulos_aureos(img, rx, ry, rw, rh, estado["orient"], g)

    if estado["seguras"]:
        for f, color in ((0.90, COLOR_TERCIOS), (0.80, COLOR_AUREA)):
            mx, my = rw * (1 - f) / 2, rh * (1 - f) / 2
            cv2.rectangle(img, (int(rx + mx), int(ry + my)), (int(rx + rw - mx), int(ry + rh - my)), color, g,
                          cv2.LINE_AA)
        linea(img, (rx, ry + rh / 3), (rx + rw, ry + rh / 3), COLOR_DIAG, g)   # linea de ojos en retrato

    if estado["espiral"]:
        dibujar_espiral(img, rx, ry, rw, rh, estado["orient"], g)

    nombre = PLANTILLAS[estado["plantilla"]][0] if estado["plantilla"] is not None else "Personalizada"
    texto = (f"[{(estado['plantilla'] or 0) + 1 if estado['plantilla'] is not None else '-'}] {nombre}"
             f" | {PROPORCIONES[estado['prop']][0]} | 1-9 plantilla  K enfocar  Espacio foto  V camara virtual")
    if estado.get("extra"):
        texto += " | " + estado["extra"].replace("Camara virtual: ", "Virtual: ")
    if not estado.get("sin_barra"):
        barra(img, texto)
    return img


def barra(img, texto):
    """Texto legible sobre una franja oscura semitransparente en la parte inferior."""
    h, w = img.shape[:2]
    escala = max(0.45, min(0.7, w / 1700))
    (tw, th), base = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, 1)
    alto = th + base + 12
    zona = img[h - alto:h, 0:w]
    zona[:] = (zona * 0.35).astype(np.uint8)
    cv2.putText(img, texto, (10, h - base - 6), cv2.FONT_HERSHEY_SIMPLEX, escala, (255, 255, 255), 1, cv2.LINE_AA)


def dibujar_simetria_dinamica(img, rx, ry, rw, rh, g):
    """Simetria dinamica (Hambidge): diagonales, reciprocas hasta el borde y lineas por los 'ojos'."""
    tl, tr, bl, br = (rx, ry), (rx + rw, ry), (rx, ry + rh), (rx + rw, ry + rh)
    linea(img, tl, br, COLOR_DIAG, g)
    linea(img, tr, bl, COLOR_DIAG, g)
    for (a, b), q in (((tl, br), tr), ((tl, br), bl), ((tr, bl), tl), ((tr, bl), br)):
        ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
        t = ((q[0] - ax) * dx + (q[1] - ay) * dy) / (dx * dx + dy * dy)
        pie = (ax + t * dx, ay + t * dy)
        # prolongar la reciproca desde la esquina, pasando por el pie, hasta tocar el borde
        vx, vy = pie[0] - q[0], pie[1] - q[1]
        ts = []
        for borde_x in (rx, rx + rw):
            if abs(vx) > 1e-9:
                ts.append((borde_x - q[0]) / vx)
        for borde_y in (ry, ry + rh):
            if abs(vy) > 1e-9:
                ts.append((borde_y - q[1]) / vy)
        tmax = min(t_ for t_ in ts if t_ > 1e-6)
        linea(img, q, (q[0] + vx * tmax, q[1] + vy * tmax), COLOR_DIAG, g)
        # lineas verticales y horizontales por el "ojo"
        linea(img, (pie[0], ry), (pie[0], ry + rh), COLOR_AUREA, max(1, g - 1))
        linea(img, (rx, pie[1]), (rx + rw, pie[1]), COLOR_AUREA, max(1, g - 1))


def dibujar_armadura(img, rx, ry, rw, rh, g):
    """Armadura armonica del rectangulo: diagonales, rombo y lineas a los puntos medios."""
    tl, tr, bl, br = (rx, ry), (rx + rw, ry), (rx, ry + rh), (rx + rw, ry + rh)
    mt, mb, ml, mr = (rx + rw / 2, ry), (rx + rw / 2, ry + rh), (rx, ry + rh / 2), (rx + rw, ry + rh / 2)
    for a, b in ((tl, br), (tr, bl), (mt, mr), (mr, mb), (mb, ml), (ml, mt),
                 (tl, mr), (tl, mb), (tr, ml), (tr, mb), (bl, mt), (bl, mr), (br, mt), (br, ml)):
        linea(img, a, b, COLOR_DIAG, g)
    linea(img, mt, mb, COLOR_TERCIOS, max(1, g - 1))
    linea(img, ml, mr, COLOR_TERCIOS, max(1, g - 1))


def dibujar_rectangulos_aureos(img, rx, ry, rw, rh, orientacion, g, pasos=8):
    """Subdivision del cuadro en cuadrados y rectangulos aureos (sin la espiral)."""
    fh = orientacion in (1, 2)
    fv = orientacion in (2, 3)
    vertical = rh > rw

    def a_pantalla(u, v):
        nx, ny = u / PHI, v
        if vertical:
            nx, ny = ny, nx
        if fh:
            nx = 1 - nx
        if fv:
            ny = 1 - ny
        return rx + nx * rw, ry + ny * rh

    x, y, w, h = 0.0, 0.0, PHI, 1.0
    for i in range(pasos):
        d = i % 4
        if d == 0:
            s = h; p0, p1 = (x + s, y), (x + s, y + h); x, w = x + s, w - s
        elif d == 1:
            s = w; p0, p1 = (x, y + s), (x + w, y + s); y, h = y + s, h - s
        elif d == 2:
            s = h; p0, p1 = (x + w - s, y), (x + w - s, y + h); w = w - s
        else:
            s = w; p0, p1 = (x, y + h - s), (x + w, y + h - s); h = h - s
        linea(img, a_pantalla(*p0), a_pantalla(*p1), COLOR_AUREA, g)


# (nombre, guias activas)
PLANTILLAS = [
    ("Aurea: cuadricula + espiral", {"aurea", "espiral"}),
    ("Espiral aurea", {"espiral"}),
    ("Cuadricula aurea (phi)", {"aurea"}),
    ("Regla de tercios", {"tercios"}),
    ("Triangulos aureos", {"diagonales"}),
    ("Simetria dinamica", {"dinamica"}),
    ("Armadura armonica", {"armadura"}),
    ("Rectangulos aureos", {"rectangulos", "espiral"}),
    ("Zonas seguras / retrato", {"seguras", "centro"}),
]
GUIAS = ("aurea", "espiral", "tercios", "diagonales", "centro", "dinamica", "armadura", "rectangulos", "seguras")


def aplicar_plantilla(estado, indice):
    indice %= len(PLANTILLAS)
    activas = PLANTILLAS[indice][1]
    for k in GUIAS:
        estado[k] = k in activas
    estado["plantilla"] = indice
    estado["ocultar"] = False


def estado_inicial():
    e = {"orient": 0, "prop": 0, "grosor": 2, "ocultar": False, "plantilla": 0, "extra": ""}
    aplicar_plantilla(e, 0)
    return e
