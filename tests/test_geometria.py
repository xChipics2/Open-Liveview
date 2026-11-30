"""Pruebas rapidas de la logica pura (sin camara, sin ventana)."""
import numpy as np

import camara
import guias_cv as ga


def test_area_recorte_respeta_proporcion():
    for prop in (3 / 2, 4 / 5, 1.0, 9 / 16, 16 / 9):
        x, y, w, h = ga.area_recorte(960, 640, prop)
        assert abs(w / h - prop) < 0.01
        assert 0 <= x and 0 <= y and x + w <= 960 and y + h <= 640


def test_area_recorte_completa():
    assert ga.area_recorte(960, 640, None) == (0, 0, 960, 640)


def test_espiral_dentro_del_rectangulo_aureo():
    pts = np.array(ga.ESPIRAL)
    assert pts[:, 0].min() >= -1e-6 and pts[:, 0].max() <= ga.PHI + 1e-6
    assert pts[:, 1].min() >= -1e-6 and pts[:, 1].max() <= 1 + 1e-6


def test_plantillas_activan_solo_sus_guias():
    e = ga.estado_inicial()
    for i, (_, activas) in enumerate(ga.PLANTILLAS):
        ga.aplicar_plantilla(e, i)
        assert {k for k in ga.GUIAS if e[k]} == activas


def test_dibujar_guias_no_cambia_tamano_ni_original():
    img = np.full((640, 960, 3), 80, np.uint8)
    e = ga.estado_inicial()
    for i in range(len(ga.PLANTILLAS)):
        ga.aplicar_plantilla(e, i)
        out = ga.dibujar_guias(img, e)
        assert out.shape == img.shape
    assert (img == 80).all()          # no modifica la imagen original


def test_ruta_wsl():
    assert camara.a_ruta_wsl(r"C:\Users\x\Pictures\GuiaAurea") == "/mnt/c/Users/x/Pictures/GuiaAurea"
