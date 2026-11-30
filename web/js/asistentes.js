// Guia Aurea - fase 1: asistentes en la GPU (WebGL2), LUT, medidores y zoom hibrido.
// =====================================================================
//  FASE 1: asistentes en la GPU (WebGL2) + medidores
// =====================================================================
const PEAK_COLORES = { rojo: [1, 0.15, 0.15], verde: [0.2, 1, 0.3], azul: [0.25, 0.55, 1], amarillo: [1, 0.9, 0.1], blanco: [1, 1, 1] };
const ZOOM_MAX = 20, ZOOM_RAPIDOS = [1, 2, 5, 10];
// zoom que la camara tiene aplicado de verdad (se confirma con los mensajes del servidor)
const NAT = { actual: 1, cx: 0.5, cy: 0.5, enviado: 1, ex: 0.5, ey: 0.5 };
const MEDIDORES = ["Ninguno", "Histograma", "Forma de onda", "Vectorscopio", "Todos"];
let gl = null, prog = null, texVid = null, texLut = null, lutTam = 0, uni = {};

const VS = `#version 300 es
in vec2 p; out vec2 uv;
void main() { uv = vec2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5); gl_Position = vec4(p, 0.0, 1.0); }`;
const FS = `#version 300 es
precision highp float; precision highp sampler3D;
in vec2 uv; out vec4 o;
uniform sampler2D vid; uniform sampler3D lut;
uniform vec2 texel; uniform float zoom; uniform vec2 centro;
uniform bool lutOn; uniform float lutMix, lutN;
uniform bool peakOn; uniform float peakThr; uniform vec3 peakCol;
uniform bool zebraOn; uniform float zebraThr; uniform bool falsoOn; uniform float t;
float Y(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float L(vec2 q) { return Y(texture(vid, q).rgb); }
// interpolacion bicubica Catmull-Rom (9 lecturas): mucho mas nitida que la bilineal al ampliar
vec3 cubico(vec2 q) {
  vec2 tam = 1.0 / texel, sp = q * tam, tp = floor(sp - 0.5) + 0.5, f = sp - tp;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
  vec2 w12 = w1 + w2, o12 = w2 / w12;
  vec2 a = (tp - 1.0) * texel, d = (tp + 2.0) * texel, m = (tp + o12) * texel;
  vec3 r = texture(vid, vec2(a.x, a.y)).rgb * w0.x * w0.y + texture(vid, vec2(m.x, a.y)).rgb * w12.x * w0.y
         + texture(vid, vec2(d.x, a.y)).rgb * w3.x * w0.y + texture(vid, vec2(a.x, m.y)).rgb * w0.x * w12.y
         + texture(vid, vec2(m.x, m.y)).rgb * w12.x * w12.y + texture(vid, vec2(d.x, m.y)).rgb * w3.x * w12.y
         + texture(vid, vec2(a.x, d.y)).rgb * w0.x * w3.y + texture(vid, vec2(m.x, d.y)).rgb * w12.x * w3.y
         + texture(vid, vec2(d.x, d.y)).rgb * w3.x * w3.y;
  return clamp(r, 0.0, 1.0);
}
void main() {
  vec2 q = zoom > 1.0 ? centro + (uv - 0.5) / zoom : uv;
  vec3 c0;
  if (zoom > 1.01) {
    c0 = cubico(q);
    // nitidez suave (mascara de enfoque) para compensar la ampliacion
    vec3 bl = (texture(vid, q + vec2(texel.x, 0.0)).rgb + texture(vid, q - vec2(texel.x, 0.0)).rgb
             + texture(vid, q + vec2(0.0, texel.y)).rgb + texture(vid, q - vec2(0.0, texel.y)).rgb) * 0.25;
    c0 = clamp(c0 + (c0 - bl) * clamp((zoom - 1.0) * 0.35, 0.0, 0.6), 0.0, 1.0);
  } else {
    c0 = texture(vid, q).rgb;
  }
  vec3 c = c0;
  if (lutOn && lutN > 1.0) { vec3 k = c0 * (lutN - 1.0) / lutN + 0.5 / lutN; c = mix(c0, texture(lut, k).rgb, lutMix); }
  float y = Y(c0);
  if (falsoOn) {
    float ire = y * 100.0; vec3 g = vec3(Y(c));
    c = ire < 2.5 ? vec3(0.48, 0.17, 0.84) : ire < 10.0 ? vec3(0.12, 0.36, 1.0) : (ire > 38.0 && ire < 45.0) ? vec3(0.18, 0.83, 0.36)
      : (ire > 52.0 && ire < 62.0) ? vec3(1.0, 0.48, 0.85) : (ire > 93.0 && ire < 99.0) ? vec3(1.0, 0.88, 0.29) : ire >= 99.0 ? vec3(1.0, 0.19, 0.19) : g;
  }
  if (zebraOn && y >= zebraThr) { float s = mod(gl_FragCoord.x + gl_FragCoord.y + t * 30.0, 14.0); if (s < 7.0) c = mix(c, vec3(0.0), 0.75); }
  if (peakOn) {
    vec2 d = texel / max(zoom, 1.0);
    float tl = L(q + d * vec2(-1, -1)), tc = L(q + d * vec2(0, -1)), tr = L(q + d * vec2(1, -1));
    float ml = L(q + d * vec2(-1, 0)), mr = L(q + d * vec2(1, 0));
    float bl = L(q + d * vec2(-1, 1)), bc = L(q + d * vec2(0, 1)), br = L(q + d * vec2(1, 1));
    float gx = -tl - 2.0 * ml - bl + tr + 2.0 * mr + br, gy = -tl - 2.0 * tc - tr + bl + 2.0 * bc + br;
    float m = length(vec2(gx, gy));
    if (m > peakThr) c = mix(c, peakCol, clamp((m - peakThr) * 8.0, 0.55, 1.0));
  }
  o = vec4(c, 1.0);
}`;

