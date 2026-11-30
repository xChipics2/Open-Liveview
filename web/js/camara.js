// Guia Aurea - fase 2: control de la camara (barra de exposicion, ruedas, pestana Camara, preajustes, ETTR, revision).
// Los ajustes llegan del servidor (/api/ajustes); se cambian con /api/ajuste. El modo del dial NO se cambia por USB.

let AJ = {}, ajVersion = -1, CAM = {};

// ---- nombres en espanol para los valores que manda la camara ----
const TRAD = {
  "Auto": "Auto", "AWB White": "Auto (blanco)", "Daylight": "Luz de día", "Shadow": "Sombra", "Cloudy": "Nublado",
  "Tungsten": "Tungsteno", "Fluorescent": "Fluorescente", "Flash": "Flash", "Manual": "Personalizado",
  "Color Temperature": "Temperatura (K)", "Internal RAM": "Solo PC", "Memory card": "PC y tarjeta SD",
  "LiveFace": "Cara + seguimiento", "LiveSpotAF": "Punto", "Live": "1 punto", "LiveZone": "Zona",
  "One Shot": "One Shot (una vez)", "AI Servo": "Servo (continuo)", "Evaluative": "Evaluativa", "Partial": "Parcial",
  "Spot": "Puntual", "Center-weighted average": "Ponderada al centro", "Standard": "Estándar", "Portrait": "Retrato",
  "Landscape": "Paisaje", "Fine detail": "Detalle fino", "Neutral": "Neutro", "Faithful": "Fiel", "Monochrome": "Monocromo",
  "Single": "Foto a foto", "Continuous high speed": "Ráfaga rápida", "Continuous low speed": "Ráfaga lenta",
  "Timer 10 sec": "Temporizador 10 s", "Timer 2 sec": "Temporizador 2 s", "Continuous timer": "Temporizador + ráfaga",
  "off": "Apagado",
};
const tr = (v) => TRAD[v] ?? v;
const WB_CORTO = { "Auto": "AWB", "AWB White": "AWB·B", "Daylight": "☀", "Shadow": "Sombra", "Cloudy": "☁",
  "Tungsten": "💡", "Fluorescent": "Fluor.", "Flash": "⚡", "Manual": "Pers.", "Color Temperature": "K" };
const MODOS = { "P": "P", "AV": "Av", "TV": "Tv", "Manual": "M", "Bulb": "B" };

const EXPO = [
  { clave: "iso", et: "ISO", fmt: v => v === "Auto" ? "AUTO" : v },
  { clave: "aperture", et: "Apertura", fmt: v => "f/" + v },
  { clave: "shutterspeed", et: "Velocidad", fmt: v => v.includes("/") ? v : v + "″" },
  { clave: "exposurecompensation", et: "Compensación", fmt: v => (+v > 0 ? "+" : +v < 0 ? "−" : "±") + Math.abs(+v).toFixed(1) },
  { clave: "whitebalance", et: "Balance", fmt: v => v === "Color Temperature" ? ((AJ.colortemperature || {}).valor || "") + "K" : (WB_CORTO[v] || v) },
];

function ajusteBloqueado(c) { const a = AJ[c]; return !a || a.solo_lectura || (a.opciones && a.opciones.length <= 1); }
function esAuto(c) {
  const a = AJ[c]; if (!a) return true;
  if (c === "aperture" || c === "shutterspeed") return ajusteBloqueado(c);
  return a.valor === "Auto";
}

async function ponerAjuste(clave, valor) {
  if (!AJ[clave] || AJ[clave].valor === valor) return;
  AJ[clave].valor = valor;            // optimista: se ve al instante; el servidor confirma con ajustes nuevos
  pintarExpo(); pintarSelects();
  await api("/api/ajuste", { clave, valor });
}

