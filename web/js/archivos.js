// Guia Aurea - fase 3: explorador de la tarjeta SD (ver miniaturas, descargar al PC, borrar con confirmacion).

// ---------- tarjeta SD ----------
const SD = { lista: [], sel: new Set(), mostrar: 48, version: -1 };
const abiertoSD = () => $("modalSD").classList.contains("on");

async function abrirSD() {
  $("modalSD").classList.add("on");
  $("sdInfo").textContent = "· leyendo la tarjeta…";
  await api("/api/sd/listar", {});
  esperarSD(50);
}
async function esperarSD(intentos) {
  const r = await api("/api/sd");
  if (r && r.version !== SD.version) { SD.version = r.version; SD.lista = r.lista; SD.sel.clear(); pintarSD(); return; }
  if (intentos > 0 && abiertoSD()) setTimeout(() => esperarSD(intentos - 1), 400);
}
function miniatura(img, src, n = 0) {
  img.onerror = () => { if (n < 10 && abiertoSD()) setTimeout(() => miniatura(img, src, n + 1), 600 + n * 200); };
  img.src = n ? `${src}?r=${n}` : src;
}
function pintarSD() {
  const g = $("sdGrid"); g.innerHTML = "";
  $("sdInfo").textContent = `· ${SD.lista.length} archivos` + (SD.sel.size ? ` · ${SD.sel.size} seleccionados` : "");
  if (!SD.lista.length) { g.innerHTML = '<span class="empty">La tarjeta está vacía (o las fotos se guardan solo en el PC: mira «Destino de las fotos» en ⚙ Ajustes).</span>'; }
  for (const a of SD.lista.slice(0, SD.mostrar)) {
    const nombre = a.ruta.split("/").pop(), d = document.createElement("div");
    d.className = "sd-item" + (SD.sel.has(a.ruta) ? " sel" : ""); d.title = a.ruta;
    d.innerHTML = `<div class="img"><img alt="${nombre.split(".").pop()}"></div><div class="n">${nombre}</div>`;
    miniatura(d.querySelector("img"), "/sd_mini" + encodeURI(a.ruta));
    d.onclick = () => { SD.sel.has(a.ruta) ? SD.sel.delete(a.ruta) : SD.sel.add(a.ruta); d.classList.toggle("sel");
      $("sdInfo").textContent = `· ${SD.lista.length} archivos` + (SD.sel.size ? ` · ${SD.sel.size} seleccionados` : ""); };
    g.appendChild(d);
  }
  $("sdMas").style.display = SD.lista.length > SD.mostrar ? "" : "none";
}
async function descargarSD() {
  if (!SD.sel.size) return toast("Selecciona primero las fotos (clic sobre ellas)");
  const r = await api("/api/sd/descargar", { rutas: [...SD.sel] });
  if (r) toast(`⬇ Descargando ${r.n} archivos al PC…`, "ok");
}
async function borrarSD() {
  if (!SD.sel.size) return toast("Selecciona primero las fotos (clic sobre ellas)");
  if (!confirm(`¿Borrar ${SD.sel.size} archivos de la tarjeta de la cámara?\n\nNo se puede deshacer.`)) return;
  const r = await api("/api/sd/borrar", { rutas: [...SD.sel] });
  if (r) { toast(`🗑 ${r.n} archivos borrados de la tarjeta`, "ok"); SD.version = -1; esperarSD(5); }
}

// ---------- webcam virtual con nombre propio (Windows) ----------
async function estadoWebcam(repetir = 0) {
  const r = await api("/api/webcam"); if (!r) return;
  $("secWebcam").style.display = r.disponible ? "" : "none";
  if (!r.disponible) return;
  $("webcamInfo").innerHTML = r.instalada
    ? "✓ Zoom, Meet, Discord y OBS ven la webcam <b>Open Liveview</b>. Actívala con los botones «Cámara virtual»."
    : "Instálala una vez para que Zoom, Meet, Discord y OBS vean la webcam <b>Open Liveview</b>. Windows pedirá permiso de administrador.";
  $("bWebcamInst").style.display = r.instalada ? "none" : ""; $("bWebcamDesinst").style.display = r.instalada ? "" : "none";
  if (repetir > 0) setTimeout(() => estadoWebcam(repetir - 1), 2000);
}
async function accionWebcam(accion) {
  const r = await api("/api/webcam", { accion });
  if (!r || !r.ok) return toast("⚠ Cancelado: hace falta aceptar el permiso de administrador", "err");
  toast(accion === "instalar" ? "📹 Instalando la webcam Open Liveview…" : "Desinstalando la webcam…", "ok");
  estadoWebcam(10);
}

function construirArchivos() {
  $("bWebcamInst").onclick = () => accionWebcam("instalar");
  $("bWebcamDesinst").onclick = () => { if (confirm("¿Desinstalar la webcam Open Liveview?")) accionWebcam("desinstalar"); };
  estadoWebcam();
  $("bTarjeta").onclick = abrirSD;
  $("sdCerrar").onclick = () => $("modalSD").classList.remove("on");
  $("modalSD").onclick = ev => { if (ev.target.id === "modalSD") $("modalSD").classList.remove("on"); };
  $("sdActualizar").onclick = abrirSD;
  $("sdTodo").onclick = () => { const todos = SD.sel.size < Math.min(SD.lista.length, SD.mostrar);
    SD.sel = new Set(todos ? SD.lista.slice(0, SD.mostrar).map(a => a.ruta) : []); pintarSD(); };
  $("sdMas").onclick = () => { SD.mostrar += 48; pintarSD(); };
  $("sdDescargar").onclick = descargarSD; $("sdBorrar").onclick = borrarSD;
  document.addEventListener("keydown", ev => {
    if (ev.target.tagName === "INPUT" || ev.target.tagName === "SELECT") return;
    if (ev.key === "Escape" && abiertoSD()) { $("modalSD").classList.remove("on"); ev.stopPropagation(); return; }
    if (ev.key.toLowerCase() === "t" && !ev.ctrlKey && !ev.metaKey) { abiertoSD() ? $("modalSD").classList.remove("on") : abrirSD(); }
  }, true);
}
