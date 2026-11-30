// Guia Aurea - fase 2: pestanas del panel lateral, botones flotantes sobre la imagen, ocultar panel y ventana de atajos.

const PANELES = ["camara", "composicion", "asistentes", "secuencias", "ajustes"];
let panelActual = localStorageGet("ga_panel") || "composicion";

function mostrarPanel(nombre) {
  if (!PANELES.includes(nombre)) nombre = "composicion";
  panelActual = nombre;
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("on", b.dataset.tab === nombre));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("on", p.dataset.panel === nombre));
  try { localStorage.setItem("ga_panel", nombre); } catch (e) {}
}

function alternarLateral(forzar) {
  const app = $("app"), ocultar = forzar === undefined ? !app.classList.contains("sin-lateral") : forzar;
  app.classList.toggle("sin-lateral", ocultar);
  try { localStorage.setItem("ga_sin_lateral", ocultar ? "1" : "0"); } catch (e) {}
  setTimeout(ajustarEscenario, 0);
}

// botones flotantes: reflejan el estado y lo cambian con un clic
function pintarHerramientas() {
  document.querySelectorAll("#herramientas button").forEach(b => {
    const k = b.dataset.h;
    b.classList.toggle("on", k === "medidor" ? S.medidor > 0 : !!S[k]);
  });
}

function abrirAtajos(abrir = true) { $("modalAtajos").classList.toggle("on", abrir); }

function construirPaneles() {
  document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => mostrarPanel(b.dataset.tab));
  document.querySelectorAll("#herramientas button").forEach(b => b.onclick = (ev) => {
    ev.stopPropagation();                 // que el clic no enfoque la camara
    const k = b.dataset.h;
    if (k === "medidor") cambio({ medidor: S.medidor ? 0 : 1 });
    else cambio({ [k]: !S[k] });
  });
  $("herramientas").addEventListener("contextmenu", ev => ev.stopPropagation());
  $("herramientas").addEventListener("wheel", ev => ev.stopPropagation());
  $("bLateral").onclick = () => alternarLateral();
  $("bAtajos").onclick = () => abrirAtajos(true);
  $("bAtajos2").onclick = () => abrirAtajos(true);
  $("cerrarAtajos").onclick = () => abrirAtajos(false);
  $("modalAtajos").onclick = (ev) => { if (ev.target.id === "modalAtajos") abrirAtajos(false); };
  mostrarPanel(panelActual);
  if (localStorageGet("ga_sin_lateral") === "1") alternarLateral(true);
}