// ---------- barra de exposicion ----------
function pintarExpo() {
  const cont = $("expoItems");
  if (!cont.children.length) {
    for (const it of EXPO) {
      const d = document.createElement("div"); d.className = "ex"; d.dataset.clave = it.clave;
      d.innerHTML = `<span class="marca"></span><span class="et">${it.et}</span><span class="va">—</span>`;
      d.onclick = () => abrirRueda(it.clave, d);
      d.onwheel = (ev) => { ev.preventDefault(); pasoAjuste(it.clave, ev.deltaY > 0 ? 1 : -1); };
      cont.appendChild(d);
    }
  }
  for (const d of cont.children) {
    const it = EXPO.find(x => x.clave === d.dataset.clave), a = AJ[it.clave];
    d.querySelector(".va").textContent = a ? it.fmt(a.valor) : "—";
    const bloq = ajusteBloqueado(it.clave), auto = esAuto(it.clave);
    d.classList.toggle("bloq", bloq); d.classList.toggle("auto", auto && it.clave !== "exposurecompensation");
    const m = d.querySelector(".marca");
    m.textContent = it.clave === "exposurecompensation" ? "" : (auto ? "A" : "M");
    m.className = "marca" + (auto ? "" : " m");
    d.title = bloq ? `La cámara elige este valor en modo ${MODOS[CAM.modo] || CAM.modo || "?"}. Gira el dial a ${it.clave === "aperture" ? "Av o M" : "Tv o M"} para controlarlo.`
      : "Clic para elegir · rueda del ratón para cambiar";
  }
  $("expoModo").textContent = MODOS[CAM.modo] || CAM.modo || "–";
}

function pasoAjuste(clave, dir) {
  const a = AJ[clave]; if (!a || !a.opciones || ajusteBloqueado(clave)) return;
  const i = a.opciones.indexOf(a.valor), j = Math.min(Math.max(i + dir, 0), a.opciones.length - 1);
  if (j !== i) ponerAjuste(clave, a.opciones[j]);
}

let ruedaClave = null;
function abrirRueda(clave, elem) {
  if (ajusteBloqueado(clave)) { toast(elem.title, ""); return; }
  if (ruedaClave === clave) { cerrarRueda(); return; }
  const a = AJ[clave], it = EXPO.find(x => x.clave === clave), r = $("rueda"), lista = $("ruedaLista");
  ruedaClave = clave;
  document.querySelectorAll(".ex").forEach(e => e.classList.toggle("abierto", e === elem));
  $("ruedaTitulo").textContent = it.et;
  lista.innerHTML = "";
  for (const op of a.opciones) {
    const b = document.createElement("button"); b.textContent = clave === "whitebalance" ? tr(op) : it.fmt(op);
    b.classList.toggle("on", op === a.valor);
    b.onclick = () => { ponerAjuste(clave, op); lista.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); };
    lista.appendChild(b);
  }
  r.classList.add("on");
  const rc = elem.getBoundingClientRect(), ancho = r.offsetWidth;
  r.style.left = Math.max(8, Math.min(window.innerWidth - ancho - 8, rc.left + rc.width / 2 - ancho / 2)) + "px";
  r.style.top = (rc.top - r.offsetHeight - 8) + "px";
  const sel = lista.querySelector(".on"); if (sel) sel.scrollIntoView({ inline: "center", block: "nearest" });
}
function cerrarRueda() { ruedaClave = null; $("rueda").classList.remove("on"); document.querySelectorAll(".ex").forEach(e => e.classList.remove("abierto")); }

// ---------- pestana Camara: listas de ajustes ----------
function pintarSelects() {
  document.querySelectorAll("select[data-aj]").forEach(sel => {
    const c = sel.dataset.aj, a = AJ[c];
    sel.disabled = !a || ajusteBloqueado(c);
    if (!a) { sel.innerHTML = "<option>—</option>"; return; }
    const firma = (a.opciones || []).join("|");
    if (sel.dataset.firma !== firma) {
      sel.innerHTML = (a.opciones || [a.valor]).map(o => `<option value="${o}">${c === "colortemperature" ? o + " K" : tr(o)}</option>`).join("");
      sel.dataset.firma = firma;
    }
    sel.value = a.valor;
  });
  const wb = (AJ.whitebalance || {}).valor;
  $("filaKelvin").style.display = wb === "Color Temperature" ? "" : "none";
  document.querySelectorAll("input[data-aj-txt]").forEach(inp => {
    const a = AJ[inp.dataset.ajTxt];
    if (a && document.activeElement !== inp && !inp.dataset.editado) inp.value = a.valor || "";
  });
}

