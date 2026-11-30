// Guia Aurea - fase 3: pestana Secuencias (intervalometro + timelapse, bracketing HDR) y barra de progreso.
// Las secuencias corren en el proceso principal (secuencias.py); aqui solo se configuran y se muestra el avance.

const SEC_DEF = { intSeg: 5, intCant: 60, intVideo: true, intFps: 30, intDefl: true, bkFotos: 3, bkPaso: 1, bkFusion: true, apFotos: 10, apPasos: 2, apTam: "1", apFusion: true };
const SEC = Object.assign({}, SEC_DEF, (() => { try { return JSON.parse(localStorage.getItem("ga_secuencias") || "{}"); } catch (e) { return {}; } })());
const guardarSec = () => { try { localStorage.setItem("ga_secuencias", JSON.stringify(SEC)); } catch (e) {} };

function duracionTxt(s) {
  if (s < 60) return `${Math.round(s)} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`;
  return `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min`;
}

function resumenIntervalo() {
  const total = SEC.intSeg * (SEC.intCant - 1), video = SEC.intCant / SEC.intFps;
  $("intResumen").innerHTML = `Durará <b>${duracionTxt(total)}</b>` + (SEC.intVideo ? ` · video de <b>${video.toFixed(1)} s</b>` : "") +
    (SEC.intSeg < 3 ? "<br>⚠ Cada foto tarda ~2-3 s en descargarse: con intervalos más cortos se disparará lo más rápido posible." : "");
}

function pintarBkFotos() {
  const c = $("bkFotos"); c.innerHTML = "";
  for (const n of [3, 5, 7]) {
    const b = document.createElement("button"); b.className = "chip" + (SEC.bkFotos === n ? " on" : ""); b.textContent = `${n} fotos`;
    b.onclick = () => { SEC.bkFotos = n; guardarSec(); pintarBkFotos(); }; c.appendChild(b);
  }
}

function pintarProgreso(s) {
  const p = $("progreso"), activo = s && s.activo;
  p.classList.toggle("on", !!activo);
  $("bIntervalo").disabled = !!activo; $("bBracketing").disabled = !!activo; $("bApilado").disabled = !!activo;
  if (!activo) return;
  $("progTitulo").textContent = ({ bracketing: "◐ Bracketing HDR", apilado: "◎ Apilado de enfoque" })[s.tipo] || "⏱ Intervalómetro";
  const prox = s.proxima > 0.2 ? ` · próxima en ${Math.ceil(s.proxima)} s` : "";
  $("progDetalle").textContent = `${s.mensaje || ""} · ${s.paso || 0}/${s.total || "?"}${prox}`;
  $("progRelleno").style.width = (100 * (s.paso || 0) / (s.total || 1)) + "%";
}

async function iniciarSecuencia(datos) {
  const r = await api("/api/secuencia", datos);
  if (!r || !r.ok) toast("⚠ " + ((r && r.error) || "No se pudo iniciar la secuencia"), "err");
}

function construirSecuencias() {
  const num = (id, k, ent) => { const el = $(id); el.value = SEC[k]; el.onchange = () => { SEC[k] = ent ? parseInt(el.value) || SEC_DEF[k] : parseFloat(el.value) || 0; guardarSec(); resumenIntervalo(); }; };
  num("intSeg", "intSeg"); num("intCant", "intCant", true); num("apFotos", "apFotos", true); num("apPasos", "apPasos", true);
  $("apTam").value = SEC.apTam; $("apTam").onchange = () => { SEC.apTam = $("apTam").value; guardarSec(); };
  document.querySelectorAll(".foco-bot button").forEach(b => b.onclick = () => {
    const [dir, tamano] = b.dataset.f.split(" "); api("/api/foco", { dir, tamano, veces: 1 });
  });
  $("bApilado").onclick = () => iniciarSecuencia({ tipo: "apilado", fotos: SEC.apFotos, pasos: SEC.apPasos, tamano: SEC.apTam, fusionar: SEC.apFusion });
  const sw = (id, k) => { $(id).classList.toggle("on", !!SEC[k]); $(id).onclick = () => { SEC[k] = !SEC[k]; $(id).classList.toggle("on", SEC[k]); guardarSec(); resumenIntervalo(); }; };
  sw("sIntVideo", "intVideo"); sw("sIntDefl", "intDefl"); sw("sBkFusion", "bkFusion"); sw("sApFusion", "apFusion");
  $("intFps").value = String(SEC.intFps); $("intFps").onchange = () => { SEC.intFps = +$("intFps").value; guardarSec(); resumenIntervalo(); };
  $("bkPaso").value = String(SEC.bkPaso); $("bkPaso").onchange = () => { SEC.bkPaso = +$("bkPaso").value; guardarSec(); };
  pintarBkFotos(); resumenIntervalo();
  $("bIntervalo").onclick = () => iniciarSecuencia({ tipo: "intervalo", intervalo: SEC.intSeg, cantidad: SEC.intCant, video: SEC.intVideo, fps: SEC.intFps, deflicker: SEC.intDefl });
  $("bBracketing").onclick = () => iniciarSecuencia({ tipo: "bracketing", fotos: SEC.bkFotos, paso: SEC.bkPaso, fusionar: SEC.bkFusion });
  $("bDetenerSec").onclick = (ev) => { ev.stopPropagation(); api("/api/secuencia/detener", {}); toast("Deteniendo la secuencia…"); };
  $("progreso").addEventListener("click", ev => ev.stopPropagation());
}
