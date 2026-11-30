<div align="center">

# 📐 Open Liveview

🌐 [English](README.md) · **Español**

**Funciones tipo Magic Lantern para la Canon EOS M50 Mark II — sin tocar el firmware.**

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
| 👆 | **Tocar para enfocar** | Clic en la imagen: mueve el punto AF de la cámara y enfoca ahí. |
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
> Probado con la **Canon EOS M50 Mark II**. Otras cámaras compatibles con [libgphoto2](http://www.gphoto.org/proj/libgphoto2/support.php)
> deberían mostrar la vista en vivo y disparar, pero algunos controles (zoom del sensor, punto AF) son específicos de Canon.

---

## 🧭 Cómo funciona

```
          ┌────────────── tu PC ──────────────┐
 Canon ──USB──▶ gphoto_server.py ──▶ guia_aurea_app.py ──▶ ventana (HTML + WebGL2)
 (PTP)        (libgphoto2)         (servidor local 127.0.0.1)    └──▶ cámara virtual (opcional)
```

- **macOS / Linux:** `gphoto_server.py` corre directamente con `python-gphoto2`.
- **Windows:** libgphoto2 no existe para Windows, así que el servidor corre dentro de **WSL (Ubuntu)** y la cámara
  se le pasa por USB con **usbipd-win**. La app lo hace todo sola (conecta, reintenta y reconecta).

---

## 🚀 Instalación

Necesitas **Python 3.12 o más nuevo** y la cámara conectada por **USB** (encendida, en modo **P**, **Av**, **Tv** o **M**).

<details open>
<summary><h3>🪟 Windows 10 / 11</h3></summary>

1. **Python** — instálalo desde [python.org](https://www.python.org/downloads/) (marca *“Add python.exe to PATH”*).

2. **WSL con Ubuntu** — en PowerShell **como administrador**:
   ```powershell
   wsl --install -d Ubuntu
   ```
   Reinicia si te lo pide y abre *Ubuntu* una vez para crear tu usuario.

3. **gphoto2 dentro de Ubuntu:**
   ```powershell
   wsl -d Ubuntu -u root -- apt update
   ```
   ```powershell
   wsl -d Ubuntu -u root -- apt install -y gphoto2 python3-gphoto2 usbutils
   ```

4. **usbipd-win** (pasa la cámara USB a WSL):
   ```powershell
   winget install --exact dorssel.usbipd-win
   ```
   Con la cámara conectada y encendida, compártela **una sola vez** (PowerShell como administrador):
   ```powershell
   usbipd bind --hardware-id 04a9:32f9
   ```
   > Para otra cámara, busca su `VID:PID` con `usbipd list`.

5. **La app:**
   ```powershell
   git clone https://github.com/xChipics2/Open-Liveview.git
   ```
   ```powershell
   cd Open-Liveview; py -m pip install -r requirements.txt
   ```

6. **Abrir:** doble clic en **`Guia Aurea App.bat`** (o `py guia_aurea_app.py`).

</details>

<details>
<summary><h3>🍎 macOS</h3></summary>

1. Instala [Homebrew](https://brew.sh) y luego:
   ```bash
   brew install python libgphoto2 pkg-config
   ```
2. La app:
   ```bash
   git clone https://github.com/xChipics2/Open-Liveview.git && cd Open-Liveview
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Abrir:
   ```bash
   ./guia_aurea.sh
   ```

> [!TIP]
> macOS abre la cámara por su cuenta (proceso `PTPCamera`, de *Fotos* / *Captura de Imagen*) y la bloquea.
> La app lo cierra sola al conectar; si aun así no la ve, cierra *Fotos* y *Captura de Imagen*.

</details>

<details>
<summary><h3>🐧 Linux (Ubuntu / Debian / Fedora / Arch)</h3></summary>

1. Dependencias del sistema:
   ```bash
   # Ubuntu / Debian
   sudo apt install python3 python3-venv python3-gphoto2 gphoto2 libgirepository1.0-dev gir1.2-webkit2-4.1
   # Fedora
   sudo dnf install python3 gphoto2 libgphoto2-devel webkit2gtk4.1 python3-gobject
   # Arch
   sudo pacman -S python gphoto2 libgphoto2 webkit2gtk-4.1 python-gobject
   ```
2. La app (el `venv` con `--system-site-packages` aprovecha `gphoto2` y GTK del sistema):
   ```bash
   git clone https://github.com/xChipics2/Open-Liveview.git && cd Open-Liveview
   python3 -m venv --system-site-packages .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Abrir:
   ```bash
   ./guia_aurea.sh
   ```

> [!TIP]
> Si el escritorio “monta” la cámara como disco, la bloquea. La app detiene `gvfs-gphoto2-volume-monitor` al conectar;
> si sigue sin verla, desmóntala desde el gestor de archivos. Para la **cámara virtual** instala `v4l2loopback`.

</details>

### ✅ Probar sin cámara

```bash
python guia_aurea_app.py --simulada
```
Abre la app completa con una **cámara simulada** (escena de prueba con dos planos de foco). Útil para ver la interfaz
o desarrollar sin la cámara.

---

## 📹 Webcam virtual con el nombre “Open Liveview”

Los botones **Cámara virtual** (*Limpia* / *Con guías*) envían la vista en vivo a Zoom, Meet, Discord, OBS…
El nombre que esas apps muestran lo pone el controlador de la cámara virtual:

| Sistema | Controlador | Nombre que aparece |
|---|---|---|
| 🪟 Windows | [Unity Capture](https://github.com/schellingb/UnityCapture) (recomendado) | **Open Liveview** |
| 🪟 Windows | [OBS Studio](https://obsproject.com) (alternativa) | OBS Virtual Camera |
| 🍎 macOS | [OBS Studio](https://obsproject.com) | OBS Virtual Camera |
| 🐧 Linux | `v4l2loopback` | el que pongas en `card_label` |

**Windows (Unity Capture):**
1. Descarga el repositorio en ZIP desde [github.com/schellingb/UnityCapture](https://github.com/schellingb/UnityCapture) y descomprímelo en una carpeta fija (p. ej. `C:\Tools\UnityCapture`). No la muevas después.
2. En la carpeta `Install`, clic derecho en **`InstallCustomName.bat`** → **Ejecutar como administrador**, y escribe el nombre **`Open Liveview`** exactamente así.
3. Reinicia la app: usa *Open Liveview* sola, y si Unity Capture no está instalado vuelve a OBS.

Para quitarlo, ejecuta `Uninstall.bat` (como administrador) desde la misma carpeta.

**Linux:**
```bash
sudo apt install v4l2loopback-dkms   # Fedora: akmod-v4l2loopback · Arch: v4l2loopback-dkms
sudo modprobe v4l2loopback devices=1 exclusive_caps=1 card_label="Open Liveview"
```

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
python verificar.py          # ruff + sintaxis JS + pruebas (con la cámara simulada), en una línea
python verificar.py --rapido # sin las pruebas de interfaz (Playwright)
```

Para las pruebas: `pip install pytest ruff playwright`. Las de interfaz usan Microsoft Edge (`channel="msedge"`).

| Archivo | Para qué |
|---|---|
| `guia_aurea_app.py` | Servidor HTTP local, ventana, reconexión, cámara virtual |
| `camara.py` | Cliente del servidor de cámara (protocolo por stdin/stdout) |
| `gphoto_server.py` | Habla con la cámara (libgphoto2): vista en vivo, AF, zoom, disparo, ajustes |
| `camara_simulada.py` | El mismo protocolo, sin cámara |
| `secuencias.py`, `apilado.py` | Intervalómetro, timelapse, bracketing HDR, apilado de enfoque |
| `tarjeta_sd.py`, `fase3_rutas.py` | Explorador de la tarjeta SD |
| `web/` | Interfaz (HTML, CSS y JS sin dependencias; asistentes en WebGL2) |

## 🗺️ Próximamente

- Live Composite, bulb con temporizador, comparar con una foto (papel cebolla), sesiones y calificación con estrellas.
- Video y streaming: grabar desde la app, *rack focus*, líneas de encuadre de cine.

---

<div align="center">

Hecho con ☕ y una M50 Mark II · Licencia [MIT](LICENSE) · No afiliado a Canon

</div>