function iniciarGL() {
  const cv = $("gl");
  gl = cv.getContext("webgl2", { antialias: false, preserveDrawingBuffer: false });
  if (!gl) { toast("Tu sistema no soporta WebGL2: los asistentes no estarán disponibles", "err"); return; }
  const sh = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog); gl.useProgram(prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  for (const n of ["vid", "lut", "texel", "zoom", "centro", "lutOn", "lutMix", "lutN", "peakOn", "peakThr", "peakCol", "zebraOn", "zebraThr", "falsoOn", "t"]) uni[n] = gl.getUniformLocation(prog, n);
  texVid = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texVid);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.uniform1i(uni.vid, 0); gl.uniform1i(uni.lut, 1);
  texLut = gl.createTexture(); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, texLut);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_R, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_3D, k, v);
  gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB16F, 1, 1, 1, 0, gl.RGB, gl.FLOAT, new Float32Array([0, 0, 0]));
}

// ---- zoom hibrido: digital sobre la imagen normal hasta 5x; desde 5x usa el zoom del sensor (5x / 10x) ----
const clampC = (c, z) => Math.min(Math.max(c, 0.5 / z), 1 - 0.5 / z);
function nivelNativo(z) { return !S.sensor || CAPS.zoom_sensor === false ? 1 : z >= 10 ? 10 : z >= 5 ? 5 : 1; }
// centro visible (en coordenadas del cuadro completo) para el zoom actual
function centroVisible() { const z = Math.max(S.zoom, 1); return [clampC(S.zx, z), clampC(S.zy, z)]; }
// zoom digital y centro a aplicar sobre el cuadro que REALMENTE esta llegando de la camara
function zoomDigital() {
  const z = Math.max(S.zoom, 1), [cx, cy] = centroVisible(), n = NAT.actual;
  const d = Math.max(z / n, 1);
  const fx = 0.5 + (cx - NAT.cx) * n, fy = 0.5 + (cy - NAT.cy) * n;
  return { d, fx: clampC(fx, d), fy: clampC(fy, d) };
}
function glActivo() { return gl && (S.peak || S.zebra || S.falso || (S.lutOn && lutTam > 1) || zoomDigital().d > 1.001); }

function cuadroGL(ts) {
  requestAnimationFrame(cuadroGL);
  const cv = $("gl"), img = $("vivo");
  const activo = glActivo() && img.naturalWidth > 0;
  cv.style.display = activo ? "block" : "none";
  if (!activo) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr);
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  gl.viewport(0, 0, w, h);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texVid);
  try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); } catch (e) { return; }
  const zd = zoomDigital();
  gl.uniform2f(uni.texel, 1 / img.naturalWidth, 1 / img.naturalHeight);
  gl.uniform1f(uni.zoom, zd.d); gl.uniform2f(uni.centro, zd.fx, zd.fy);
  gl.uniform1i(uni.lutOn, S.lutOn && lutTam > 1); gl.uniform1f(uni.lutMix, S.lutMix / 100); gl.uniform1f(uni.lutN, lutTam);
  gl.uniform1i(uni.peakOn, S.peak); gl.uniform1f(uni.peakThr, 0.32 - S.peakSens * 0.027); gl.uniform3fv(uni.peakCol, PEAK_COLORES[S.peakColor] || PEAK_COLORES.rojo);
  gl.uniform1i(uni.zebraOn, S.zebra); gl.uniform1f(uni.zebraThr, S.zebraThr / 100);
  gl.uniform1i(uni.falsoOn, S.falso); gl.uniform1f(uni.t, (ts || 0) / 1000);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}