function pintarEstadoCam() {
  const modo = MODOS[CAM.modo] || CAM.modo || "?";
  const bat = CAM.bateria || "?", bajo = /low|^1?\d%$/i.test(bat) && !/^100/.test(bat);
  $("infocam").innerHTML = CAM.modo ? `<span class="${bajo ? "alerta" : ""}">🔋 ${bat}</span><span>📷 ${CAM.disparos ?? "?"} fotos</span>` +
    `<span>Modo ${modo}</span><span class="lente">${CAM.lente || ""}</span>` : "";
  const avisos = {
    "P": "Modo <b>P</b>: la cámara elige apertura y velocidad. Desde aquí controlas ISO, compensación y balance. Gira el dial a <b>Av</b>, <b>Tv</b> o <b>M</b> para controlar más.",
    "AV": "Modo <b>Av</b>: tú eliges la apertura y la cámara la velocidad.",
    "TV": "Modo <b>Tv</b>: tú eliges la velocidad y la cámara la apertura.",
    "Manual": "Modo <b>M</b>: controlas apertura, velocidad e ISO. La compensación solo afecta si el ISO está en Auto.",
  };
  $("avisoModo").innerHTML = avisos[CAM.modo] || `Modo del dial: <b>${modo}</b>. El modo se cambia girando el dial de la cámara.`;
  $("datosCam").innerHTML = `<span>Modo</span><span>${modo}</span><span>Lente</span><span>${CAM.lente || "—"}</span>` +
    `<span>Batería</span><span>${bat}</span><span>Fotos restantes</span><span>${CAM.disparos ?? "—"}</span>` +
    `<span>Formato</span><span>${tr((AJ.imageformat || {}).valor || "—")}</span><span>Guardar en</span><span>${tr((AJ.capturetarget || {}).valor || "—")}</span>`;
  pintarExpo();
}

// llamado desde sondear() en interfaz.js
async function actualizarCamara(e) {
  if (e.camara && JSON.stringify(e.camara) !== JSON.stringify(CAM)) { CAM = e.camara; pintarEstadoCam(); }
  if (e.ajustes_version !== undefined && e.ajustes_version !== ajVersion) {
    const r = await api("/api/ajustes");
    if (r) { ajVersion = r.version; AJ = r.ajustes || {}; pintarExpo(); pintarSelects(); pintarEstadoCam(); }
  }
}

// ---------- preajustes ----------
const PRE_CAM = ["iso", "aperture", "shutterspeed", "exposurecompensation", "whitebalance", "colortemperature", "meteringmode",
  "picturestyle", "afmethod", "focusmode", "drivemode", "imageformat"];
const PRE_VISTA = ["plantilla", "orient", "prop", "visible", "peak", "zebra", "falso", "medidor", "lutOn"];
const leerPre = () => { try { return JSON.parse(localStorage.getItem("ga_preajustes") || "[]"); } catch (e) { return []; } };
const guardarPre = (l) => { try { localStorage.setItem("ga_preajustes", JSON.stringify(l)); } catch (e) {} };

