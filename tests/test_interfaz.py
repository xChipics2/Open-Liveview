"""La interfaz real en Edge (Playwright), contra la camara simulada. Guarda capturas en tests/salida/."""
import os

import pytest

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def pagina(app_simulada):
    with pw.sync_playwright() as p:
        nav = p.chromium.launch(channel="msedge", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pag = nav.new_page(viewport={"width": 1400, "height": 880})
        errores = []
        pag.on("pageerror", lambda e: errores.append(str(e)))
        pag.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
        pag.goto(app_simulada.url + "?plantilla=0&visible=1&zoom=1&peak=0&zebra=0&falso=0&medidor=0")
        pag.wait_for_function("document.getElementById('vivo').naturalWidth > 0", timeout=20000)
        pag.errores = errores
        yield pag
        nav.close()


def test_carga_sin_errores(pagina, salida):
    pagina.wait_for_timeout(800)
    pagina.screenshot(path=os.path.join(salida, "ui_inicio.png"))
    assert not pagina.errores, pagina.errores


def test_plantillas_se_dibujan(pagina):
    for tecla in "123456789":
        pagina.keyboard.press(tecla)
        assert pagina.locator("#ov line, #ov polyline, #ov rect").count() > 0, f"plantilla {tecla} vacia"
    pagina.keyboard.press("1")


def test_asistentes_activan_webgl(pagina, salida):
    pagina.keyboard.press("e")      # peaking
    pagina.keyboard.press("m")      # histograma
    pagina.wait_for_timeout(600)
    assert pagina.locator("#gl").is_visible()
    assert pagina.locator("#cHist").is_visible()
    pagina.screenshot(path=os.path.join(salida, "ui_peaking.png"))
    pagina.keyboard.press("e")
    for _ in range(4):
        pagina.keyboard.press("m")  # volver a "Ninguno"


def test_tocar_para_enfocar_muestra_cuadro(pagina):
    caja = pagina.locator("#stage").bounding_box()
    pagina.mouse.click(caja["x"] + caja["width"] * 0.62, caja["y"] + caja["height"] * 0.55)
    pagina.wait_for_selector("#foco.listo", timeout=8000)


def test_barra_exposicion_y_rueda(pagina, app_simulada, salida):
    iso = pagina.locator('.ex[data-clave="iso"]')
    pagina.wait_for_function("document.querySelector('.ex[data-clave=\"iso\"] .va').textContent !== '—'", timeout=10000)
    ap = pagina.locator('.ex[data-clave="aperture"]')
    assert "bloq" in ap.get_attribute("class")              # modo P: la apertura la elige la camara
    iso.click()
    pagina.wait_for_selector("#rueda.on")
    pagina.locator("#ruedaLista button", has_text="800").first.click()
    pagina.wait_for_function("document.querySelector('.ex[data-clave=\"iso\"] .va').textContent === '800'")
    pagina.screenshot(path=os.path.join(salida, "ui_fase2_rueda.png"))
    pagina.keyboard.press("Escape")
    t = 0
    while app_simulada.get("/api/ajustes")["ajustes"]["iso"]["valor"] != "800" and t < 20:
        pagina.wait_for_timeout(200)
        t += 1
    assert app_simulada.get("/api/ajustes")["ajustes"]["iso"]["valor"] == "800"


def test_pestanas_y_panel(pagina, salida):
    for tab in ("camara", "composicion", "asistentes", "ajustes"):
        pagina.click(f'#tabs button[data-tab="{tab}"]')
        assert pagina.locator(f'.panel[data-panel="{tab}"]').is_visible()
    pagina.click('#tabs button[data-tab="camara"]')
    assert pagina.locator('select[data-aj="afmethod"] option').count() >= 2
    pagina.screenshot(path=os.path.join(salida, "ui_fase2_camara.png"))
    pagina.keyboard.press("Tab")                            # ocultar panel
    assert not pagina.locator("#lateral").is_visible()
    pagina.keyboard.press("Tab")
    assert pagina.locator("#lateral").is_visible()
    pagina.click('#tabs button[data-tab="composicion"]')


def test_botones_flotantes(pagina):
    pagina.click('#herramientas button[data-h="zebra"]')
    assert "on" in pagina.locator('#herramientas button[data-h="zebra"]').get_attribute("class")
    pagina.click('#herramientas button[data-h="zebra"]')
    assert "on" not in pagina.locator('#herramientas button[data-h="zebra"]').get_attribute("class")


def test_zoom_con_rueda_mantiene_plantilla(pagina, salida):
    caja = pagina.locator("#stage").bounding_box()
    pagina.mouse.move(caja["x"] + caja["width"] * 0.62, caja["y"] + caja["height"] * 0.55)
    for _ in range(8):
        pagina.mouse.wheel(0, -120)
    pagina.wait_for_timeout(1500)
    zoom = float(pagina.locator("#zoomTxt").inner_text().replace("×", ""))
    assert zoom > 2.5
    assert pagina.locator("#ov line, #ov polyline").count() > 0        # la plantilla sigue visible
    pagina.screenshot(path=os.path.join(salida, "ui_zoom.png"))
    pagina.keyboard.press("Escape")
    assert pagina.locator("#zoomTxt").inner_text().startswith("1.0")
    assert not pagina.errores, pagina.errores