// ---- LUT .cube ----
function cargarLUT(texto, nombre) {
  let n = 0; const datos = [];
  for (const linea of texto.split(/\r?\n/)) {
    const l = linea.trim(); if (!l || l.startsWith("#")) continue;
    if (/^LUT_3D_SIZE/i.test(l)) { n = parseInt(l.split(/\s+/)[1]); continue; }
    if (/^[A-Za-z_]/.test(l)) continue;
    const v = l.split(/\s+/).map(Number); if (v.length >= 3 && v.every(x => !isNaN(x))) datos.push(v[0], v[1], v[2]);
  }
  if (!n || datos.length !== n * n * n * 3) { toast("Ese archivo no es una LUT 3D .cube válida", "err"); return; }
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, texLut);
  gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB16F, n, n, n, 0, gl.RGB, gl.FLOAT, new Float32Array(datos));
  lutTam = n; S.lutOn = true; $("lutName").textContent = nombre; $("lutName").title = nombre;
  try { localStorage.setItem("ga_lut", JSON.stringify({ nombre, texto })); } catch (e) {}
  toast(`LUT cargada: ${nombre} (${n}³)`, "ok"); dibujar();
}

// ---- medidores (histograma / forma de onda / vectorscopio) ----
const mc = document.createElement("canvas"); mc.width = 240; mc.height = 160;
const mctx = mc.getContext("2d", { willReadFrequently: true });
function medidores() {
  setTimeout(medidores, 110);
  const m = S.medidor, img = $("vivo");
  $("cHist").style.display = (m === 1 || m === 4) ? "block" : "none";
  $("cWave").style.display = (m === 2 || m === 4) ? "block" : "none";
  $("cVec").style.display = (m === 3 || m === 4) ? "block" : "none";
  if (!m || !img.naturalWidth) return;
  mctx.drawImage(img, 0, 0, mc.width, mc.height);
  const px = mctx.getImageData(0, 0, mc.width, mc.height).data;
  if (m === 1 || m === 4) {
    const hr = new Uint32Array(256), hg = new Uint32Array(256), hb = new Uint32Array(256);
    for (let i = 0; i < px.length; i += 4) { hr[px[i]]++; hg[px[i + 1]]++; hb[px[i + 2]]++; }
    const c = $("cHist").getContext("2d"); c.clearRect(0, 0, 256, 150); c.globalCompositeOperation = "lighter";
    let mx = 1; for (let i = 2; i < 254; i++) mx = Math.max(mx, hr[i], hg[i], hb[i]);
    for (const [h, col] of [[hr, "#ff3b3b"], [hg, "#3bff5c"], [hb, "#3b7bff"]]) {
      c.fillStyle = col; c.globalAlpha = 0.75;
      for (let i = 0; i < 256; i++) { const v = Math.min(1, h[i] / mx) * 140; c.fillRect(i, 150 - v, 1, v); }
    }
    c.globalAlpha = 1; c.globalCompositeOperation = "source-over";
    c.fillStyle = "#fff6"; c.fillRect(0, 0, 2, 150); c.fillRect(254, 0, 2, 150);
  }
  if (m === 2 || m === 4) {
    const c = $("cWave").getContext("2d"), im = c.createImageData(256, 150), d = im.data, acc = new Uint16Array(256 * 150);
    for (let y = 0; y < mc.height; y++) for (let x = 0; x < mc.width; x++) {
      const i = (y * mc.width + x) * 4, l = 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
      const cx = Math.floor(x * 256 / mc.width), cy = 149 - Math.floor(l * 149 / 255); acc[cy * 256 + cx]++;
    }
    for (let i = 0; i < acc.length; i++) { const v = Math.min(255, acc[i] * 60); d[i * 4] = v * 0.55; d[i * 4 + 1] = v; d[i * 4 + 2] = v * 0.6; d[i * 4 + 3] = acc[i] ? 255 : 0; }
    c.clearRect(0, 0, 256, 150); c.putImageData(im, 0, 0);
    c.fillStyle = "#ffffff33"; for (const ire of [0, 50, 100]) c.fillRect(0, 149 - ire * 1.49, 256, 1);
  }
  if (m === 3 || m === 4) {
    const c = $("cVec").getContext("2d"), im = c.createImageData(150, 150), d = im.data, acc = new Uint16Array(150 * 150);
    for (let i = 0; i < px.length; i += 4) {
      const r = px[i] / 255, g = px[i + 1] / 255, b = px[i + 2] / 255;
      const cb = -0.1146 * r - 0.3854 * g + 0.5 * b, cr = 0.5 * r - 0.4542 * g - 0.0458 * b;
      const x = Math.floor(75 + cb * 140), y = Math.floor(75 - cr * 140);
      if (x >= 0 && x < 150 && y >= 0 && y < 150) acc[y * 150 + x]++;
    }
    for (let i = 0; i < acc.length; i++) { const v = Math.min(255, acc[i] * 40); d[i * 4] = v; d[i * 4 + 1] = v; d[i * 4 + 2] = v; d[i * 4 + 3] = acc[i] ? 255 : 0; }
    c.clearRect(0, 0, 150, 150); c.putImageData(im, 0, 0);
    c.strokeStyle = "#ffffff30"; c.beginPath(); c.arc(75, 75, 70, 0, 7); c.moveTo(5, 75); c.lineTo(145, 75); c.moveTo(75, 5); c.lineTo(75, 145); c.stroke();
    c.strokeStyle = "#f2c14e88"; c.beginPath(); c.moveTo(75, 75); c.lineTo(75 - 70 * Math.sin(0.576), 75 - 70 * Math.cos(0.576)); c.stroke();  // linea de piel
  }
}