function pintarPreajustes() {
  const cont = $("preajustes"), lista = leerPre(); cont.innerHTML = "";
  if (!lista.length) { cont.innerHTML = '<small>Guarda la exposición, las guías y los asistentes actuales para volver a ellos con un clic.</small>'; return; }
  lista.forEach((p, i) => {
    const d = document.createElement("div"); d.className = "pre";
    d.innerHTML = `<button class="usar">${p.nombre}</button><button class="borrar" title="Borrar">✕</button>`;
    d.querySelector(".usar").onclick = () => aplicarPre(p);
    d.querySelector(".borrar").onclick = () => { if (confirm(`¿Borrar el preajuste "${p.nombre}"?`)) { lista.splice(i, 1); guardarPre(lista); pintarPreajustes(); } };
    cont.appendChild(d);
  });
}
function nuevoPre() {
  const nombre = (prompt("Nombre del preajuste (p. ej. Retrato, Producto, Noche):") || "").trim();
  if (!nombre) return;
  const cam = {}; for (const c of PRE_CAM) if (AJ[c] && !ajusteBloqueado(c)) cam[c] = AJ[c].valor;
  const vista = {}; for (const k of PRE_VISTA) vista[k] = S[k];
  const lista = leerPre().filter(p => p.nombre !== nombre); lista.push({ nombre, cam, vista }); guardarPre(lista);
  pintarPreajustes(); toast(`Preajuste "${nombre}" guardado`, "ok");
}
async function aplicarPre(p) {
  cambio(p.vista || {});
  let n = 0;
  for (const [c, v] of Object.entries(p.cam || {})) {
    const a = AJ[c];
    if (a && !ajusteBloqueado(c) && (!a.opciones || a.opciones.includes(v)) && a.valor !== v) { await ponerAjuste(c, v); n++; await new Promise(r => setTimeout(r, 150)); }
  }
  toast(`Preajuste "${p.nombre}" aplicado${n ? ` (${n} ajustes de cámara)` : ""}`, "ok");
}

// ---------- sugerencia de exposicion (ETTR) ----------
const ettrCv = document.createElement("canvas"); ettrCv.width = 160; ettrCv.height = 107;
const ettrCtx = ettrCv.getContext("2d", { willReadFrequently: true });
let ettrSug = 0;
function calcularEttr() {
  setTimeout(calcularEttr, 600);
  const b = $("ettr"); b.classList.toggle("on", !!S.ettr);
  const img = $("vivo"); if (!S.ettr || !img.naturalWidth || S.zoom > 1.01) { b.textContent = "ETTR —"; ettrSug = 0; return; }
  ettrCtx.drawImage(img, 0, 0, ettrCv.width, ettrCv.height);
  const px = ettrCtx.getImageData(0, 0, ettrCv.width, ettrCv.height).data, h = new Uint32Array(256);
  for (let i = 0; i < px.length; i += 4) h[Math.max(px[i], px[i + 1], px[i + 2])]++;   // canal mas alto: lo que se quema primero
  const total = px.length / 4, quemado = (h[254] + h[255]) / total;
  let acc = 0, p995 = 255; for (let v = 255; v >= 0; v--) { acc += h[v]; if (acc >= total * 0.005) { p995 = v; break; } }
  if (quemado > 0.005) ettrSug = -(quemado > 0.05 ? 1 : quemado > 0.02 ? 2 / 3 : 1 / 3);
  else { const margen = Math.log2(245 / Math.max(p995, 1)); ettrSug = margen >= 0.3 ? Math.min(Math.round(margen * 3) / 3, 2) : 0; }
  b.classList.toggle("sugiere", ettrSug !== 0);
  b.textContent = ettrSug === 0 ? "ETTR ✓" : `ETTR ${ettrSug > 0 ? "+" : "−"}${Math.abs(ettrSug).toFixed(1)}`;
  b.title = ettrSug === 0 ? "La exposición aprovecha bien el rango sin quemar luces" :
    (ettrSug > 0 ? "Puedes exponer más sin quemar luces (menos ruido). Clic para aplicar." : "Hay luces quemadas. Clic para bajar la exposición.");
}
const segundos = (v) => { if (v.includes("/")) { const [a, b] = v.split("/"); return +a / +b; } return parseFloat(v); };
function aplicarEttr() {
  if (!ettrSug) return;
  const cerca = (ops, objetivo, f) => ops.reduce((m, o) => Math.abs(f(o) - objetivo) < Math.abs(f(m) - objetivo) ? o : m, ops[0]);
  if (CAM.modo === "Manual" && !ajusteBloqueado("shutterspeed")) {
    const a = AJ.shutterspeed; ponerAjuste("shutterspeed", cerca(a.opciones, Math.log2(segundos(a.valor)) + ettrSug, o => Math.log2(segundos(o))));
  } else if (AJ.exposurecompensation) {
    const a = AJ.exposurecompensation; ponerAjuste("exposurecompensation", cerca(a.opciones, +a.valor + ettrSug, o => +o));
  }
}

