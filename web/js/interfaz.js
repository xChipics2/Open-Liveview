// Guia Aurea - interfaz: controles, eventos, sondeo del servidor y arranque. Se carga al final.
// ---------- interfaz ----------
function dibujar() {
  const ov = $("ov");
  ov.setAttribute("viewBox", `0 0 ${W} ${H}`);
  ov.innerHTML = S.visible ? guiasSVG(W, H, S) : "";   // la plantilla se mantiene tambien con zoom (como el telefono)
  $("sPeak").classList.toggle("on", S.peak); $("subPeak").classList.toggle("oculto", !S.peak);
  $("sZebra").classList.toggle("on", S.zebra); $("subZebra").classList.toggle("oculto", !S.zebra);
  $("sFalse").classList.toggle("on", S.falso); $("subFalse").classList.toggle("oculto", !S.falso);
  $("sLut").classList.toggle("on", S.lutOn && lutTam > 1);
  $("peakSens").value = S.peakSens; $("oPeak").textContent = S.peakSens;
  $("zebraThr").value = S.zebraThr; $("oZebra").textContent = S.zebraThr + "%";
  $("lutMix").value = S.lutMix; $("oLut").textContent = S.lutMix + "%";
  document.querySelectorAll("#peakColors .sw").forEach(b => b.classList.toggle("on", b.dataset.p === S.peakColor));
  document.querySelectorAll("#medidores .chip").forEach((b, i) => b.classList.toggle("on", i === S.medidor));
  document.querySelectorAll(".tpl").forEach((b, i) => b.classList.toggle("on", i === S.plantilla));
  document.querySelectorAll("#orient button").forEach((b, i) => b.classList.toggle("on", i === S.orient));
  document.querySelectorAll("#props .chip").forEach((b, i) => b.classList.toggle("on", i === S.prop));
  document.querySelectorAll("#colors .sw").forEach(b => b.classList.toggle("on", b.dataset.c === S.color));
  $("sGuias").classList.toggle("on", S.visible);
  $("grosor").value = S.grosor; $("oGrosor").textContent = S.grosor;
  $("opac").value = S.opac; $("oOpac").textContent = S.opac + "%";
  if (typeof pintarHerramientas === "function") pintarHerramientas();
  guardar();
}
function cambio(datos) { Object.assign(S, datos); dibujar(); enviarGuias(); }
let tGuias;
function enviarGuias() { clearTimeout(tGuias); tGuias = setTimeout(() => api("/api/guias", { plantilla: S.plantilla, orient: S.orient, prop: S.prop, grosor: Math.round(S.grosor) }), 150); }

function construir() {
  const tpls = $("tpls");
  PLANTILLAS.forEach(([nombre], i) => {
    const b = document.createElement("button"); b.className = "tpl"; b.title = `${i + 1}. ${nombre}`;
    b.innerHTML = `<svg viewBox="0 0 300 200" preserveAspectRatio="none"><rect width="300" height="200" fill="#16181c"/>${guiasSVG(300, 200, { ...S, plantilla: i, prop: 0, opac: 100 }, { grosor: 1.2 })}</svg><span>${i + 1} · ${nombre}</span>`;
    b.onclick = () => cambio({ plantilla: i, visible: true }); tpls.appendChild(b);
  });
  const or = $("orient");
  for (let i = 0; i < 4; i++) {
    const b = document.createElement("button"); b.title = "Orientación " + (i + 1);
    b.innerHTML = `<svg viewBox="0 0 162 100" preserveAspectRatio="none"><rect x="1" y="1" width="160" height="98" fill="none" stroke="#555" stroke-width="2"/>${guiasSVG(162, 100, { ...S, plantilla: 1, orient: i, prop: 0, opac: 100, color: "oro" }, { grosor: 1.6 })}</svg>`;
    b.onclick = () => cambio({ orient: i }); or.appendChild(b);
  }
  const pr = $("props");
  PROPS.forEach(([n], i) => { const b = document.createElement("button"); b.className = "chip"; b.textContent = n; b.onclick = () => cambio({ prop: i }); pr.appendChild(b); });
  const co = $("colors");
  Object.entries(COLORES).forEach(([k, v]) => { const b = document.createElement("button"); b.className = "sw"; b.dataset.c = k; b.title = k; b.style.background = v; b.onclick = () => cambio({ color: k }); co.appendChild(b); });
  $("grosor").oninput = e => cambio({ grosor: +e.target.value });
  $("opac").oninput = e => cambio({ opac: +e.target.value });
  $("sGuias").onclick = () => cambio({ visible: !S.visible });
  document.querySelectorAll(".seg button").forEach(b => b.onclick = () => ponerVirtual(+b.dataset.v));
  $("bAF").onclick = enfocar; $("bFoto").onclick = disparar; $("bFull").onclick = pantallaCompleta;
  $("bCarpeta").onclick = () => api("/api/abrir_carpeta", {});
}

