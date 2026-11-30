// Open Liveview - idioma de la interfaz (es / en).
// La interfaz se escribe en espanol; en ingles, este archivo traduce al vuelo cada texto que aparece en la pagina
// (textos, title, placeholder), incluidos los que se agregan despues (avisos, listas, estados). Se carga primero.

const IDIOMA = (() => {
  try { const g = localStorage.getItem("ga_idioma"); if (g === "es" || g === "en") return g; } catch (e) {}
  return (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en";
})();

// textos exactos (sin espacios al borde)
const EN = {
  "Guía Áurea": "Open Liveview", "Cámara": "Camera", "Composición": "Composition", "Asistentes": "Assists",
  "Secuencias": "Sequences", "Ajustes": "Settings", "Ayuda": "Help", "Foto": "Photo", "● Foto": "● Photo",
  "◎ Enfocar": "◎ Focus", "Espacio": "Space", "Cámara virtual": "Virtual camera", "Apagada": "Off", "Limpia": "Clean",
  "Con guías": "With guides", "📁 Abrir carpeta": "📁 Open folder", "Las fotos que tomes aparecerán aquí.": "Photos you take will appear here.",
  "Esperando la imagen de la cámara…": "Waiting for the camera image…", "Esperando la cámara…": "Waiting for the camera…",
  "Enciéndela en modo P y espera unos segundos.": "Turn it on in P mode and wait a few seconds.",
  "Conectando con la cámara…": "Connecting to the camera…",
  // pestana Camara
  "Enfoque": "Focus", "Método AF": "AF method", "Modo AF": "AF mode", "Medición y color": "Metering & color",
  "Medición": "Metering", "Estilo de imagen": "Picture style", "Disparo": "Shooting", "Avance": "Drive",
  "Bracketing (AEB)": "Bracketing (AEB)", "Formato": "Format", "Guardar fotos en": "Save photos to", "Preajustes": "Presets",
  "＋ Guardar ajustes actuales": "＋ Save current settings", "💾 Explorar la tarjeta SD": "💾 Browse the SD card",
  "Guarda la exposición, las guías y los asistentes actuales para volver a ellos con un clic.": "Saves the current exposure, guides and assists so you can return to them in one click.",
  "Velocidad": "Shutter", "Apertura": "Aperture", "Compensación": "Exp. comp.", "Balance": "White bal.", "ISO": "ISO",
  "Temperatura (K)": "Temperature (K)", "Batería": "Battery", "Fotos restantes": "Shots left", "Lente": "Lens",
  "Modo del dial de la cámara": "Camera mode dial", "Autor": "Author", "Autor de las fotos": "Photo author",
  "Tu nombre": "Your name", "© 2026 Tu nombre": "© 2026 Your name", "Copyright": "Copyright",
  "🕑 Sincronizar fecha y hora con el PC": "🕑 Sync date & time with the PC", "Guardar en la cámara": "Save to camera", "Guardar en": "Save to",
  "Al disparar": "When shooting", "Revisión rápida de la foto": "Quick photo review",
  "Sugerencia de exposición (ETTR)": "Exposure hint (ETTR)",
  "Sugerencia de exposición (ETTR): clic para aplicarla": "Exposure hint (ETTR): click to apply",
  "Clic para elegir · rueda del ratón para cambiar": "Click to choose · mouse wheel to change",
  // valores de la camara (camara.js los muestra en espanol)
  "Auto (blanco)": "Auto (white)", "Luz de día": "Daylight", "Sombra": "Shade", "Nublado": "Cloudy", "Tungsteno": "Tungsten",
  "Fluorescente": "Fluorescent", "Personalizado": "Custom", "Solo PC": "PC only", "PC y tarjeta SD": "PC and SD card",
  "Cara + seguimiento": "Face + tracking", "Punto": "Spot AF", "1 punto": "1 point", "Zona": "Zone",
  "One Shot (una vez)": "One Shot", "Servo (continuo)": "Servo (continuous)", "Evaluativa": "Evaluative", "Parcial": "Partial",
  "Puntual": "Spot", "Ponderada al centro": "Center-weighted", "Estándar": "Standard", "Retrato": "Portrait",
  "Paisaje": "Landscape", "Detalle fino": "Fine detail", "Neutro": "Neutral", "Fiel": "Faithful", "Monocromo": "Monochrome",
  "Foto a foto": "Single shot", "Ráfaga rápida": "High-speed burst", "Ráfaga lenta": "Low-speed burst",
  "Temporizador 10 s": "10 s timer", "Temporizador 2 s": "2 s timer", "Temporizador + ráfaga": "Timer + burst",
  "Apagado": "Off", "Pers.": "Cust.",
  // composicion
  "Plantilla": "Template", "Mostrar guías": "Show guides", "Orientación de la espiral": "Spiral orientation",
  "Proporción": "Aspect ratio", "Completa": "Full", "Estilo de las guías": "Guide style", "Grosor": "Thickness",
  "Opacidad": "Opacity", "Color": "Color", "Áurea + espiral": "Golden ratio + spiral", "Espiral áurea": "Golden spiral",
  "Cuadrícula phi": "Phi grid", "Tercios": "Rule of thirds", "Triángulos áureos": "Golden triangles",
  "Simetría dinámica": "Dynamic symmetry", "Armadura armónica": "Harmonic armature", "Rectángulos áureos": "Golden rectangles",
  "Zonas seguras": "Safe zones",
  // asistentes
  "Enfoque y exposición": "Focus & exposure", "Focus peaking": "Focus peaking", "Sensib.": "Sensitivity",
  "Zebras": "Zebras", "Umbral": "Threshold", "Falso color": "False color", "Medidores": "Scopes", "Ninguno": "None",
  "Ninguna": "None", "Histograma": "Histogram", "Forma de onda": "Waveform", "Vectorscopio": "Vectorscope", "Todos": "All",
  "LUT de monitoreo": "Monitoring LUT", "Cargar .cube": "Load .cube", "Intensidad": "Strength", "LUT": "LUT",
  "Zoom": "Zoom", "Zoom del sensor (nítido desde 5×)": "Sensor zoom (sharp from 5×)",
  "Negro": "Black", "Piel": "Skin", "Quemado": "Clipped", "Gris 18%": "18% gray",
  "Negro recortado · Sombras · Gris 18% · Piel · Casi quemado · Quemado": "Crushed black · Shadows · 18% gray · Skin · Near clipping · Clipped",
  // secuencias
  "⏱ Intervalómetro y timelapse": "⏱ Intervalometer & timelapse", "Cada": "Every", "segundos": "seconds", "Fotos": "Photos",
  "Crear video al terminar": "Make a video at the end", "Cuadros por segundo": "Frames per second",
  "Deflicker (parpadeo)": "Deflicker", "▶ Iniciar intervalómetro": "▶ Start intervalometer",
  "◐ Bracketing HDR": "◐ HDR bracketing", "Paso entre fotos": "Step between shots",
  "Fusionar en una foto HDR": "Merge into one HDR photo", "▶ Iniciar bracketing": "▶ Start bracketing",
  "Usa la compensación (o la velocidad en modo M). Para fusionar hace falta JPG: formato": "Uses exposure compensation (or shutter speed in M). Merging needs JPG: format",
  "◎ Apilado de enfoque": "◎ Focus stacking", "1. Lleva el foco al punto": "1. Move focus to the",
  "más cercano": "nearest", "Pasos": "Steps", "entre fotos": "between shots", "Tamaño del paso": "Step size",
  "Fino (macro)": "Fine (macro)", "Medio": "Medium", "Grueso": "Coarse", "Fusionar en una foto nítida": "Merge into one sharp photo",
  "2. La app aleja el foco entre foto y foto. Lente en": "2. The app moves focus farther between shots. Lens in",
  ", cámara quieta (trípode). Fusionar necesita JPG.": ", camera still (tripod). Merging needs JPG.",
  "▶ Iniciar apilado": "▶ Start stacking", "📥 Las fotos que tomes con el": "📥 Photos you take with the",
  "botón de la cámara": "camera's shutter button", "también se descargan solas.": "are downloaded automatically too.",
  "Cada secuencia se guarda en su propia carpeta dentro de": "Each sequence is saved in its own folder inside",
  "Imágenes\\GuiaAurea": "Pictures\\GuiaAurea", "■ Detener": "■ Stop", "⏱ Intervalómetro": "⏱ Intervalometer",
  "Intervalómetro en marcha": "Intervalometer running", "Bracketing en marcha": "Bracketing running",
  "Apilado en marcha": "Focus stacking running", "Creando el video timelapse…": "Creating the timelapse video…",
  "Fusionando el enfoque…": "Merging focus…", "Fusionando las exposiciones…": "Merging exposures…",
  "Deteniendo la secuencia…": "Stopping the sequence…", "No se pudo iniciar la secuencia": "Could not start the sequence",
  // revision y tarjeta
  "🗑 Descartar": "🗑 Discard", "✓ Conservar": "✓ Keep", "Foto descartada": "Photo discarded",
  "💾 Tarjeta SD": "💾 SD card", "⟳ Actualizar": "⟳ Refresh", "Seleccionar todo": "Select all", "⬇ Descargar": "⬇ Download",
  "🗑 Borrar": "🗑 Delete", "Ver más": "Show more", "· leyendo la tarjeta…": "· reading the card…",
  "Selecciona primero las fotos (clic sobre ellas)": "Select photos first (click on them)",
  // atajos
  "Atajos de teclado": "Keyboard shortcuts", "Atajos de teclado (?)": "Keyboard shortcuts (?)",
  "⌨ Ver atajos de teclado": "⌨ Show keyboard shortcuts", "Esta ayuda": "This help", "Tomar foto": "Take photo",
  "Autoenfoque": "Autofocus", "Enfocar (punto actual)": "Focus (current point)", "Enfocar en ese punto": "Focus on that point",
  "Clic": "Click", "Clic der.": "Right-click", "Centrar el zoom ahí": "Center zoom there", "Rueda": "Wheel",
  "Zoom hacia el cursor": "Zoom toward cursor", "Acercar / alejar": "Zoom in / out", "L · rueda": "L · wheel",
  "Zoom rápido 2× → 5× → 10×": "Quick zoom 2× → 5× → 10×", "Quitar el zoom / cerrar": "Reset zoom / close",
  "Mostrar / ocultar guías": "Show / hide guides", "Plantilla siguiente / anterior": "Next / previous template",
  "Girar espiral": "Rotate spiral", "Compensación −⅓ / +⅓": "Exposure comp. −⅓ / +⅓", "Pantalla completa": "Fullscreen",
  "Pantalla completa (F)": "Fullscreen (F)", "Mostrar / ocultar panel": "Show / hide panel",
  "Mostrar u ocultar el panel (Tab)": "Show or hide the panel (Tab)", "Guías (H)": "Guides (H)",
  "Focus peaking (E)": "Focus peaking (E)", "Zebras (Z)": "Zebras (Z)", "Falso color (X)": "False color (X)",
  "Medidores (M)": "Scopes (M)", "Cámara virtual (Zoom, Meet, Discord, OBS…)": "Virtual camera (Zoom, Meet, Discord, OBS…)",
  "Webcam virtual": "Virtual webcam", "📹 Instalar": "📹 Install", "Desinstalar": "Uninstall",
  "✓ Zoom, Meet, Discord y OBS ven la webcam": "✓ Zoom, Meet, Discord and OBS see the", "Open Liveview": "Open Liveview",
  ". Actívala con los botones «Cámara virtual».": " webcam. Turn it on with the “Virtual camera” buttons.",
  "Instálala una vez para que Zoom, Meet, Discord y OBS vean la webcam": "Install it once so Zoom, Meet, Discord and OBS see the",
  ". Windows pedirá permiso de administrador.": " webcam. Windows will ask for administrator permission.",
  "⚠ Cancelado: hace falta aceptar el permiso de administrador": "⚠ Cancelled: administrator permission is required",
  "📹 Instalando la webcam Open Liveview…": "📹 Installing the Open Liveview webcam…", "Desinstalando la webcam…": "Uninstalling the webcam…",
  "¿Desinstalar la webcam Open Liveview?": "Uninstall the Open Liveview webcam?",
  // avisos
  "Cámara conectada": "Camera connected", "🔌 Conectando la cámara…": "🔌 Connecting the camera…",
  "🔄 Aplicando una actualización de la app…": "🔄 Applying an app update…",
  "🔋 La cámara no se apagará sola mientras la app esté abierta": "🔋 The camera won't power off while the app is open",
  "🕑 Fecha y hora de la cámara sincronizadas con el PC": "🕑 Camera date & time synced with the PC",
  "Cámara virtual: imagen limpia": "Virtual camera: clean image", "Cámara virtual: con guías": "Virtual camera: with guides",
  "Autor y copyright guardados en la cámara": "Author and copyright saved to the camera",
  "Ese archivo no es una LUT 3D .cube válida": "That file isn't a valid 3D .cube LUT",
  "Tu sistema no soporta WebGL2: los asistentes no estarán disponibles": "Your system doesn't support WebGL2: assists won't be available",
  "La exposición aprovecha bien el rango sin quemar luces": "Exposure uses the range well without clipping highlights",
  "Puedes exponer más sin quemar luces (menos ruido). Clic para aplicar.": "You can expose more without clipping (less noise). Click to apply.",
  "Hay luces quemadas. Clic para bajar la exposición.": "Highlights are clipped. Click to lower exposure.",
  "Nombre del preajuste (p. ej. Retrato, Producto, Noche):": "Preset name (e.g. Portrait, Product, Night):",
  // fragmentos con <b> (pestana Camara y revision)
  "Modo": "Mode", ": la cámara elige apertura y velocidad. Desde aquí controlas ISO, compensación y balance. Gira el dial a":
    ": the camera picks aperture and shutter. From here you control ISO, exposure comp. and white balance. Turn the dial to",
  "para controlar más.": "for more control.", "o": "or",
  ": tú eliges la apertura y la cámara la velocidad.": ": you pick the aperture, the camera picks the shutter.",
  ": tú eliges la velocidad y la cámara la apertura.": ": you pick the shutter, the camera picks the aperture.",
  ": controlas apertura, velocidad e ISO. La compensación solo afecta si el ISO está en Auto.":
    ": you control aperture, shutter and ISO. Exposure comp. only applies with Auto ISO.",
  "Modo del dial:": "Dial mode:", ". El modo se cambia girando el dial de la cámara.": ". Change the mode by turning the camera's dial.",
  "La foto se guardó en RAW (.CR3) y no se puede previsualizar aquí.": "The photo was saved as RAW (.CR3) and can't be previewed here.",
  "Para ver la revisión, en la pestaña": "To see the review, in the", "elige formato": "tab choose format",
  "Durará": "Duration:", "· video de": "· video of",
};

// trozos que pueden aparecer dentro de textos que cambian (numeros, nombres de archivo, errores del servidor)
const EN_TROZOS = [
  [/^la camara (\S+) no esta compartida con WSL\. Ejecuta install\.bat otra vez \(o como administrador: (.*)\)$/, "camera $1 isn't shared with WSL. Run install.bat again (or as administrator: $2)"],
  [/esta camara no permite enfocar a distancia/, "this camera doesn't support remote autofocus"], [/esta camara no permite mover el foco por USB/, "this camera can't drive focus over USB"],
  [/^No pude abrir la camara virtual: /, "Couldn't open the virtual camera: "], [/instala Unity Capture u OBS/, "install Unity Capture or OBS"],
  [/^(\d+)( ·|\.) (Áurea \+ espiral|Espiral áurea|Cuadrícula phi|Tercios|Triángulos áureos|Simetría dinámica|Armadura armónica|Rectángulos áureos|Zonas seguras)$/,
    (m, n, sep, nombre) => n + sep + " " + EN[nombre]],
  [/(\d+) fotos$/, "$1 shots"], [/^Modo (\S+)$/, "Mode $1"],
  [/^· (\d+) archivos/, "· $1 files"], [/ · (\d+) seleccionados/, " · $1 selected"],
  [/Esc para salir/, "Esc to exit"], [/^LUT cargada: /, "LUT loaded: "], [/^Orientación (\d)/, "Orientation $1"],
  [/· próxima en (\d+) s/, "· next in $1 s"], [/^Foto (\d+) de (\d+)/, "Photo $1 of $2"],
  [/^(Intervalómetro|Bracketing|Apilado) (terminado|detenido)?:? ?(\d+) fotos/, (m, a, b, n) =>
    ({ "Intervalómetro": "Intervalometer", "Bracketing": "Bracketing", "Apilado": "Focus stacking" })[a] + " finished: " + n + " photos"],
  [/ · fusión /, " · merged "], [/^Preajuste "(.*)" aplicado/, 'Preset "$1" applied'], [/\((\d+) ajustes de cámara\)/, "($1 camera settings)"],
  [/^La cámara elige este valor en modo (\S+)\. Gira el dial a (Av|Tv) o M para controlarlo\./, "The camera sets this value in $1 mode. Turn the dial to $2 or M to control it."],
  [/^¿Borrar (\d+) archivos de la tarjeta de la cámara\?/, "Delete $1 files from the camera's card?"],
  [/^¿Borrar del PC (estos archivos|esta foto)\?/, (m, a) => "Delete " + (a === "esta foto" ? "this photo" : "these files") + " from the PC?"],
  [/^¿Borrar el preajuste "(.*)"\?/, 'Delete preset "$1"?'], [/No se puede deshacer\./, "This can't be undone."],
  [/^📥 Foto del botón de la cámara importada: /, "📥 Imported photo from the camera button: "],
  [/^✓ Foto guardada: /, "✓ Photo saved: "], [/^⬇ (.*) descargada de la tarjeta$/, "⬇ $1 downloaded from the card"],
  [/^⬇ Descargando (\d+) archivos al PC…/, "⬇ Downloading $1 files to the PC…"], [/^🗑 (\d+) archivos borrados de la tarjeta/, "🗑 $1 files deleted from the card"],
  [/· (\d+) fps$/, "· $1 fps"],
  [/la camara no responde\. Apagala y enciendela\./, "the camera isn't responding. Turn it off and on."],
  [/no veo la camara por USB\. Enciendela y revisa el cable\./, "can't see the camera over USB. Turn it on and check the cable."],
  [/no pude pasar la camara a Linux\.?/, "couldn't pass the camera to Linux."],
  [/la camara dejo de enviar imagen, reconectando\.\.\./, "the camera stopped sending images, reconnecting..."],
  [/la camara no envia imagen\. Revisa que este encendida y en modo P\./, "the camera isn't sending images. Check that it's on and in P mode."],
  [/^esperando camara/, "waiting for camera"], [/^reiniciando la conexion USB de la camara/, "resetting the camera's USB connection"],
  [/^error de camara/, "camera error"], [/la camara no acepto /, "the camera rejected "], [/no pude mover el foco/, "couldn't move focus"],
  [/Pon el lente en AF\./, "Set the lens to AF."], [/\(pon el lente en AF y la cámara en vista en vivo\)/, "(set the lens to AF and enable live view)"],
  [/la camara no permitio el zoom nativo/, "the camera refused sensor zoom"], [/no pude sincronizar la hora/, "couldn't sync the time"],
  [/valor no valido para /, "invalid value for "], [/la secuencia fallo/, "the sequence failed"],
  [/una foto del intervalometro fallo; sigo con la siguiente/, "an intervalometer shot failed; continuing with the next"],
  [/ya hay una secuencia en marcha o el tipo no existe/, "a sequence is already running or the type doesn't exist"],
  [/la cámara no permite variar la exposición en este modo/, "the camera can't vary exposure in this mode"],
  [/^intervalometro de (\d+) fotos cada (\S+) s/, "intervalometer: $1 photos every $2 s"],
  [/^bracketing de (\d+) fotos a ±(\S+) EV \((velocidad|compensacion)\)/, (m, n, ev, c) => `bracketing: ${n} photos at ±${ev} EV (${c === "velocidad" ? "shutter" : "compensation"})`],
  [/^apilado de enfoque de (\d+) fotos \((\d+) pasos de tamaño (\d) entre fotos\)/, "focus stacking: $1 photos ($2 steps of size $3 between shots)"],
  [/^tarjeta SD: no existe /, "SD card: not found "],
];

function tx(s) {
  if (IDIOMA === "es" || !s) return s;
  const limpio = s.trim();
  if (!limpio) return s;
  let r = EN[limpio];
  if (r === undefined) {
    r = limpio;
    for (const [re, rep] of EN_TROZOS) r = r.replace(re, rep);
    if (r === limpio) return s;
  }
  return s.replace(limpio, r);
}

(function () {
  if (IDIOMA === "es") return;
  document.documentElement.lang = "en";
  const ATR = ["title", "placeholder", "alt"];
  const traducirNodo = (n) => {
    if (n.nodeType === 3) {
      if (n.parentNode && /^(SCRIPT|STYLE)$/.test(n.parentNode.nodeName)) return;
      const v = tx(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v;
    } else if (n.nodeType === 1) {
      for (const a of ATR) { const v0 = n.getAttribute(a); if (v0) { const v = tx(v0); if (v !== v0) n.setAttribute(a, v); } }
      for (const c of n.childNodes) traducirNodo(c);
    }
  };
  const obs = new MutationObserver(lista => {
    for (const m of lista) {
      if (m.type === "characterData") traducirNodo(m.target);
      else if (m.type === "attributes") {
        const v0 = m.target.getAttribute(m.attributeName), v = tx(v0);
        if (v0 && v !== v0) m.target.setAttribute(m.attributeName, v);
      }
      else m.addedNodes.forEach(traducirNodo);
    }
  });
  const iniciar = () => {
    traducirNodo(document.body); document.title = tx(document.title);
    obs.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATR });
  };
  if (document.body) iniciar(); else document.addEventListener("DOMContentLoaded", iniciar);
  // dialogos del navegador
  const conf = window.confirm, prom = window.prompt;
  window.confirm = (m) => conf.call(window, tx(m));
  window.prompt = (m, d) => prom.call(window, tx(m), d);
})();

document.addEventListener("DOMContentLoaded", () => {
  const b = document.getElementById("bIdioma"); if (!b) return;
  b.textContent = IDIOMA === "es" ? "EN" : "ES";
  b.title = IDIOMA === "es" ? "Switch to English" : "Cambiar a español";
  b.onclick = () => cambiarIdioma(IDIOMA === "es" ? "en" : "es");
});

function cambiarIdioma(nuevo) {
  try { localStorage.setItem("ga_idioma", nuevo); } catch (e) {}
  if (typeof guardar === "function") guardar();
  location.reload();
}
