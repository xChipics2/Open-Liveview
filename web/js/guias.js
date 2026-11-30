// Guia Aurea - geometria de las plantillas (espiral, rectangulos aureos...) y dibujo SVG de las guias.
// ---------- geometria ----------
function espiralPuntos(pasos = 12, muestras = 40) {
  let x = 0, y = 0, w = PHI, h = 1; const pts = [];
  for (let i = 0; i < pasos; i++) {
    let s, c, p0, p1; const d = i % 4;
    if (d === 0) { s = h; c = [x + s, y + s]; p0 = [x, y + s]; p1 = [x + s, y]; x += s; w -= s; }
    else if (d === 1) { s = w; c = [x, y + s]; p0 = [x, y]; p1 = [x + s, y + s]; y += s; h -= s; }
    else if (d === 2) { s = h; c = [x + w - s, y]; p0 = [x + w, y]; p1 = [x + w - s, y + s]; w -= s; }
    else { s = w; c = [x + s, y + h - s]; p0 = [x + s, y + h]; p1 = [x, y + h - s]; h -= s; }
    const a0 = Math.atan2(p0[1] - c[1], p0[0] - c[0]), a1 = Math.atan2(p1[1] - c[1], p1[0] - c[0]);
    let da = ((a1 - a0 + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    for (let k = 0; k <= muestras; k++) { const a = a0 + da * k / muestras; pts.push([c[0] + s * Math.cos(a), c[1] + s * Math.sin(a)]); }
  }
  return pts;
}
const ESPIRAL = espiralPuntos();

function rectangulosLineas(pasos = 8) {
  let x = 0, y = 0, w = PHI, h = 1; const ls = [];
  for (let i = 0; i < pasos; i++) {
    const d = i % 4; let s;
    if (d === 0) { s = h; ls.push([[x + s, y], [x + s, y + h]]); x += s; w -= s; }
    else if (d === 1) { s = w; ls.push([[x, y + s], [x + w, y + s]]); y += s; h -= s; }
    else if (d === 2) { s = h; ls.push([[x + w - s, y], [x + w - s, y + h]]); w -= s; }
    else { s = w; ls.push([[x, y + h - s], [x + w, y + h - s]]); h -= s; }
  }
  return ls;
}
const RECTS = rectangulosLineas();

function recorte(w, h, prop) {
  if (!prop) return [0, 0, w, h];
  if (w / h > prop) { const nw = h * prop; return [(w - nw) / 2, 0, nw, h]; }
  const nh = w / prop; return [0, (h - nh) / 2, w, nh];
}

function mapeo(rx, ry, rw, rh, orient) {
  const fh = orient === 1 || orient === 2, fv = orient === 2 || orient === 3, vert = rh > rw;
  return (u, v) => { let nx = u / PHI, ny = v; if (vert) [nx, ny] = [ny, nx]; if (fh) nx = 1 - nx; if (fv) ny = 1 - ny; return [rx + nx * rw, ry + ny * rh]; };
}

// construye el contenido SVG de las guias
function guiasSVG(w, h, est, opts = {}) {
  const color = COLORES[est.color] || COLORES.oro, op = (est.opac ?? 90) / 100, g = opts.grosor ?? est.grosor;
  const activas = new Set(PLANTILLAS[est.plantilla][1]);
  const [rx, ry, rw, rh] = recorte(w, h, PROPS[est.prop][1]);
  const out = [];
  const L = (a, b, c = color, sw = g) => out.push(`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${c}" stroke-width="${sw}" vector-effect="non-scaling-stroke"/>`);
  const sec = "#9fd3ff", blanco = "#ffffff";
  if (PROPS[est.prop][1]) {
    out.push(`<path d="M0 0H${w}V${h}H0Z M${rx} ${ry}V${ry + rh}H${rx + rw}V${ry}Z" fill="#000" fill-opacity=".6" fill-rule="evenodd"/>`);
    out.push(`<rect x="${rx}" y="${ry}" width="${rw}" height="${rh}" fill="none" stroke="${blanco}" stroke-opacity=".7" stroke-width="${g}" vector-effect="non-scaling-stroke"/>`);
  }
  const tl = [rx, ry], tr = [rx + rw, ry], bl = [rx, ry + rh], br = [rx + rw, ry + rh];
  if (activas.has("tercios")) for (const f of [1/3, 2/3]) { L([rx + rw * f, ry], [rx + rw * f, ry + rh], blanco); L([rx, ry + rh * f], [rx + rw, ry + rh * f], blanco); }
  if (activas.has("aurea")) for (const f of [INV2, INV]) { L([rx + rw * f, ry], [rx + rw * f, ry + rh]); L([rx, ry + rh * f], [rx + rw, ry + rh * f]); }
  const pie = (a, b, q) => { const dx = b[0] - a[0], dy = b[1] - a[1]; const t = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy); return [a[0] + t * dx, a[1] + t * dy]; };
  const pares = [[[tl, br], tr], [[tl, br], bl], [[tr, bl], tl], [[tr, bl], br]];
  if (activas.has("diagonales")) { L(tl, br, sec); L(tr, bl, sec); for (const [[a, b], q] of pares) L(q, pie(a, b, q), sec); }
  if (activas.has("dinamica")) {
    L(tl, br, sec); L(tr, bl, sec);
    for (const [[a, b], q] of pares) {
      const p = pie(a, b, q), vx = p[0] - q[0], vy = p[1] - q[1], ts = [];
      for (const bx of [rx, rx + rw]) if (Math.abs(vx) > 1e-9) ts.push((bx - q[0]) / vx);
      for (const by of [ry, ry + rh]) if (Math.abs(vy) > 1e-9) ts.push((by - q[1]) / vy);
      const t = Math.min(...ts.filter(v => v > 1e-6)); L(q, [q[0] + vx * t, q[1] + vy * t], sec);
      L([p[0], ry], [p[0], ry + rh], color, Math.max(1, g - 1)); L([rx, p[1]], [rx + rw, p[1]], color, Math.max(1, g - 1));
    }
  }
  if (activas.has("armadura")) {
    const mt = [rx + rw / 2, ry], mb = [rx + rw / 2, ry + rh], ml = [rx, ry + rh / 2], mr = [rx + rw, ry + rh / 2];
    for (const [a, b] of [[tl, br], [tr, bl], [mt, mr], [mr, mb], [mb, ml], [ml, mt], [tl, mr], [tl, mb], [tr, ml], [tr, mb], [bl, mt], [bl, mr], [br, mt], [br, ml]]) L(a, b, sec);
    L(mt, mb, blanco, Math.max(1, g - 1)); L(ml, mr, blanco, Math.max(1, g - 1));
  }
  const m = mapeo(rx, ry, rw, rh, est.orient);
  if (activas.has("rectangulos")) for (const [a, b] of RECTS) L(m(...a), m(...b));
  if (activas.has("seguras")) {
    for (const [f, c] of [[0.9, blanco], [0.8, color]]) { const mx = rw * (1 - f) / 2, my = rh * (1 - f) / 2;
      out.push(`<rect x="${rx + mx}" y="${ry + my}" width="${rw - 2 * mx}" height="${rh - 2 * my}" fill="none" stroke="${c}" stroke-width="${g}" vector-effect="non-scaling-stroke"/>`); }
    L([rx, ry + rh / 3], [rx + rw, ry + rh / 3], sec);
  }
  if (activas.has("centro")) { const cx = rx + rw / 2, cy = ry + rh / 2, l = Math.min(rw, rh) * 0.04; L([cx - l, cy], [cx + l, cy], blanco); L([cx, cy - l], [cx, cy + l], blanco); }
  if (activas.has("espiral")) out.push(`<polyline fill="none" stroke="${color}" stroke-width="${g}" stroke-linejoin="round" vector-effect="non-scaling-stroke" points="${ESPIRAL.map(p => m(...p).map(v => v.toFixed(2)).join(",")).join(" ")}"/>`);
  return `<g opacity="${op}" stroke-linecap="round">${out.join("")}</g>`;
}