function ajustarEscenario() {
  const m = $("lienzo"), st = $("stage"), aw = m.clientWidth, ah = m.clientHeight;
  let w = aw, h = aw * H / W; if (h > ah) { h = ah; w = ah * W / H; }
  st.style.width = Math.floor(w) + "px"; st.style.height = Math.floor(h) + "px";
}

async function api(ruta, datos) {
  try {
    const r = await fetch(ruta, datos === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) });
    return await r.json();
  } catch (e) { return null; }
}
function toast(texto, tipo = "") {
  const t = document.createElement("div"); t.className = "toast " + tipo; t.textContent = texto; $("toasts").appendChild(t);
  setTimeout(() => t.remove(), 3500);
}
function enfocar() { if (ocupado) return; ocupado = true; actualizarBotones(); api("/api/enfocar", {}); mostrarFoco(0.5, 0.5); }
// tocar para enfocar: (x, y) en la imagen real; (sx, sy) donde se dibuja el cuadro en pantalla
// lo que puede hacer la camara conectada (lo informa el servidor): se oculta lo que no tenga
let CAPS = {};
function aplicarCapacidades(c) {
  if (!c || JSON.stringify(c) === JSON.stringify(CAPS)) return;
  CAPS = c;
  $("bAF").style.display = c.af === null ? "none" : "";
  $("sSensor").closest(".toggle").style.display = c.zoom_sensor === false ? "none" : "";
  $("bApilado").closest(".tarjeta").style.display = c.foco_manual === null ? "none" : "";
  if (c.zoom_sensor === false && S.zoom >= 5) aplicarZoom();
}
function enfocarEn(x, y, sx, sy) {
  if (CAPS.tocar_af === false) { if (CAPS.af) enfocar(); return; }   // sin punto de AF movible: enfocar donde este
  if (ocupado) return;
  ocupado = true; actualizarBotones();
  api("/api/enfocar", { x, y });
  mostrarFoco(sx, sy);
}
let tFoco;
function mostrarFoco(sx, sy) {
  const f = $("foco");
  f.className = "foco"; void f.offsetWidth;
  f.style.left = (sx * 100) + "%"; f.style.top = (sy * 100) + "%";
  f.className = "foco buscando";
  clearTimeout(tFoco); tFoco = setTimeout(() => { if (f.classList.contains("buscando")) f.className = "foco fallo"; }, 6000);
}
function focoTermino(ok) { const f = $("foco"); if (f.classList.contains("buscando")) f.className = "foco " + (ok ? "listo" : "fallo"); }
function disparar() {
  if (ocupado) return; ocupado = true; actualizarBotones(); api("/api/disparar", {});
  const f = $("flash"); f.style.transition = "none"; f.style.opacity = ".6"; requestAnimationFrame(() => { f.style.transition = "opacity .4s"; f.style.opacity = "0"; });
}
function ponerVirtual(v) { virtualModo = v; api("/api/virtual", { modo: v }); marcarVirtual(); if (v) toast(v === 1 ? "Cámara virtual: imagen limpia" : "Cámara virtual: con guías", "ok"); }
function marcarVirtual() { document.querySelectorAll(".seg button").forEach(b => b.classList.toggle("on", +b.dataset.v === virtualModo)); }
function actualizarBotones() { $("bAF").disabled = ocupado; $("bFoto").disabled = ocupado; }
function pantallaCompleta() { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen(); }

