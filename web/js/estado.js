// Guia Aurea - constantes, ajustes guardados (S) y utilidades comunes. Se carga primero.
const PHI = (1 + Math.sqrt(5)) / 2, INV = 1 / PHI, INV2 = 1 - INV;
const PLANTILLAS = [
  ["Áurea + espiral", ["aurea", "espiral"]],
  ["Espiral áurea", ["espiral"]],
  ["Cuadrícula phi", ["aurea"]],
  ["Tercios", ["tercios"]],
  ["Triángulos áureos", ["diagonales"]],
  ["Simetría dinámica", ["dinamica"]],
  ["Armadura armónica", ["armadura"]],
  ["Rectángulos áureos", ["rectangulos", "espiral"]],
  ["Zonas seguras", ["seguras", "centro"]],
];
const PROPS = [["Completa", null], ["3:2", 3/2], ["4:5", 4/5], ["1:1", 1], ["9:16", 9/16], ["16:9", 16/9]];
const COLORES = { oro: "#f2c14e", blanco: "#ffffff", cian: "#5ee1ff", rojo: "#ff5c5c", verde: "#7dff8a" };

const S_DEF = { plantilla: 0, orient: 0, prop: 0, grosor: 2, opac: 90, color: "oro", visible: true,
  peak: false, peakSens: 6, peakColor: "rojo", zebra: false, zebraThr: 95, falso: false,
  zoom: 1, sensor: true, zx: 0.5, zy: 0.5, medidor: 0, lutOn: false, lutMix: 100,
  revision: true, ettr: true };
const S = Object.assign({}, S_DEF, JSON.parse(localStorageGet("ga_estado") || "null") || {});
// ajustes iniciales por la direccion (para pruebas), p. ej. ?peak=1&zebra=1&medidor=4
for (const [k, v] of new URLSearchParams(location.search)) if (k in S_DEF) S[k] = typeof S_DEF[k] === "number" ? +v : typeof S_DEF[k] === "boolean" ? v === "1" : v;
let W = 960, H = 640, virtualModo = 0, ocupado = false, totalMsgs = 0, fotosPrevias = "";

function localStorageGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function guardar() { try { localStorage.setItem("ga_estado", JSON.stringify(S)); } catch (e) {} }
const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