// ---- zoom gradual (como el telefono) ----
// slider logaritmico 0..1000 <-> 1x..ZOOM_MAX
const zoomDeSlider = (v) => Math.exp(Math.log(ZOOM_MAX) * v / 1000);
const sliderDeZoom = (z) => Math.round(1000 * Math.log(Math.max(z, 1)) / Math.log(ZOOM_MAX));
let tNativo;
function aplicarZoom() {
  S.zoom = Math.min(Math.max(+S.zoom || 1, 1), ZOOM_MAX);
  if (S.zoom < 1.02) S.zoom = 1;
  const [cx, cy] = centroVisible();
  S.zx = cx; S.zy = cy;          // mantener el centro dentro de los limites
  // pedir a la camara el nivel de zoom del sensor que corresponde (con una pequena espera para no saturarla)
  const n = nivelNativo(S.zoom);
  clearTimeout(tNativo);
  tNativo = setTimeout(() => {
    const ncx = clampC(cx, n), ncy = clampC(cy, n);
    const cambiaNivel = n !== NAT.enviado, mueve = n > 1 && (Math.abs(ncx - NAT.ex) > 0.002 || Math.abs(ncy - NAT.ey) > 0.002);
    if (cambiaNivel || mueve) { NAT.enviado = n; NAT.ex = ncx; NAT.ey = ncy; api("/api/zoom", { nivel: n, x: ncx, y: ncy }); }
  }, 180);
  const z = S.zoom, b = $("badge"), mm = $("minimapa");
  b.style.display = z > 1 ? "block" : "none";
  b.textContent = `${z.toFixed(1)}×${n > 1 ? `  ·  sensor ${n}×` : ""}  ·  Esc para salir`;
  mm.style.display = z > 1 ? "block" : "none";
  if (z > 1) {
    mm.style.height = (120 * H / W) + "px";
    const r = $("mmRect"); r.style.width = (100 / z) + "%"; r.style.height = (100 / z) + "%";
    r.style.left = (cx - 0.5 / z) * 100 + "%"; r.style.top = (cy - 0.5 / z) * 100 + "%";
  }
  $("zoomTxt").textContent = z.toFixed(1) + "×";
  $("zoomSlider").value = sliderDeZoom(z);
  document.querySelectorAll("#zooms .chip").forEach(c => c.classList.toggle("on", Math.abs(+c.dataset.z - z) < 0.05));
  $("sSensor").classList.toggle("on", S.sensor);
  guardar();
}
// el servidor confirma el zoom del sensor que quedo aplicado
function zoomConfirmado(n) {
  NAT.actual = n;
  if (n > 1) { NAT.cx = NAT.ex; NAT.cy = NAT.ey; } else { NAT.cx = 0.5; NAT.cy = 0.5; }
}
function pintarChipsZoom() {
  const cont = $("zooms"); cont.innerHTML = "";
  for (const z of ZOOM_RAPIDOS) {
    const b = document.createElement("button"); b.className = "chip sm"; b.dataset.z = z; b.textContent = z + "×";
    b.onclick = () => { S.zoom = z; aplicarZoom(); }; cont.appendChild(b);
  }
}
function siguienteZoom() { const i = ZOOM_RAPIDOS.findIndex(z => z > S.zoom + 0.05); S.zoom = i < 0 ? 1 : ZOOM_RAPIDOS[i]; aplicarZoom(); }
// acercar/alejar manteniendo fijo el punto bajo el cursor (sx, sy en pantalla, 0-1)
function zoomHacia(factor, sx = 0.5, sy = 0.5) {
  const z0 = Math.max(S.zoom, 1), [c0x, c0y] = centroVisible();
  const px = c0x + (sx - 0.5) / z0, py = c0y + (sy - 0.5) / z0;      // punto del cuadro completo bajo el cursor
  const z1 = Math.min(Math.max(z0 * factor, 1), ZOOM_MAX);
  S.zoom = z1; S.zx = px - (sx - 0.5) / z1; S.zy = py - (sy - 0.5) / z1;
  aplicarZoom();
}