function traducir(m) {
  if (m === "camara conectada") return ["Cámara conectada", "ok"];
  if (m === "enfoque listo") { focoTermino(true); return null; }
  if (m.startsWith("zoom nativo:")) { zoomConfirmado(parseInt(m.split(":")[1]) || 1); return null; }
  if (m.startsWith("foto guardada")) {
    const archivos = m.split(":").slice(1).join(":").split(",").map(s => s.trim()).filter(Boolean);
    abrirRevision(archivos);
    return ["✓ Foto guardada: " + archivos.join(", "), "ok"];
  }
  if (m.startsWith("foto importada:")) return ["📥 Foto del botón de la cámara importada: " + m.slice(15).trim(), "ok"];
  if (m === "foco movido") return null;
  if (m.startsWith("sd descargado:")) return ["⬇ " + m.slice(14).trim() + " descargada de la tarjeta", "ok"];
  if (m.startsWith("sd borrado:")) return null;
  if (m.startsWith("secuencia:")) { const t = m.slice(10).trim(); return [t, /error|⚠/.test(t) ? "err" : "ok"]; }
  if (m.startsWith("ajuste:")) return null;                       // la barra de exposicion ya lo muestra
  if (m === "hora sincronizada") return ["🕑 Fecha y hora de la cámara sincronizadas con el PC", "ok"];
  if (m.startsWith("conectando")) return ["🔌 Conectando la cámara…", ""];
  if (m.startsWith("actualizando el servidor")) return ["🔄 Aplicando una actualización de la app…", ""];
  if (m.startsWith("error")) { focoTermino(false); return ["⚠ " + m.replace(/^error: /, ""), "err"]; }
  if (m.startsWith("energia:")) return null;
  if (m.startsWith("autoapagado desactivado")) return ["🔋 La cámara no se apagará sola mientras la app esté abierta", "ok"];
  if (m === "enfocando" || m === "disparando") return null;
  return [m, ""];
}

let sondeoInicial = true, versionWeb = null;
async function sondear() {
  const e = await api(`/api/estado?desde=${totalMsgs}`);
  if (e) {
    $("dot").classList.toggle("on", e.conectada);
    aplicarCapacidades(e.capacidades);
    $("estado").textContent = e.conectada ? `${(CAPS.modelo || "Cámara").replace(/^Canon EOS M50m2/, "Canon EOS M50 Mark II")} · ${e.fps.toFixed(0)} fps` : "Esperando la cámara…";
    // al abrir la pagina, los mensajes viejos (fotos de antes, etc.) no se vuelven a mostrar
    const primera = sondeoInicial; sondeoInicial = false;
    for (const m of e.mensajes) {
      if (primera && !m.startsWith("zoom nativo:")) continue;
      const t = traducir(m); if (t) toast(...t);
      if (!e.conectada && (m.startsWith("error") || m.startsWith("conectando") || m.startsWith("esperando"))) {
        $("phMsg").textContent = m.replace(/^error: /, "");
      }
    }
    if (!e.conectada && $("ph").style.display === "none") { $("ph").style.display = ""; }
    totalMsgs = e.total;
    ocupado = e.ocupado; actualizarBotones();
    if (e.virtual !== virtualModo) { virtualModo = e.virtual; marcarVirtual(); }
    if (e.error_virtual) toast(e.error_virtual, "err");
    actualizarCamara(e);
    pintarProgreso(e.secuencia);
    // actualizacion en caliente: si cambiaron los archivos de la interfaz, recargar (los ajustes estan guardados)
    if (e.version_web !== undefined) {
      if (versionWeb === null) versionWeb = e.version_web;
      else if (e.version_web !== versionWeb) { guardar(); location.reload(); return; }
    }
    const clave = e.fotos.join("|");
    if (clave !== fotosPrevias) { fotosPrevias = clave; pintarFotos(e.fotos); }
  }
  setTimeout(sondear, 400);
}
function pintarFotos(lista) {
  const s = $("strip"); s.innerHTML = "";
  if (!lista.length) { s.innerHTML = '<span class="empty">Las fotos que tomes aparecerán aquí.</span>'; return; }
  for (const f of lista) {
    const ext = f.split(".").pop().toUpperCase(), d = document.createElement("div"); d.className = "thumb"; d.title = f;
    d.innerHTML = (ext === "JPG" || ext === "JPEG") ? `<img loading="lazy" src="/fotos/${encodeURIComponent(f)}">` : `<span style="color:var(--muted);font-size:12px">${ext}</span>`;
    d.innerHTML += `<span class="ext">${ext}</span>`; s.appendChild(d);
  }
}

