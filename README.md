<div align="center">

# 📐 Open Liveview

🌐 **English** · [Español](README.es.md)

**Magic Lantern-style tools for the Canon EOS M50 Mark II, without touching the firmware.**

Composition guides, focus peaking, zebras, false color, hybrid zoom, full exposure control,
intervalometer, HDR bracketing, focus stacking and an SD card browser, all over USB.

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-supported-000000?logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-supported-FCC624?logo=linux&logoColor=black)
![gphoto2](https://img.shields.io/badge/libgphoto2-PTP%2FUSB-6E4C9E)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="docs/captura.png" alt="Open Liveview: live view with the golden spiral, exposure bar and Camera tab" width="900">

</div>

---

## 💸 Why?

Using your camera tethered to a computer (live view, remote control, webcam) usually means paid apps or subscriptions.
**Open Liveview is free and open source.** It is built on [libgphoto2](http://www.gphoto.org/) and runs on Windows, macOS and Linux.

> [!NOTE]
> The interface is in **English and Spanish**. Switch with the **EN / ES** button in the top bar (it follows your system language by default).

## ✨ Features

| | Feature | Details |
|---|---|---|
| 🌀 | **Composition guides** | Golden ratio, golden spiral (4 orientations), rule of thirds, diagonals, triangles, center. They stay visible while zoomed. |
| 🎯 | **Focus and exposure assists** | Focus peaking, zebras, false color, `.cube` LUTs, histogram, waveform and vectorscope (WebGL2, at 30 fps). |
| 🔍 | **Hybrid zoom 1–20×** | Digital up to 5×. From 5× it switches to the sensor's own zoom (1200×800) for critical focus. |
| 👆 | **Tap to focus** | Click the image to move the camera's AF point there and focus. |
| 🎛️ | **Exposure bar** | ISO, aperture, shutter, white balance and exposure compensation, with Halide-style wheels (mouse wheel or keyboard). It shows which settings the camera picks and which you set. |
| 📸 | **Remote shooting and review** | Save to the PC, the card or both. Instant review with histogram and 100 % zoom, ETTR hint, and presets. |
| ⏱️ | **Intervalometer → timelapse** | Builds the `.mp4` when finished, with deflicker. |
| ◐ | **HDR bracketing** | 3, 5 or 7 shots (exposure compensation, or shutter speed in M) with automatic merging. |
| ◎ | **Focus stacking** | Drives the focus motor between shots and merges the sharpest parts (macro). |
| 📥 | **Auto-import** | Photos taken with the camera's own shutter button are downloaded to the PC. |
| 💾 | **SD card browser** | Thumbnails, download to the PC, delete (with confirmation). Shortcut `T`. |
| 🎥 | **Virtual webcam** | Live view, clean or with guides, in Zoom, Meet, OBS… through *OBS Virtual Camera*. |

<details>
<summary><b>📷 More screenshots</b></summary>
<br>
<img src="docs/peaking.png" alt="Focus peaking" width="900">
</details>

> [!NOTE]
> Tested with the **Canon EOS M50 Mark II**. Other [libgphoto2-compatible cameras](http://www.gphoto.org/proj/libgphoto2/support.php)
> should show live view and shoot, but some controls (sensor zoom, AF point) are Canon-specific.

---

## 🧭 How it works

```
          ┌──────────── your computer ────────────┐
 Camera ─USB─▶ gphoto_server.py ──▶ guia_aurea_app.py ──▶ window (HTML + WebGL2)
 (PTP)        (libgphoto2)        (local server 127.0.0.1)    └──▶ virtual webcam (optional)
```

- **macOS / Linux:** `gphoto_server.py` runs directly with `python-gphoto2`.
- **Windows:** libgphoto2 isn't available on Windows, so the server runs inside **WSL (Ubuntu)** and the camera is
  passed through with **usbipd-win**. The app does this for you: it connects, retries and reconnects on its own.

---

## 🚀 Installation

You need **Python 3.12+** and the camera connected over **USB**, turned on and set to **P**, **Av**, **Tv** or **M**.

<details open>
<summary><h3>🪟 Windows 10 / 11</h3></summary>

1. **Python**: install it from [python.org](https://www.python.org/downloads/) and tick *“Add python.exe to PATH”*.

2. **WSL with Ubuntu**: in PowerShell **as administrator**:
   ```powershell
   wsl --install -d Ubuntu
   ```
   Reboot if asked, then open *Ubuntu* once to create your user.

3. **gphoto2 inside Ubuntu:**
   ```powershell
   wsl -d Ubuntu -u root -- apt update
   ```
   ```powershell
   wsl -d Ubuntu -u root -- apt install -y gphoto2 python3-gphoto2 usbutils
   ```

4. **usbipd-win**, which passes the USB camera to WSL:
   ```powershell
   winget install --exact dorssel.usbipd-win
   ```
   With the camera plugged in and on, share it **once** (PowerShell as administrator):
   ```powershell
   usbipd bind --hardware-id 04a9:32f9
   ```
   > For another camera, find its `VID:PID` with `usbipd list`.

5. **The app:**
   ```powershell
   git clone https://github.com/xChipics2/Open-Liveview.git
   ```
   ```powershell
   cd Open-Liveview; py -m pip install -r requirements.txt
   ```

6. **Run:** double-click **`Guia Aurea App.bat`** (or `py guia_aurea_app.py`).

</details>

<details>
<summary><h3>🍎 macOS</h3></summary>

1. Install [Homebrew](https://brew.sh), then:
   ```bash
   brew install python libgphoto2 pkg-config
   ```
2. The app:
   ```bash
   git clone https://github.com/xChipics2/Open-Liveview.git && cd Open-Liveview
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Run:
   ```bash
   ./guia_aurea.sh
   ```

> [!TIP]
> macOS grabs the camera on its own (the `PTPCamera` process, used by *Photos* / *Image Capture*) and locks it.
> The app closes it when connecting. If the camera still isn't detected, quit *Photos* and *Image Capture*.

</details>

<details>
<summary><h3>🐧 Linux (Ubuntu / Debian / Fedora / Arch)</h3></summary>

1. System packages:
   ```bash
   # Ubuntu / Debian
   sudo apt install python3 python3-venv python3-gphoto2 gphoto2 libgirepository1.0-dev gir1.2-webkit2-4.1
   # Fedora
   sudo dnf install python3 gphoto2 libgphoto2-devel webkit2gtk4.1 python3-gobject
   # Arch
   sudo pacman -S python gphoto2 libgphoto2 webkit2gtk-4.1 python-gobject
   ```
2. The app. `--system-site-packages` lets the venv use the system's `gphoto2` and GTK:
   ```bash
   git clone https://github.com/xChipics2/Open-Liveview.git && cd Open-Liveview
   python3 -m venv --system-site-packages .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Run:
   ```bash
   ./guia_aurea.sh
   ```

> [!TIP]
> If your desktop mounts the camera as a drive, it locks it. The app stops `gvfs-gphoto2-volume-monitor` when connecting.
> If the camera still isn't detected, unmount it from your file manager. For the **virtual webcam**, install `v4l2loopback`.

</details>

### ✅ Try it without a camera

```bash
python guia_aurea_app.py --simulada
```
Opens the full app with a **simulated camera** (a test scene with two focus planes), so you can explore the interface or develop without a camera.

---

## 📹 Virtual webcam named “Open Liveview”

The **Virtual camera** buttons (*Clean* / *With guides*) send the live view to Zoom, Meet, Discord, OBS…
The name those apps show comes from the virtual camera driver:

| System | Driver | Name shown |
|---|---|---|
| 🪟 Windows | [Unity Capture](https://github.com/schellingb/UnityCapture) (recommended) | **Open Liveview** |
| 🪟 Windows | [OBS Studio](https://obsproject.com) (fallback) | OBS Virtual Camera |
| 🍎 macOS | [OBS Studio](https://obsproject.com) | OBS Virtual Camera |
| 🐧 Linux | `v4l2loopback` | whatever you set in `card_label` |

**Windows (Unity Capture):**
1. Download the repository as ZIP from [github.com/schellingb/UnityCapture](https://github.com/schellingb/UnityCapture) and unzip it to a permanent folder (e.g. `C:\Tools\UnityCapture`). Don't move it afterwards.
2. In the `Install` folder, right-click **`InstallCustomName.bat`** → **Run as administrator**, and type the name **`Open Liveview`** exactly.
3. Restart the app. It uses *Open Liveview* automatically, and falls back to OBS if Unity Capture isn't installed.

To remove it, run `Uninstall.bat` (as administrator) from the same folder.

**Linux:**
```bash
sudo apt install v4l2loopback-dkms   # Fedora: akmod-v4l2loopback · Arch: v4l2loopback-dkms
sudo modprobe v4l2loopback devices=1 exclusive_caps=1 card_label="Open Liveview"
```

## ⌨️ Shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| `Space` | Take photo | `K` | Autofocus |
| `E` | Focus peaking | `Z` | Zebras |
| `X` | False color | `M` | Scopes |
| `H` | Show/hide guides | `T` | SD card |
| `F` | Fullscreen | `?` | All shortcuts |
| `1`–`9` | Pick a guide | `L` | Zoom 1× → 5× → 10× |
| `V` | Virtual webcam | `Tab` | Hide side panel |

---

## 💡 Tips

- **Mode dial:** P/Av/Tv/M **can't be changed over USB**. Turn the dial on the camera and the app picks it up instantly.
- **Movie mode:** over USB the camera hides the lens and disables AF. Use the photo modes.
- **Photos** are saved to `Pictures/GuiaAurea`. By default they go **only to the PC**; change this in *Cámara → Guardar fotos en*.
- **Auto power off** is disabled while the app is open and restored when you close it.
- **Live view** tops out at 30 fps, which is the camera's own USB limit.

## 🛠️ Development

```bash
python verificar.py          # ruff + JS syntax + tests (simulated camera), one-line summary
python verificar.py --rapido # skip the UI tests (Playwright)
```

Tests need `pip install pytest ruff playwright`. The UI tests use Microsoft Edge (`channel="msedge"`).

| File | Purpose |
|---|---|
| `guia_aurea_app.py` | Local HTTP server, window, reconnection, virtual webcam |
| `camara.py` | Client for the camera server (stdin/stdout protocol) |
| `gphoto_server.py` | Talks to the camera through libgphoto2: live view, AF, zoom, shooting, settings |
| `camara_simulada.py` | Same protocol, no camera needed |
| `secuencias.py`, `apilado.py` | Intervalometer, timelapse, HDR bracketing, focus stacking |
| `tarjeta_sd.py`, `fase3_rutas.py` | SD card browser |
| `web/` | User interface (HTML, CSS and dependency-free JS; assists in WebGL2) |

## 🗺️ Roadmap

- Live Composite, bulb timer, onion-skin compare, named sessions and star ratings.
- Video and streaming: record from the app, rack focus, cinema framing lines.
- Support for other gphoto2 cameras (Sony, Fujifilm, Panasonic…), showing only the controls each one allows.

---

<div align="center">

Made with ☕ and an M50 Mark II · [MIT](LICENSE) license · Not affiliated with Canon

</div>