function construirAsistentes() {
  iniciarGL();
  const enlazar = (id, clave) => $(id).onclick = () => cambio({ [clave]: !S[clave] });
  enlazar("sPeak", "peak"); enlazar("sZebra", "zebra"); enlazar("sFalse", "falso"); enlazar("sLut", "lutOn");
  $("peakSens").oninput = e => cambio({ peakSens: +e.target.value });
  $("zebraThr").oninput = e => cambio({ zebraThr: +e.target.value });
  $("lutMix").oninput = e => cambio({ lutMix: +e.target.value });
  const pc = $("peakColors");
  for (const [k, v] of Object.entries(PEAK_COLORES)) { const b = document.createElement("button"); b.className = "sw"; b.dataset.p = k; b.title = k;
    b.style.background = `rgb(${v.map(x => Math.round(x * 255)).join(",")})`; b.onclick = () => cambio({ peakColor: k }); pc.appendChild(b); }
  const md = $("medidores");
  MEDIDORES.forEach((n, i) => { const b = document.createElement("button"); b.className = "chip sm"; b.textContent = n; b.onclick = () => cambio({ medidor: i }); md.appendChild(b); });
  $("bLut").onclick = () => $("fLut").click();
  $("fLut").onchange = async (e) => { const f = e.target.files[0]; if (f) cargarLUT(await f.text(), f.name); e.target.value = ""; };
  try { const g = JSON.parse(localStorage.getItem("ga_lut") || "null"); if (g && gl) { const on = S.lutOn; cargarLUT(g.texto, g.nombre); S.lutOn = on; } } catch (e) {}
  // clic = tocar para enfocar (como el telefono) ; clic derecho = centrar el zoom ; rueda = zoom gradual
  const puntoReal = (ev) => {
    const r = $("stage").getBoundingClientRect();
    const sx = (ev.clientX - r.left) / r.width, sy = (ev.clientY - r.top) / r.height;
    const z = Math.max(S.zoom, 1), [cx, cy] = centroVisible();
    const x = cx + (sx - 0.5) / z, y = cy + (sy - 0.5) / z;      // punto en el cuadro completo
    return { x: Math.min(Math.max(x, 0), 1), y: Math.min(Math.max(y, 0), 1), sx, sy };
  };
  $("stage").addEventListener("click", (ev) => {
    const p = puntoReal(ev);
    enfocarEn(p.x, p.y, p.sx, p.sy);
  });
  $("stage").addEventListener("contextmenu", (ev) => {
    ev.preventDefault();
    const p = puntoReal(ev);
    S.zx = p.x; S.zy = p.y;
    if (S.zoom < 1.05) S.zoom = 2;
    aplicarZoom();
  });
  $("stage").addEventListener("wheel", (ev) => {
    ev.preventDefault();
    const r = $("stage").getBoundingClientRect();
    const pasos = Math.max(-4, Math.min(4, -ev.deltaY / (ev.deltaMode === 1 ? 3 : 100)));   // rueda o touchpad
    zoomHacia(Math.pow(1.12, pasos), (ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height);
  }, { passive: false });
  $("zoomSlider").oninput = (e) => { S.zoom = zoomDeSlider(+e.target.value); aplicarZoom(); };
  $("sSensor").onclick = () => { S.sensor = !S.sensor; aplicarZoom(); };
  pintarChipsZoom();
  requestAnimationFrame(cuadroGL); medidores();
}