// ---------- revision rapida al disparar ----------
let revArchivos = [];
function abrirRevision(lista) {
  if (!S.revision) return;
  revArchivos = lista;
  const jpg = lista.find(f => /\.jpe?g$/i.test(f)), img = $("revImg"), sin = $("revSin");
  $("revNombre").textContent = lista.join("  ·  ");
  $("revImgCaja").classList.remove("cien");
  if (jpg) {
    sin.style.display = "none"; img.style.display = "";
    img.onload = () => histogramaRevision(img);
    img.src = "/fotos/" + encodeURIComponent(jpg) + "?t=" + Date.now();
  } else {
    img.style.display = "none"; sin.style.display = "block";
    sin.innerHTML = "La foto se guardó en RAW (.CR3) y no se puede previsualizar aquí.<br>Para ver la revisión, en la pestaña <b>Cámara</b> elige formato <b>RAW + L</b>.";
    $("revHist").getContext("2d").clearRect(0, 0, 256, 70);
  }
  $("revision").classList.add("on");
}
function histogramaRevision(img) {
  const c = document.createElement("canvas"); c.width = 256; c.height = Math.round(256 * img.naturalHeight / img.naturalWidth);
  const x = c.getContext("2d"); x.drawImage(img, 0, 0, c.width, c.height);
  const px = x.getImageData(0, 0, c.width, c.height).data, h = new Uint32Array(256);
  for (let i = 0; i < px.length; i += 4) h[Math.round(0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2])]++;
  const cv = $("revHist").getContext("2d"); cv.clearRect(0, 0, 256, 70); cv.fillStyle = "#e9e7e2";
  let mx = 1; for (let i = 2; i < 254; i++) mx = Math.max(mx, h[i]);
  for (let i = 0; i < 256; i++) { const v = Math.min(1, h[i] / mx) * 66; cv.fillRect(i, 70 - v, 1, v); }
}
function cerrarRevision() { $("revision").classList.remove("on"); }
async function descartarRevision() {
  if (!confirm(`¿Borrar del PC ${revArchivos.length > 1 ? "estos archivos" : "esta foto"}?\n${revArchivos.join("\n")}\n\nNo se puede deshacer.`)) return;
  await api("/api/borrar_fotos", { nombres: revArchivos });
  fotosPrevias = ""; cerrarRevision(); toast("Foto descartada", "ok");
}

function construirCamara() {
  S.revision = S.revision ?? true; S.ettr = S.ettr ?? true;
  pintarExpo(); pintarPreajustes();
  document.querySelectorAll("select[data-aj]").forEach(sel => sel.onchange = () => ponerAjuste(sel.dataset.aj, sel.value));
  document.querySelectorAll("input[data-aj-txt]").forEach(inp => inp.oninput = () => { inp.dataset.editado = "1"; });
  $("bAutor").onclick = async () => {
    for (const inp of document.querySelectorAll("input[data-aj-txt]")) {
      await api("/api/ajuste", { clave: inp.dataset.ajTxt, valor: inp.value.trim() }); delete inp.dataset.editado;
    }
    toast("Autor y copyright guardados en la cámara", "ok");
  };
  $("bHora").onclick = () => api("/api/sincronizar_hora", {});
  $("bGuardarPre").onclick = nuevoPre;
  $("ettr").onclick = aplicarEttr;
  const sw = (id, k) => { $(id).classList.toggle("on", !!S[k]); $(id).onclick = () => { S[k] = !S[k]; $(id).classList.toggle("on", S[k]); guardar(); }; };
  sw("sRevision", "revision"); sw("sEttr", "ettr");
  $("revConservar").onclick = cerrarRevision;
  $("revDescartar").onclick = descartarRevision;
  $("rev100").onclick = () => $("revImgCaja").classList.toggle("cien");
  $("revImgCaja").onclick = () => $("revImgCaja").classList.toggle("cien");
  document.addEventListener("click", (ev) => { if (ruedaClave && !ev.target.closest(".rueda") && !ev.target.closest(".ex")) cerrarRueda(); });
  calcularEttr();
}