document.addEventListener("keydown", (ev) => {
  if (ev.target.tagName === "INPUT" || ev.target.tagName === "SELECT") return;
  const k = ev.key.toLowerCase();
  // Esc cierra primero lo que este abierto (revision, atajos, rueda), luego el zoom
  if (k === "escape" && $("revision").classList.contains("on")) { cerrarRevision(); ev.preventDefault(); return; }
  if (k === "escape" && $("modalAtajos").classList.contains("on")) { abrirAtajos(false); ev.preventDefault(); return; }
  if (k === "escape" && ruedaClave) { cerrarRueda(); ev.preventDefault(); return; }
  if (k === "?") { abrirAtajos(!$("modalAtajos").classList.contains("on")); ev.preventDefault(); return; }
  if (k === "tab") { alternarLateral(); ev.preventDefault(); return; }
  if (k === "[" || k === "]") { pasoAjuste("exposurecompensation", k === "]" ? 1 : -1); ev.preventDefault(); return; }
  if (k >= "1" && k <= "9") cambio({ plantilla: +k - 1, visible: true });
  else if (k === "p") cambio({ plantilla: (S.plantilla + 1) % PLANTILLAS.length });
  else if (k === "o") cambio({ plantilla: (S.plantilla + PLANTILLAS.length - 1) % PLANTILLAS.length });
  else if (k === "r") cambio({ orient: (S.orient + 1) % 4 });
  else if (k === "a") cambio({ prop: (S.prop + 1) % PROPS.length });
  else if (k === "h") cambio({ visible: !S.visible });
  else if (k === "k") enfocar();
  else if (k === " ") { ev.preventDefault(); disparar(); }
  else if (k === "v") ponerVirtual((virtualModo + 1) % 3);
  else if (k === "f") pantallaCompleta();
  else if (k === "e") cambio({ peak: !S.peak });
  else if (k === "z") cambio({ zebra: !S.zebra });
  else if (k === "x") cambio({ falso: !S.falso });
  else if (k === "l") siguienteZoom();
  else if (k === "+" || k === "=") zoomHacia(1.25);
  else if (k === "-" || k === "_") zoomHacia(1 / 1.25);
  else if (k === "escape") { if (S.zoom > 1) { S.zoom = 1; aplicarZoom(); } else return; }
  else if (k === "m") cambio({ medidor: (S.medidor + 1) % MEDIDORES.length });
  else if (k === "u") { if (lutTam > 1) cambio({ lutOn: !S.lutOn }); else $("fLut").click(); }
  else return;
  ev.preventDefault();
});

const vivo = $("vivo");
vivo.onload = () => {
  $("ph").style.display = "none";
  if (vivo.naturalWidth && (vivo.naturalWidth !== W || vivo.naturalHeight !== H)) { W = vivo.naturalWidth; H = vivo.naturalHeight; ajustarEscenario(); dibujar(); }
};
vivo.onerror = () => { $("ph").style.display = ""; setTimeout(() => vivo.src = "/stream?" + Date.now(), 1500); };
vivo.src = "/stream";

window.addEventListener("resize", ajustarEscenario);
construir(); construirAsistentes(); construirCamara(); construirPaneles(); construirSecuencias(); construirArchivos(); ajustarEscenario(); dibujar(); enviarGuias(); sondear();
if (!new URLSearchParams(location.search).has("zoom")) S.zoom = 1;
aplicarZoom();
