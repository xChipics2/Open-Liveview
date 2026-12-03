<div align="center">

# 📐 Open Liveview

🌐 [English](README.md) · **Español**

**Funciones tipo Magic Lantern para tu cámara por USB: Canon, Nikon, Sony, Fujifilm, Panasonic y más. Sin tocar el firmware.**

Guías de composición, focus peaking, zebras, falso color, zoom híbrido, control total de la exposición,
intervalómetro, bracketing HDR, apilado de enfoque y explorador de la tarjeta SD… todo por USB.

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-soportado-000000?logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-soportado-FCC624?logo=linux&logoColor=black)
![gphoto2](https://img.shields.io/badge/libgphoto2-PTP%2FUSB-6E4C9E)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)

<img src="docs/captura.png" alt="Guía Áurea: vista en vivo con la espiral áurea, barra de exposición y pestaña Cámara" width="900">

</div>

---

## 💸 ¿Por qué?

Usar la cámara conectada al PC (vista en vivo, control remoto, webcam) suele requerir programas de pago o con suscripción.
**Open Liveview es gratis y de código abierto**: usa [libgphoto2](http://www.gphoto.org/) y funciona en Windows, macOS y Linux.

> [!NOTE]
> La interfaz está en **español e inglés**. Cambia con el botón **ES / EN** de la barra superior (por defecto usa el idioma del sistema).

## ✨ Qué hace

| | Función | Detalles |
|---|---|---|
| 🌀 | **Guías de composición** | Proporción áurea, espiral (4 orientaciones), tercios, diagonales, triángulos, centro. Siguen visibles con zoom. |
| 🎯 | **Asistentes de enfoque y exposición** | Focus peaking, zebras, falso color, LUT `.cube`, histograma, forma de onda y vectorscopio (WebGL2, a 30 fps). |
| 🔍 | **Zoom híbrido 1–20×** | Digital hasta 5×; desde 5× usa el zoom real del sensor (1200×800) para enfocar al detalle. |
| 👆 | **Tocar para enfocar** | Clic en la imagen: mueve el punto AF de la cámara y enfoca ahí (Canon). |
| 🎛️ | **Barra de exposición** | ISO, apertura, velocidad, balance y compensación con ruedas tipo Halide (rueda del ratón o teclado). Indica qué decide la cámara y qué decides tú. |
| 📸 | **Disparo remoto + revisión** | Foto a la carpeta del PC, a la tarjeta o a ambas; revisión con histograma y zoom 100 %; sugerencia ETTR; preajustes. |
| ⏱️ | **Intervalómetro → timelapse** | Arma el video `.mp4` al terminar, con *deflicker*. |
| ◐ | **Bracketing HDR** | 3, 5 o 7 fotos (compensación, o velocidad en modo M) y fusión automática. |
| ◎ | **Apilado de enfoque** | Mueve el motor de enfoque entre fotos y fusiona lo más nítido de cada una (macro). |
| 📥 | **Importación automática** | Las fotos que tomas con el botón de la cámara bajan solas al PC. |
| 💾 | **Explorador de la tarjeta SD** | Miniaturas, descargar al PC y borrar (con confirmación). Atajo `T`. |
| 🎥 | **Cámara virtual** | La vista en vivo (limpia o con guías) en Zoom, Meet, OBS… vía *OBS Virtual Camera*. |

<details>
<summary><b>📷 Más capturas</b></summary>
<br>
<img src="docs/peaking.png" alt="Focus peaking" width="900">
</details>

> [!NOTE]
> Funciona con **cualquier cámara que [libgphoto2](http://www.gphoto.org/proj/libgphoto2/support.php) soporte con vista en vivo**
> (Canon, Nikon, Sony, Fujifilm, Panasonic, OM System/Olympus, Pentax…). La app detecta qué puede hacer tu cámara
> por USB y oculta los controles que no tenga. Desarrollada y probada con una **Canon EOS M50 Mark II**.

### 📷 Cámaras compatibles

| Función | Canon EOS / R / M | Nikon | Sony, Fujifilm, Panasonic, otras |
|---|:-:|:-:|:-:|
| Vista en vivo, guías, peaking, zebras, falso color, medidores, LUT | ✅ | ✅ | ✅ |
| Disparo remoto, revisión, intervalómetro, bracketing HDR | ✅ | ✅ | ✅ ¹ |
| ISO / apertura / velocidad / balance / compensación | ✅ | ✅ | ✅ ¹ |
| Explorador de la SD · importación automática · webcam virtual | ✅ | ✅ | ✅ ¹ |
| Autoenfoque remoto | ✅ | ✅ | según el modelo |
| Tocar para enfocar (mueve el punto AF) | ✅ | — | — |
| Zoom del sensor 5× / 10× para enfocar al detalle | ✅ | — | — |
| Apilado de enfoque (foco motorizado) | ✅ | ✅ | — |

¹ Según lo que cada modelo exponga por USB (la app muestra solo los ajustes que tu cámara informa).
¿Probaste otra cámara? Abre un *issue* con su nombre y qué funciona, para ampliar esta tabla.

---

## 🧭 Cómo funciona

```
          ┌────────────── tu PC ──────────────┐
 Cámara ─USB─▶ camera/gphoto_server.py ──▶ app/guia_aurea_app.py ──▶ ventana (HTML + WebGL2)
 (PTP)        (libgphoto2)         (servidor local 127.0.0.1)    └──▶ cámara virtual (opcional)
```

- **macOS / Linux:** `camera/gphoto_server.py` corre directamente con `python-gphoto2`.
- **Windows:** libgphoto2 no existe para Windows, así que el servidor corre dentro de **WSL (Ubuntu)** y la cámara
  se le pasa por USB con **usbipd-win**. La app lo hace todo sola (conecta, reintenta y reconecta).

---

## 🚀 Instalación

Necesitas **Python 3.12+** ([python.org](https://www.python.org/downloads/); en Windows marca *“Add python.exe to PATH”*)
y la cámara por **USB**, encendida, en **P**, **Av**, **Tv** o **M**.

```bash
git clone https://github.com/xChipics2/Open-Liveview.git
```
(o **Code → Download ZIP** y descomprímelo en una carpeta fija)

### 🪟 Windows 10 / 11

Doble clic en **`install.bat`** y acepta el permiso de administrador. Prepara todo:

| | Qué hace |
|---|---|
| 🐍 | Instala los paquetes de Python (`requirements.txt`) |
| 🐧 | Instala **WSL + Ubuntu** y **gphoto2** dentro (libgphoto2 no existe para Windows) |
| 🔌 | Instala **usbipd-win** y comparte la cámara con WSL |
| 📹 | Registra la webcam virtual **“Open Liveview”** (Zoom, Meet, Discord y OBS la ven con ese nombre) |
| 🖥️ | Crea un acceso directo **Open Liveview** en el escritorio |

> [!NOTE]
> Si WSL no estaba instalado, Windows puede pedir reiniciar: abre *Ubuntu* una vez para crear tu usuario y vuelve a ejecutar `install.bat`.
> Conecta y enciende la cámara antes de instalar para compartirla con WSL (cualquier marca; o después vuelve a ejecutar `install.bat`).

Ábrela desde el acceso directo del escritorio o con **`Open Liveview.bat`**.

### 🍎 macOS · 🐧 Linux

```bash
cd Open-Liveview && ./install.sh
./open_liveview.sh
```

`install.sh` instala **libgphoto2** (Homebrew en macOS; `apt`, `dnf` o `pacman` en Linux), un entorno de Python en `.venv`
y, en Linux, la webcam virtual **“Open Liveview”** con `v4l2loopback`. En macOS la webcam virtual usa
[OBS Studio](https://obsproject.com) (*OBS Virtual Camera*).

> [!TIP]
> Si el sistema toma la cámara primero (*Fotos* / *Captura de Imagen* en macOS, o el escritorio de Linux montándola como disco),
> la app la libera al conectar. Si aun así no la ve, cierra esas apps o desmonta la cámara.

### 🔄 Actualizar

Cierra la app y ejecuta **`update.bat`** (Windows) o **`./update.sh`** (macOS / Linux). Descarga la última versión
(con `git pull` si clonaste el repositorio) y actualiza los paquetes de Python. Tus fotos y ajustes se conservan.

### ✅ Probar sin cámara

```bash
python open_liveview.py --simulada
```
Abre la app completa con una **cámara simulada** (escena de prueba con dos planos de foco).

## ⌨️ Atajos

| Tecla | Acción | Tecla | Acción |
|---|---|---|---|
| `Espacio` | Foto | `K` | Enfocar |
| `E` | Focus peaking | `Z` | Zebras |
| `X` | Falso color | `M` | Medidores |
| `H` | Mostrar/ocultar guías | `T` | Tarjeta SD |
| `F` | Pantalla completa | `?` | Todos los atajos |
| `1`–`9` | Elegir guía | `L` | Zoom 1× → 5× → 10× |
| `V` | Cámara virtual | `Tab` | Ocultar panel lateral |

---

## 💡 Consejos

- **Modo del dial:** el modo (P/Av/Tv/M) **no se puede cambiar por USB**; gíralo en la cámara y la app lo detecta al instante.
- **Modo video:** por USB la cámara no informa el lente y desactiva el AF; usa los modos de foto.
- **Fotos:** se guardan en `Imágenes/GuiaAurea`. Por defecto van **solo al PC**; cámbialo en *Cámara → Guardar fotos en*.
- **Autoapagado:** mientras la app está abierta, la cámara no se apaga sola; al cerrar se restaura su ajuste.
- **Vista en vivo:** máximo 30 fps (es el límite de la cámara por USB).

## 🛠️ Desarrollo

```bash
python tools/verificar.py          # ruff + sintaxis JS + pruebas (cámara simulada), en una línea
python tools/verificar.py --rapido # sin las pruebas de interfaz (Playwright)
```

Para las pruebas: `pip install pytest ruff playwright`. Las de interfaz usan Microsoft Edge (`channel="msedge"`).

```
Open-Liveview/
├── open_liveview.py        ← abre la app
├── install.bat / install.sh, update.bat / update.sh, Open Liveview.bat / open_liveview.sh
├── app/                    ← corre en tu computadora
│   ├── guia_aurea_app.py   servidor HTTP local, ventana, reconexión, webcam virtual
│   ├── camara.py           cliente del servidor de cámara (protocolo por stdin/stdout)
│   ├── secuencias.py, apilado.py   intervalómetro, timelapse, bracketing HDR, apilado de enfoque
│   ├── rutas_extra.py, webcam_windows.py   explorador de la SD, webcam “Open Liveview”
│   └── guias_cv.py         guías dibujadas en la webcam virtual
├── camera/                 ← habla con la cámara (dentro de WSL en Windows)
│   ├── gphoto_server.py    libgphoto2: vista en vivo, AF, zoom, disparo, ajustes, tarjeta SD
│   ├── ajustes_camara.py, eventos_camara.py, tarjeta_sd.py
│   └── camara_simulada.py  el mismo protocolo, sin cámara
├── web/                    ← interfaz (HTML, CSS y JS sin dependencias; asistentes en WebGL2; i18n.js = EN/ES)
├── vendor/unitycapture/    ← controlador de la webcam virtual para Windows (MIT)
├── scripts/                ← install_windows.ps1, update_windows.ps1
├── tests/  tools/  docs/
```

## 🗺️ Próximamente

- Live Composite, bulb con temporizador, comparar con una foto (papel cebolla), sesiones y calificación con estrellas.
- Video y streaming: grabar desde la app, *rack focus*, líneas de encuadre de cine.
- Autoenfoque remoto, tocar para enfocar y apilado de enfoque para más marcas (Sony, Fujifilm, Panasonic): se buscan personas que prueben.

---

<div align="center">

Hecho con ☕ y una M50 Mark II · Licencia [MIT](LICENSE) · Sin relación con ningún fabricante de cámaras

</div>
