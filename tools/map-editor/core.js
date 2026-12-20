/* ===== Battle for Bersia map format core (no DOM) ===== */
const TILESETS = ['area01_maptile.tga','area02_maptile.tga','area03_maptile.tga','area04_maptile.tga','area05_maptile.tga','area06_maptile.tga','world_maptile.tga','area07_maptile.tga','area08_maptile.tga'];
const TILESET_NAMES = ['Desert','Grass','Dark grass','Mud','Snow','Inside Encablossa','World map','Forest','Lava'];
const CELL = 125;

function tilesetIndex(name) { const n = name.toLowerCase(); for (let i = 0; i < TILESETS.length; i++) if (n.startsWith(TILESETS[i].slice(0, 6))) return i; return -1; }

/* --- .map --- */
function parseMap(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (u8.length < 16 || dv.getUint32(0, true) !== 0x6d) throw new Error('This is not a Kingdom Under Fire map file (version 109 expected).');
  const N = dv.getUint32(4, true);
  if (N < 1 || N > 16) throw new Error('Map file has an unexpected chunk count (' + N + ').');
  const dir = [];
  for (let i = 0; i < N; i++) dir.push({ id: dv.getUint32(8 + i * 8, true), off: dv.getUint32(12 + i * 8, true) });
  const sorted = dir.slice().sort((a, b) => a.off - b.off);
  sorted.forEach((d, i) => { d.end = i + 1 < sorted.length ? sorted[i + 1].off : u8.length; });
  const raw = {};
  for (const d of dir) raw[d.id] = u8.slice(d.off, d.end);
  if (!raw[0] || !raw[1] || !raw[2]) throw new Error('Map file is missing its terrain, prop or cell chunk.');
  const c0 = raw[0], c0v = new DataView(c0.buffer);
  let name = ''; for (let i = 0; i < 256 && c0[i]; i++) name += String.fromCharCode(c0[i]);
  const W = c0v.getUint32(256, true), H = c0v.getUint32(260, true);
  if (W < 8 || W > 1024 || H < 8 || H > 1024) throw new Error('Map size ' + W + 'x' + H + ' is not supported.');
  const tiles = new Uint16Array(W * H), heights = new Int16Array((W + 1) * (H + 1));
  for (let i = 0; i < W * H; i++) tiles[i] = c0v.getUint16(264 + i * 2, true);
  const hb = 264 + 2 * W * H;
  for (let i = 0; i < heights.length; i++) heights[i] = c0v.getInt16(hb + i * 2, true);
  const c1v = new DataView(raw[1].buffer), np = c1v.getUint32(0, true), props = [];
  for (let i = 0; i < np; i++) {
    const o = 4 + i * 24;
    props.push({ id: c1v.getInt32(o, true), inst: c1v.getInt32(o + 4, true), x: c1v.getFloat32(o + 8, true), h: c1v.getFloat32(o + 12, true), y: c1v.getFloat32(o + 16, true), rot: c1v.getUint32(o + 20, true), orig: i });
  }
  const c2v = new DataView(raw[2].buffer), aw = c2v.getUint32(0, true), ah = c2v.getUint32(4, true);
  const attr = raw[2].slice(8, 8 + aw * ah);
  const grid = id => { if (!raw[id]) return null; const v = new DataView(raw[id].buffer); const w = v.getUint32(0, true), h = v.getUint32(4, true); return { w, h, data: raw[id].slice(8, 8 + w * h) }; };
  /* 2026-12-07: a prop's height above (or below) the ground, kept when the editor re-grounds props; the game draws a prop at its
     stored height (about 1 in 10 shipped props is off the ground), so props can float or stand on other props */
  for (const p of props) { const d = Math.round(p.h - groundHeight({ W, H, heights }, p.x, p.y)); p.lift = Math.abs(d) > 10 ? d : 0; }
  const tint = raw[TINT_ID] ? parseTint(raw[TINT_ID], W, H) : null;
  return { order: dir.map(d => d.id), raw, tileset: name, W, H, tiles, heights, props, attr, aw, ah, open: grid(3), fuel: grid(5), river: parseRiver(raw[14]), tint };
}

/* ---- water (chunk 14 river + chunk 4 river cells; docs: formats/map.md "Chunk 4", "Chunk 14").
   The game draws one water surface per map, a strip from bank A to bank B (both lines run the same way: point k of A faces
   point k of B, roughly), flat at the water level. Inside the river cells the water is deep where it stands more than 100 above
   the ground: troops there drift with the current and slowly drown, volleys against them do triple damage. ---- */
function parseRiver(c) {
  if (!c || c.length < 32) return null;
  const v = new DataView(c.buffer, c.byteOffset, c.length);
  if (!v.getUint32(0, true)) return null;
  const r = { flood: v.getFloat32(4, true), water: v.getFloat32(8, true), cur: v.getFloat32(12, true), curF: v.getFloat32(16, true), i20: v.getInt32(20, true), i24: v.getInt32(24, true), A: [], B: [] };
  let o = 28;
  for (const k of ['A', 'B']) {
    if (o + 4 > c.length) return null;
    const n = v.getUint32(o, true); o += 4;
    if (n > 1000 || o + 12 * n > c.length) return null;
    for (let i = 0; i < n; i++, o += 12) r[k].push({ x: v.getFloat32(o, true), h: v.getFloat32(o + 4, true), y: v.getFloat32(o + 8, true) });
  }
  return r;
}
const riverReady = r => r && r.A.length >= 2 && r.B.length >= 2;
/* bank B runs the same way as bank A (the game pairs them up from the first point) */
function riverBanks(r) {
  const A = r.A, B = r.B, d = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);
  const same = d(A[0], B[0]) + d(A[A.length - 1], B[B.length - 1]), flip = d(A[0], B[B.length - 1]) + d(A[A.length - 1], B[0]);
  return { A, B: flip < same ? B.slice().reverse() : B };
}
function resample(P, n) {   /* n + 1 points evenly along the polyline */
  const L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i].x - P[i - 1].x, P[i].y - P[i - 1].y));
  const T = L[L.length - 1] || 1, out = []; let j = 0;
  for (let k = 0; k <= n; k++) {
    const s = T * k / n; while (j < P.length - 2 && L[j + 1] < s) j++;
    const seg = (L[j + 1] - L[j]) || 1, t = Math.max(0, Math.min(1, (s - L[j]) / seg));
    out.push({ x: P[j].x + (P[j + 1].x - P[j].x) * t, y: P[j].y + (P[j + 1].y - P[j].y) * t });
  }
  return out;
}
/* the water outline: bank A forwards, then bank B backwards (world x, y) */
function riverOutline(r, n) {
  if (!riverReady(r)) return null;
  const { A, B } = riverBanks(r), a = resample(A, n || 200), b = resample(B, n || 200);
  return { a, b, poly: a.concat(b.slice().reverse()) };
}
function insidePoly(poly, x, y) {
  let in_ = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const p = poly[i], q = poly[j];
    if ((p.y > y) !== (q.y > y) && x < (q.x - p.x) * (y - p.y) / (q.y - p.y) + p.x) in_ = !in_;
  }
  return in_;
}
function riverMask(m, r) {
  const N = 256, out = new Uint8Array(8 + N * N), v = new DataView(out.buffer);
  v.setUint32(0, N, true); v.setUint32(4, N, true);
  const o = riverOutline(r, 200); if (!o) return out;
  const A = riverBanks(r).A, fx = A[A.length - 1].x - A[0].x, fy = A[A.length - 1].y - A[0].y;
  const d = (Math.round(Math.atan2(fy, fx) / (2 * Math.PI) * 128) % 128 + 128) % 128;   /* flow: first to last point of bank A */
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const p of o.poly) { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); }
  const cw = m.W * CELL / N, ch = m.H * CELL / N;
  for (let row = Math.max(0, Math.floor(y0 / ch)); row <= Math.min(N - 1, Math.floor(y1 / ch)); row++)
    for (let c = Math.max(0, Math.floor(x0 / cw)); c <= Math.min(N - 1, Math.floor(x1 / cw)); c++)
      if (insidePoly(o.poly, (c + 0.5) * cw, (row + 0.5) * ch) && groundHeight(m, (c + 0.5) * cw, (row + 0.5) * ch) < r.water + 100) out[8 + row * N + c] = 0x80 | d;   /* only where the water can reach (the shipped masks hug the wet channel too) */
  return out;
}
/* Which way up the game builds the water surface (USER 2026-12-03, Nokinsu's map: water gone). The game's strip builder
   (SplineRibbon_BuildBoundaries 0x88E100 / 0x88DE90) turns bank B round if its last point is nearer A's first point, then
   decides which bank is the left one from the side of A's first segment that B's first point is on. Every shipped river
   comes out +1; -1 (B's first point behind or on the wrong side of A's start, e.g. both banks starting at one spot) gives a
   surface facing down, which the game doesn't draw. */
function riverFacing(A, B) {
  if (A.length < 2 || B.length < 2) return 1;
  const d = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);
  if (d(A[0], B[B.length - 1]) < d(A[0], B[0])) B = B.slice().reverse();
  const dx = A[1].x - A[0].x, dy = A[1].y - A[0].y, ox = B[0].x - A[0].x, oy = B[0].y - A[0].y, swap = oy * dx - dy * ox < 0;
  const ra = resample(A, 100), rb = resample(B, 100); let s = 0;
  for (let i = 0; i < 100; i++) { const P = [ra[i], ra[i + 1], rb[i + 1], rb[i]]; for (let k = 0; k < 4; k++) { const p = P[k], q = P[(k + 1) % 4]; s += p.x * q.y - q.x * p.y; } }
  return (s > 0) !== swap ? 1 : -1;
}
/* Shape check (Keaton 2026-12-03): like the game's own rivers, bank A runs along one side and bank B along the other, both
   from one map edge to the other, their first points across the river from each other and their last points too. Banks that
   start together or turn back at an end make the game's water strip fold over itself (little or no water). Returns a reason,
   or '' when the shape is fine. */
function riverShapeProblem(r) {
  if (!riverReady(r)) return '';
  const { A, B } = riverBanks(r), o = riverOutline(r, 100), w = o.a.map((p, i) => Math.hypot(p.x - o.b[i].x, p.y - o.b[i].y)).sort((x, y) => x - y)[50];
  const d = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);
  if (d(A[0], B[0]) < w * 0.25) return 'the two banks start almost at the same spot';
  for (const [P, n] of [[A, 'A'], [B, 'B']]) {
    const gx = P[P.length - 1].x - P[0].x, gy = P[P.length - 1].y - P[0].y, k = P.length - 1;
    if ((P[1].x - P[0].x) * gx + (P[1].y - P[0].y) * gy < 0) return 'bank ' + n + ' turns back at its start';
    if ((P[k].x - P[k - 1].x) * gx + (P[k].y - P[k - 1].y) * gy < 0) return 'bank ' + n + ' turns back at its end';
  }
  return '';
}
/* the banks in an order the game draws face up (swap A and B if needed; null if neither way works) */
function riverDrawOrder(r) {
  const { A, B } = riverBanks(r);
  if (riverFacing(A, B) > 0) return { A, B };
  if (riverFacing(B, A) > 0) return { A: B, B: A };
  return null;
}
function buildRiver(m, r) {
  const { A, B } = riverDrawOrder(r) || riverBanks(r), out = new Uint8Array(28 + 8 + 12 * (A.length + B.length)), v = new DataView(out.buffer);
  v.setUint32(0, 1, true); v.setFloat32(4, Math.max(r.flood, r.water), true); v.setFloat32(8, r.water, true);
  v.setFloat32(12, r.cur || 0, true); v.setFloat32(16, r.curF || 0, true); v.setInt32(20, r.i20 == null ? 5 : r.i20, true); v.setInt32(24, r.i24 == null ? 1 : r.i24, true);
  let o = 28;
  for (const P of [A, B]) {
    v.setUint32(o, P.length, true); o += 4;
    for (const p of P) { v.setFloat32(o, p.x, true); v.setFloat32(o + 4, Math.round(groundHeight(m, p.x, p.y)), true); v.setFloat32(o + 8, p.y, true); o += 12; }
  }
  return out;
}

/* ---- colour layers (chunk 'TINT', Battle for Bersia v1.5.1 test 46; the game side is net/tint.c).
   Three layers over the map's cells: 0 ground, 1 props, 2 vegetation (trees, grass, reeds, bushes - the props the game hands
   to its tree and thicket managers). Each cell holds R, G, B: 128 = no change, the game multiplies by value / 128.
   Rows south -> north (the order of chunk 2). Chunk: u32 1, u32 W, u32 H, u32 flags (bit k = layer k present), then per
   present layer u32 n + n bytes RLE (control c < 0x80: c + 1 literal pixels; c >= 0x80: next pixel c - 0x80 + 2 times).
   The original game skips chunk ids it does not know. */
const TINT_ID = 0x544e4954, TINT_N = 128;
const VEG_IDS = new Set([3, 4, 5, 6, 23, 24, 25, 26, 27, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 77, 78, 84, 85, 86, 87, 88, 101, 102, 103, 104,
  105, 106, 107, 108, 112, 113, 114, 115, 116, 117, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 201, 202, 203, 204, 211, 261, 262, 263,
  281, 282, 283, 284, 285, 286, 471, 472, 473, 474, 475, 476, 477, 478, 479, 480, 481, 482, 483]);   /* K2PropData.txt: TREE, BURN_TREE, THICK */
function tintRle(px) {   /* px: Uint8Array of n * 3 */
  const n = px.length / 3, out = []; let i = 0;
  const same = (a, b) => px[3 * a] === px[3 * b] && px[3 * a + 1] === px[3 * b + 1] && px[3 * a + 2] === px[3 * b + 2];
  while (i < n) {
    let j = i; while (j + 1 < n && j - i < 128 && same(j + 1, i)) j++;
    if (j > i) { out.push(0x80 + (j - i + 1) - 2, px[3 * i], px[3 * i + 1], px[3 * i + 2]); i = j + 1; continue; }
    let k = i; while (k < n && k - i < 128 && !(k + 1 < n && same(k + 1, k))) k++;
    if (k === i) k = i + 1;
    out.push(k - i - 1); for (let q = i; q < k; q++) out.push(px[3 * q], px[3 * q + 1], px[3 * q + 2]);
    i = k;
  }
  return Uint8Array.from(out);
}
function tintUnrle(b, o, n, npx) {   /* -> Uint8Array npx * 3, or null */
  const d = new Uint8Array(npx * 3); let i = o, px = 0; const e = o + n;
  while (px < npx && i < e) {
    const c = b[i++];
    if (c < 0x80) { const k = c + 1; if (px + k > npx || i + 3 * k > e) return null; d.set(b.subarray(i, i + 3 * k), 3 * px); i += 3 * k; px += k; }
    else { const k = c - 0x80 + 2; if (px + k > npx || i + 3 > e) return null; for (let q = 0; q < k; q++) d.set(b.subarray(i, i + 3), 3 * (px + q)); i += 3; px += k; }
  }
  return px === npx && i === e ? d : null;
}
function parseTint(c, W, H) {
  if (!c || c.length < 16) return null;
  const v = new DataView(c.buffer, c.byteOffset, c.byteLength);
  if (v.getUint32(0, true) !== 1 || v.getUint32(4, true) !== W || v.getUint32(8, true) !== H) return null;
  const fl = v.getUint32(12, true), lay = [null, null, null]; let p = 16;
  for (let k = 0; k < 3; k++) {
    if (!(fl >> k & 1)) continue;
    if (p + 4 > c.length) return null;
    const n = v.getUint32(p, true); p += 4; if (n > c.length - p) return null;
    lay[k] = tintUnrle(c, p, n, W * H); if (!lay[k]) return null; p += n;
  }
  return lay;
}
const tintUsed = L => { if (!L) return false; for (let i = 0; i < L.length; i++) if (L[i] !== TINT_N) return true; return false; };
function buildTint(m) {   /* -> chunk bytes or null when nothing is painted */
  if (!m.tint) return null;
  const used = m.tint.map(tintUsed); if (!used.some(x => x)) return null;
  const parts = []; let fl = 0, n = 16;
  for (let k = 0; k < 3; k++) if (used[k]) { fl |= 1 << k; const r = tintRle(m.tint[k]); parts.push(r); n += 4 + r.length; }
  const out = new Uint8Array(n), v = new DataView(out.buffer);
  v.setUint32(0, 1, true); v.setUint32(4, m.W, true); v.setUint32(8, m.H, true); v.setUint32(12, fl, true);
  let p = 16; for (const r of parts) { v.setUint32(p, r.length, true); out.set(r, p + 4); p += 4 + r.length; }
  return out;
}
/* colour of layer k at world (x, y): bilinear between cell centres - the same sum as the game (tint.c tn_at) */
function tintAt(m, k, x, y) {
  const L = m.tint && m.tint[k]; if (!L) return [TINT_N, TINT_N, TINT_N];
  let fx = x / CELL - 0.5, fy = y / CELL - 0.5;
  if (!(fx > 0)) fx = 0; if (!(fy > 0)) fy = 0; if (fx > m.W - 1) fx = m.W - 1; if (fy > m.H - 1) fy = m.H - 1;
  const c0 = fx | 0, r0 = fy | 0, c1 = c0 + 1 < m.W ? c0 + 1 : c0, r1 = r0 + 1 < m.H ? r0 + 1 : r0, u = fx - c0, w = fy - r0, o = [0, 0, 0];
  for (let ch = 0; ch < 3; ch++) {
    const a = L[3 * (r0 * m.W + c0) + ch], b = L[3 * (r0 * m.W + c1) + ch], c = L[3 * (r1 * m.W + c0) + ch], d = L[3 * (r1 * m.W + c1) + ch];
    const top = a + (b - a) * u; o[ch] = Math.max(0, Math.min(255, Math.floor(top + ((c + (d - c) * u) - top) * w + 0.5)));
  }
  return o;
}
const tintLayerOf = id => VEG_IDS.has(id) ? 2 : 1;

function buildMap(m) {
  const W = m.W, H = m.H;
  const chunks = {};
  /* water: chunk 14 (river) + chunk 4 (river cells); kept byte for byte unless the river was edited */
  const rv = m.river && riverReady(m.river) ? m.river : null;
  let order = m.order.filter(id => (rv || (id !== 4 && id !== 14)) && id !== TINT_ID);
  const tc = buildTint(m);
  if (rv) for (const id of [4, 14]) if (!order.includes(id)) order.push(id);
  order.sort((a, b) => a - b);
  for (const id of order) chunks[id] = m.raw[id];
  if (tc) {   /* the game reads at most 16 chunks: the unused zone masks (6-13, editor data) make room if needed */
    while (order.length + 1 > 16) { const z = order.findIndex(id => id >= 6 && id <= 13); if (z < 0) break; order.splice(z, 1); }
    if (order.length < 16) { order.push(TINT_ID); chunks[TINT_ID] = tc; }
  }
  if (rv && (m.riverEdited || !m.raw[14] || !m.raw[4] || riverFacing(rv.A, rv.B) < 0)) { chunks[14] = buildRiver(m, rv); chunks[4] = riverMask(m, rv); }
  /* chunk 0 */
  const c0 = new Uint8Array(264 + 2 * W * H + 2 * (W + 1) * (H + 1)), c0v = new DataView(c0.buffer);
  for (let i = 0; i < m.tileset.length && i < 255; i++) c0[i] = m.tileset.charCodeAt(i);
  if (m.raw[0] && !m.tilesetChanged) for (let i = m.tileset.length; i < 256; i++) c0[i] = m.raw[0][i];   /* keep the original padding bytes */
  c0v.setUint32(256, W, true); c0v.setUint32(260, H, true);
  for (let i = 0; i < W * H; i++) c0v.setUint16(264 + i * 2, m.tiles[i], true);
  const hb = 264 + 2 * W * H;
  for (let i = 0; i < m.heights.length; i++) c0v.setInt16(hb + i * 2, m.heights[i], true);
  chunks[0] = c0;
  /* chunk 1 */
  const c1 = new Uint8Array(4 + 24 * m.props.length), c1v = new DataView(c1.buffer);
  c1v.setUint32(0, m.props.length, true);
  m.props.forEach((p, i) => { const o = 4 + i * 24; c1v.setInt32(o, p.id, true); c1v.setInt32(o + 4, p.inst, true); c1v.setFloat32(o + 8, p.x, true); c1v.setFloat32(o + 12, p.h, true); c1v.setFloat32(o + 16, p.y, true); c1v.setUint32(o + 20, p.rot >>> 0, true); });
  chunks[1] = c1;
  /* chunk 2 */
  const c2 = new Uint8Array(8 + m.attr.length), c2v = new DataView(c2.buffer);
  c2v.setUint32(0, m.aw, true); c2v.setUint32(4, m.ah, true); c2.set(m.attr, 8);
  chunks[2] = c2;
  const g = (o) => { const c = new Uint8Array(8 + o.w * o.h), v = new DataView(c.buffer); v.setUint32(0, o.w, true); v.setUint32(4, o.h, true); c.set(o.data, 8); return c; };
  if (m.open) chunks[3] = g(m.open);
  if (m.fuel) chunks[5] = g(m.fuel);
  /* PINF: distinct prop ids in first-use order */
  const seen = new Set(), pinf = [];
  for (const p of m.props) if (!seen.has(p.id)) { seen.add(p.id); pinf.push(p.id); }
  const hdr = 8 + 8 * order.length + 8 + 4 * pinf.length;
  let tot = hdr; for (const id of order) tot += chunks[id].length;
  const out = new Uint8Array(tot), ov = new DataView(out.buffer);
  ov.setUint32(0, 0x6d, true); ov.setUint32(4, order.length, true);
  let off = hdr;
  order.forEach((id, i) => { ov.setUint32(8 + i * 8, id, true); ov.setUint32(12 + i * 8, off, true); out.set(chunks[id], off); off += chunks[id].length; });
  const pp = 8 + 8 * order.length;
  out[pp] = 0x50; out[pp + 1] = 0x49; out[pp + 2] = 0x4e; out[pp + 3] = 0x46;
  ov.setUint32(pp + 4, pinf.length, true);
  pinf.forEach((id, i) => ov.setInt32(pp + 8 + i * 4, id, true));
  return out;
}

/* new map from nothing (the way the mod's Plains map is made) */
function newMap(W, tilesetIdx, height, seed) {
  const H = W, rnd = rng(seed || 0x9A1215);
  const tiles = new Uint16Array(W * H);
  for (let i = 0; i < W * H; i++) { const r = rnd(), f = rnd() % 100; const fl = f < 60 ? 0 : f < 74 ? 1 : f < 88 ? 2 : 3; tiles[i] = (r & 3) | (fl << 14); }
  const heights = new Int16Array((W + 1) * (H + 1)).fill(height);
  return { order: [0, 1, 2, 3, 5], raw: {}, tileset: TILESETS[tilesetIdx], tilesetChanged: true, W, H, tiles, heights, props: [], attr: new Uint8Array(W * H), aw: W, ah: H,
    open: { w: 64, h: 64, data: new Uint8Array(4096).fill(255) }, fuel: { w: 64, h: 64, data: new Uint8Array(4096) } };
}
/* USER 2026-12-19 (Nokinsu: a 400 x 400 map crashed when a trigger removed a prop, and had an empty minimap; Keaton: "Game supports
   200x200, 320x320 and 520x520 and with the new community patch ... anything above up to 1000x1000, but nothing in between the
   vanilla sizes"): the sizes a map may have, and a resize that keeps everything where it is - cells are added on the north and
   east edges (world x / y are measured from the south-west corner), as Block (0x60) so nobody walks there; heights and ground
   tiles continue the old edge. */
const GAME_SIZES = [200, 320, 520];
const mapSizeOk = W => GAME_SIZES.includes(W) || (W > 520 && W <= 1000);
const goodMapSize = W => W <= 200 ? 200 : W <= 320 ? 320 : W <= 520 ? 520 : Math.min(1000, W);
function resizeMap(m, W2) {
  const W = m.W, H = m.H, H2 = W2, cl = (v, n) => Math.min(v, n - 1);
  const tiles = new Uint16Array(W2 * H2), heights = new Int16Array((W2 + 1) * (H2 + 1));
  for (let r = 0; r < H2; r++) for (let c = 0; c < W2; c++) tiles[r * W2 + c] = m.tiles[cl(r, H) * W + cl(c, W)];
  for (let r = 0; r <= H2; r++) for (let c = 0; c <= W2; c++) heights[r * (W2 + 1) + c] = m.heights[cl(r, H + 1) * (W + 1) + cl(c, W + 1)];
  const aw2 = Math.round(m.aw * W2 / W), ah2 = Math.round(m.ah * H2 / H), attr = new Uint8Array(aw2 * ah2).fill(0x60);
  for (let r = 0; r < m.ah; r++) attr.set(m.attr.subarray(r * m.aw, (r + 1) * m.aw), r * aw2);
  let tint = null;
  if (m.tint) tint = m.tint.map(L => { if (!L) return null; const o = new Uint8Array(3 * W2 * H2).fill(128);
    for (let r = 0; r < H2; r++) for (let c = 0; c < W2; c++) { const i = 3 * (r * W2 + c), j = 3 * (cl(r, H) * W + cl(c, W)); o[i] = L[j]; o[i + 1] = L[j + 1]; o[i + 2] = L[j + 2]; }
    return o; });
  const raw = {}; for (const k of [0, 1, 2, 3, 5]) if (m.raw[k]) raw[k] = m.raw[k];   /* the chunks sized by the map are rebuilt */
  const order = m.order.filter(id => id <= 5 && id !== 4 || (id === 4 || id === 14) && m.river);
  if (m.river) for (const k of [4, 14]) if (m.raw[k]) raw[k] = m.raw[k];
  return Object.assign({}, m, { W: W2, H: H2, tiles, heights, attr, aw: aw2, ah: ah2, tint, raw, order, riverEdited: !!m.river || m.riverEdited });
}
function rng(s) { let x = s >>> 0; return () => { x = (Math.imul(x, 1103515245) + 12345) >>> 0; return x >>> 16; }; }

/* --- .nav: the navigation mesh. Troops on orders (the computer's, or a player's officers) move their centre along it.
   Troops following a leader the player steers ignore it (K2Troop::StepFollowMovement snaps to the leader): what stops those
   is the 0x20 bit, solid ground for every soldier (K2Unit::ResolveTerrainCollision 0x58DED0; 0x08/0x10 = soft obstacles).
   So Block paints 0x60 (0x20 + 0x40), the way the shipped maps mark their cliffs; the nav is built from the 0x40 bit.
   Walkable ground = every cell without 0x40. The edges of the walkable ground are traced, smoothed a little and cut into
   short pieces; points are added on open ground; the points are triangulated in one piece (Delaunay), so neighbouring
   triangles always share whole edges (the game only links cells whose edges match corner to corner); triangles whose middle
   is on blocked ground are left out. Triangles counter-clockwise with X right and Y up (north).
   Castle walls and gates cut their own holes in the mesh at battle start (and give them back when they break or open), so the
   ground within 1 300 units of them stays in the mesh, with extra points. Returns null when nothing is blocked and there are
   no walls or gates (no file: troops go anywhere, as before). --- */
const NAV_WALLS = new Set([401, 402, 403, 424, 425, 426, 429, 430, 431, 433, 434]);
/* USER 2026-12-05 deep dive (Nokinsu: troops stuck at the castle's broken walls, going left and right). Only the intact walls
   (prop class 7, K2CastleWall: 401 425 430 434) and gates (class 8, K2CastleGate: 403 424 429 433) take the navigation mesh
   away round themselves when the battle starts (TerrainSpatial_RemoveItemsInRadius 0x595BF0: every nav triangle whose centre
   is within 1200 of the prop) and give it back when they collapse / open (K2World::RebuildNavMeshInArea 0x595A70). The broken
   walls 402 426 431 are plain props (class 28) and never do. So only round intact walls and gates may the mesh cross Block
   (to let troops through the breach later), and only where the game takes it away again at the start. */
const NAV_CUT = new Set([401, 403, 424, 425, 429, 430, 433, 434]), NAV_CUT_R = 1200, NAV_PROT_R = 1000;
const DelaunayLib = typeof Delaunator !== 'undefined' ? Delaunator : (typeof require !== 'undefined' ? require('./delaunator.js') : null);
function buildNav(m, opt) {
  opt = opt || {};
  const aw = m.aw, ah = m.ah, attr = m.attr, N = aw * ah;
  let any = m.props.some(p => NAV_WALLS.has(p.id)); for (let i = 0; i < N && !any; i++) if (attr[i] & 0x40) any = true;
  if (!any) return null;
  const cw = m.W * CELL / aw, chh = m.H * CELL / ah;
  const walk = new Uint8Array(N), prot = new Uint8Array(N), protR = new Uint8Array(N), ring = opt.ring == null ? 3 : opt.ring;
  const cuts = m.props.filter(p => NAV_CUT.has(p.id));
  /* round every castle wall, gate or broken wall the 3-cell margin below shrinks to 1 cell, so the gaps in a castle's walls stay
     open passages (Nokinsu's broken-wall gap is about 4 cells wide); only intact walls and gates also open their Block (prot) */
  for (const p of m.props) if (NAV_WALLS.has(p.id)) {
    const cut = NAV_CUT.has(p.id), R = (cut ? NAV_PROT_R : 1300) + ring * cw, R0 = cut ? NAV_PROT_R : -1, c0 = Math.max(0, Math.floor((p.x - R) / cw)), c1 = Math.min(aw - 1, Math.floor((p.x + R) / cw)), r0 = Math.max(0, Math.floor((p.y - R) / chh)), r1 = Math.min(ah - 1, Math.floor((p.y + R) / chh));
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) { const dx = (c + 0.5) * cw - p.x, dy = (r + 0.5) * chh - p.y; const d2 = dx * dx + dy * dy; if (d2 <= R * R) protR[r * aw + c] = 1; if (d2 <= R0 * R0) prot[r * aw + c] = 1; }
  }
  for (let i = 0; i < N; i++) walk[i] = (!(attr[i] & 0x40) || prot[i]) ? 1 : 0;
  /* USER 2026-12-03 (Nokinsu: Invasion troops spinning, struggling to reach him): the game's own maps wrap every solid 0x60 area
     in a soft 0x40 band about 3 cells (375) wide, so the centre of a troop on the mesh keeps its formation clear of the solid
     cells. Without it a troop slides along the wall while its soldiers keep hitting solid ground and get pushed back. The mesh
     leaves out the same band (opt.ring cells, 0 = off); castle-wall surroundings keep their ground. */
  const hard = walk.slice();   /* the real Block cells: what a triangle may not cross */
  if (ring > 0) {
    const d = new Int8Array(N).fill(-1), q = new Int32Array(N); let h = 0, t = 0;
    for (let i = 0; i < N; i++) if ((attr[i] & 0x60) === 0x60) { d[i] = 0; q[t++] = i; }
    while (h < t) { const i = q[h++], c = i % aw, r = (i - c) / aw; if (d[i] >= ring) continue;
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const C = c + dc, R = r + dr; if (C < 0 || R < 0 || C >= aw || R >= ah) continue; const j = R * aw + C; if (d[j] < 0) { d[j] = d[i] + 1; q[t++] = j; } } }
    for (let i = 0; i < N; i++) if (d[i] > 0 && (!protR[i] || d[i] <= 1)) walk[i] = 0;
  }
  /* where open ground touches only at a corner across a blocked line ([open, blocked / blocked, open]), close one of the
     two open cells, so a line painted diagonally stays a wall */
  for (let again = 1; again;) { again = 0;
    for (let r = 0; r + 1 < ah; r++) for (let c = 0; c + 1 < aw; c++) {
      const i = r * aw + c, a = walk[i], b = walk[i + 1], d = walk[i + aw], e = walk[i + aw + 1];
      if (a && e && !b && !d) { walk[prot[i] ? i + aw + 1 : i] = 0; again = 1; } else if (b && d && !a && !e) { walk[prot[i + 1] ? i + aw : i + 1] = 0; again = 1; }
    } }
  const W = (c, r) => c >= 0 && r >= 0 && c < aw && r < ah && walk[r * aw + c] === 1;
  const Wh = (c, r) => c >= 0 && r >= 0 && c < aw && r < ah && hard[r * aw + c] === 1;
  /* distance (in cells) from each walkable cell to the nearest blocked cell or the map edge */
  const dist = new Int32Array(N).fill(-1), q = new Int32Array(N); let qh = 0, qt = 0;
  for (let r = 0; r < ah; r++) for (let c = 0; c < aw; c++) { const i = r * aw + c; if (!walk[i]) { dist[i] = 0; q[qt++] = i; } else if (c === 0 || r === 0 || c === aw - 1 || r === ah - 1) { dist[i] = 1; q[qt++] = i; } }
  while (qh < qt) { const i = q[qh++], c = i % aw, r = (i - c) / aw; for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const C = c + dc, Rr = r + dr; if (C < 0 || Rr < 0 || C >= aw || Rr >= ah) continue; const j = Rr * aw + C; if (dist[j] < 0) { dist[j] = dist[i] + 1; q[qt++] = j; } } }
  /* boundary edges between walkable and blocked cells (and the map edge), walkable ground on the left */
  const VW = aw + 1, out = new Map(), add = (a, b) => { let l = out.get(a); if (!l) out.set(a, l = []); l.push(b); };
  for (let r = 0; r <= ah; r++) for (let c = 0; c < aw; c++) { const below = W(c, r - 1), above = W(c, r); if (below === above) continue; if (above) add(r * VW + c, r * VW + c + 1); else add(r * VW + c + 1, r * VW + c); }
  for (let r = 0; r < ah; r++) for (let c = 0; c <= aw; c++) { const left = W(c - 1, r), right = W(c, r); if (left === right) continue; if (right) add((r + 1) * VW + c, r * VW + c); else add(r * VW + c, (r + 1) * VW + c); }
  const loops = [];
  for (const [s0, l0] of out) while (l0.length) {
    const loop = [s0]; let v = l0.pop();
    while (v !== s0) { loop.push(v); const l = out.get(v); if (!l || !l.length) break; v = l.pop(); }
    loops.push(loop.map(k => [k % VW, (k - k % VW) / VW]));
  }
  /* the game's own meshes are coarse (13 - 200 triangles, edges mostly 1 000 - 8 000 long): with the band above the outline can
     be simplified more without reaching solid ground */
  const eps = opt.eps || (ring > 0 ? 2 : 0.9), seg = opt.seg || 8, step = opt.step || 24;
  const dp = (pts, a, b, keep) => {   /* Douglas-Peucker on pts[a..b] */
    let best = -1, bi = -1; const [ax, ay] = pts[a], [bx, by] = pts[b], L = Math.hypot(bx - ax, by - ay);
    for (let i = a + 1; i < b; i++) { const [px, py] = pts[i]; const d = L ? Math.abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L : Math.hypot(px - ax, py - ay); if (d > best) { best = d; bi = i; } }
    if (best > eps) { keep[bi] = 1; dp(pts, a, bi, keep); dp(pts, bi, b, keep); }
  };
  const P = [], seen = new Set(), put = (x, y) => { const k = Math.round(x * 8) * 1e6 + Math.round(y * 8); if (seen.has(k)) return; seen.add(k); P.push(x, y); };
  for (const lp of loops) {
    const n = lp.length; if (n < 3) continue;
    let far = 0, fd = -1; for (let i = 1; i < n; i++) { const d = Math.hypot(lp[i][0] - lp[0][0], lp[i][1] - lp[0][1]); if (d > fd) { fd = d; far = i; } }
    const pts = lp.concat([lp[0]]), keep = new Uint8Array(n + 1); keep[0] = keep[far] = keep[n] = 1; dp(pts, 0, far, keep); dp(pts, far, n, keep);
    const kp = []; for (let i = 0; i < n; i++) if (keep[i]) kp.push(pts[i]);
    for (let i = 0; i < kp.length; i++) { const [ax, ay] = kp[i], [bx, by] = kp[(i + 1) % kp.length], k = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / seg)); for (let j = 0; j < k; j++) put(ax + (bx - ax) * j / k, ay + (by - ay) * j / k); }
  }
  /* points on open ground, and closer together near walls and gates */
  for (let r = step >> 1; r < ah; r += step) for (let c = step >> 1; c < aw; c += step) if (dist[r * aw + c] >= step >> 1) put(c + 0.5, r + 0.5);
  for (let r = 1; r < ah; r += 3) for (let c = 1; c < aw; c += 3) if (prot[r * aw + c] && dist[r * aw + c] >= 2) put(c + 0.5, r + 0.5);
  /* every boundary corner at full detail, by cell, to put back where a triangle crosses blocked ground */
  const raw = new Map(); for (const lp of loops) for (const [x, y] of lp) { const k = Math.min(ah - 1, y) * aw + Math.min(aw - 1, x); let l = raw.get(k); if (!l) raw.set(k, l = []); l.push(x, y); }
  const crosses = (ax, ay, bx, by, cx, cy) => {   /* does the triangle cut through blocked ground, or cover much of it? */
    const mx = (ax + bx + cx) / 3, my = (ay + by + cy) / 3, s = 0.97, pts = [[ax, ay], [bx, by], [cx, cy]].map(([x, y]) => [mx + (x - mx) * s, my + (y - my) * s]);
    for (let e = 0; e < 3; e++) {   /* an edge that goes from open ground over blocked ground and back onto open ground */
      const [x0, y0] = pts[e], [x1, y1] = pts[(e + 1) % 3], k = Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 4) + 1; let st = 0;
      for (let j = 0; j <= k; j++) { const w = Wh(Math.floor(x0 + (x1 - x0) * j / k), Math.floor(y0 + (y1 - y0) * j / k)); if (st === 0 && w) st = 1; else if (st === 1 && !w) st = 2; else if (st === 2 && w) return true; }
    }
    const c0 = Math.floor(Math.min(ax, bx, cx)), c1 = Math.floor(Math.max(ax, bx, cx)), r0 = Math.floor(Math.min(ay, by, cy)), r1 = Math.floor(Math.max(ay, by, cy));
    let nb = 0; const area = Math.abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) / 2;
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) { if (Wh(c, r)) continue; const px = c + 0.5, py = r + 0.5; const s1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax), s2 = (cx - bx) * (py - by) - (cy - by) * (px - bx), s3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx); if ((s1 > 0 && s2 > 0 && s3 > 0) || (s1 < 0 && s2 < 0 && s3 < 0)) nb++; }
    return nb > 2 && nb > area * 0.08;
  };
  let tri, keepT;
  for (let pass = 0; ; pass++) {
    tri = new DelaunayLib(Float64Array.from(P)).triangles; keepT = []; let added = 0;
    for (let t = 0; t < tri.length; t += 3) {
      const a = tri[t], b = tri[t + 1], c = tri[t + 2], ax = P[2 * a], ay = P[2 * a + 1], bx = P[2 * b], by = P[2 * b + 1], cx = P[2 * c], cy = P[2 * c + 1];
      if (!W(Math.floor((ax + bx + cx) / 3), Math.floor((ay + by + cy) / 3))) continue;
      if (pass < 16 && crosses(ax, ay, bx, by, cx, cy)) {
        let bd = 0, bpx = 0, bpy = 0;
        const c0 = Math.max(0, Math.floor(Math.min(ax, bx, cx)) - 1), c1 = Math.min(aw - 1, Math.floor(Math.max(ax, bx, cx)) + 1), r0 = Math.max(0, Math.floor(Math.min(ay, by, cy)) - 1), r1 = Math.min(ah - 1, Math.floor(Math.max(ay, by, cy)) + 1);
        for (let r = r0; r <= r1; r++) for (let cc = c0; cc <= c1; cc++) { const l = raw.get(r * aw + cc); if (l) for (let i = 0; i < l.length; i += 2) { const px = l[i], py = l[i + 1];
          const s1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax), s2 = (cx - bx) * (py - by) - (cy - by) * (px - bx), s3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx);
          if ((s1 >= 0 && s2 >= 0 && s3 >= 0) || (s1 <= 0 && s2 <= 0 && s3 <= 0)) { const d = Math.min(Math.hypot(px - ax, py - ay), Math.hypot(px - bx, py - by), Math.hypot(px - cx, py - cy)); if (d > bd) { bd = d; bpx = px; bpy = py; } } } }
        if (bd > 0.5) { const n0 = P.length; put(bpx, bpy); if (P.length > n0) added++; }
      }
      keepT.push(a, b, c);
    }
    if (!added) break;
  }
  const vid = new Int32Array(P.length / 2).fill(-1), V = [], T = [];
  /* a triangle over Block that only the wall / gate exception made walkable must be one the game removes at the start
     (centre within 1200 of that wall or gate), else troops would be routed over solid ground for the whole battle */
  const overProt = (a, b, c) => {
    const ax = P[2 * a], ay = P[2 * a + 1], bx = P[2 * b], by = P[2 * b + 1], cx = P[2 * c], cy = P[2 * c + 1];
    const c0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))), c1 = Math.min(aw - 1, Math.floor(Math.max(ax, bx, cx))), r0 = Math.max(0, Math.floor(Math.min(ay, by, cy))), r1 = Math.min(ah - 1, Math.floor(Math.max(ay, by, cy)));
    let hit = false;
    for (let r = r0; r <= r1 && !hit; r++) for (let cc = c0; cc <= c1 && !hit; cc++) {
      const i = r * aw + cc; if (!prot[i] || !(attr[i] & 0x40)) continue;
      const px = cc + 0.5, py = r + 0.5, s1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax), s2 = (cx - bx) * (py - by) - (cy - by) * (px - bx), s3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx);
      if ((s1 >= 0 && s2 >= 0 && s3 >= 0) || (s1 <= 0 && s2 <= 0 && s3 <= 0)) hit = true;
    }
    if (!hit) return false;
    const mx = (ax + bx + cx) / 3 * cw, my = (ay + by + cy) / 3 * chh;
    return !cuts.some(p => Math.hypot(p.x - mx, p.y - my) < NAV_CUT_R - 50);
  };
  for (let t = 0; t < keepT.length; t += 3) {
    const a = keepT[t], b = keepT[t + 1], c = keepT[t + 2];
    const ar = (P[2 * b] - P[2 * a]) * (P[2 * c + 1] - P[2 * a + 1]) - (P[2 * b + 1] - P[2 * a + 1]) * (P[2 * c] - P[2 * a]);
    if (Math.abs(ar) < 1e-6) continue;
    if (cuts.length && overProt(a, b, c)) continue;
    const ids = (ar > 0 ? [a, b, c] : [a, c, b]).map(i => { if (vid[i] < 0) { vid[i] = V.length; V.push([P[2 * i] * cw, P[2 * i + 1] * chh]); } return vid[i]; });
    T.push(ids);
  }
  /* leave out stray bits of 1 – 3 triangles cut off from everything else (slivers in corners); real plateaus have many */
  { const par = T.map((_, i) => i), f = x => { while (par[x] !== x) x = par[x] = par[par[x]]; return x; }, E = new Map();
    T.forEach((t, i) => { for (let k = 0; k < 3; k++) { const a = t[k], b = t[(k + 1) % 3], key = a < b ? a * 1e6 + b : b * 1e6 + a; if (E.has(key)) par[f(i)] = f(E.get(key)); else E.set(key, i); } });
    const n = new Map(); T.forEach((_, i) => { const r = f(i); n.set(r, (n.get(r) || 0) + 1); });
    const keep = T.filter((_, i) => n.get(f(i)) >= 4);
    if (keep.length < T.length && keep.length) { const map = new Int32Array(V.length).fill(-1), V2 = []; T.length = 0;
      for (const t of keep) T.push(t.map(i => { if (map[i] < 0) { map[i] = V2.length; V2.push(V[i]); } return map[i]; }));
      V.length = 0; V.push(...V2); } }
  const o = 8 + 12 * V.length, bytes = new Uint8Array(o + 12 * T.length), dv = new DataView(bytes.buffer);
  dv.setUint32(0, V.length, true); dv.setUint32(4, T.length, true);
  V.forEach(([x, y], i) => { dv.setFloat32(8 + i * 12, x, true); dv.setFloat32(12 + i * 12, 0, true); dv.setFloat32(16 + i * 12, y, true); });
  T.forEach((t, i) => { for (let k = 0; k < 3; k++) dv.setUint32(o + i * 12 + k * 4, t[k], true); });
  bytes.counts = { V: V.length, T: T.length };
  return bytes;
}

/* ground height at a world point (two triangles per cell, rows north-first) */
const propHeight = (m, p) => groundHeight(m, p.x, p.y) + (p.lift || 0);
function groundHeight(m, x, y) {
  const W = m.W, H = m.H;
  let fx = x / CELL, fr = H - y / CELL;
  fx = Math.max(0, Math.min(W - 1e-3, fx)); fr = Math.max(0, Math.min(H - 1e-3, fr));
  const c = Math.floor(fx), r = Math.floor(fr), u = fx - c, v = fr - r, s = W + 1;
  const h00 = m.heights[r * s + c], h10 = m.heights[r * s + c + 1], h01 = m.heights[(r + 1) * s + c], h11 = m.heights[(r + 1) * s + c + 1];
  return u + v <= 1 ? h00 + (h10 - h00) * u + (h01 - h00) * v : h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v);
}

/* chunks 3 and 5 from the forest bit, after forest edits */
function rebuildForestGrids(m) {
  const W = m.W, H = m.H;
  for (const g of [m.open, m.fuel]) if (!g) return;
  const n = 64, share = new Float32Array(n * n), cnt = new Float32Array(n * n);
  for (let r = 0; r < m.ah; r++) for (let c = 0; c < m.aw; c++) {
    const k = Math.min(n - 1, Math.floor(r * n / m.ah)) * n + Math.min(n - 1, Math.floor(c * n / m.aw));
    cnt[k]++; if (m.attr[r * m.aw + c] & 0x80) share[k]++;
  }
  for (let k = 0; k < n * n; k++) {
    const f = cnt[k] ? share[k] / cnt[k] : 0;
    if (m.open.w === n && m.open.h === n) m.open.data[k] = Math.round(255 - 204 * f);
    if (m.fuel.w === n && m.fuel.h === n) { if (f >= 0.5) m.fuel.data[k] = 255; else if (m.fuel.data[k] === 255) m.fuel.data[k] = 0; }
  }
}

/* --- .stg: full model (header, troops, areas, variables, triggers, briefing troops), rebuilt byte for byte --- */
const TROOP_SZ = 0x224, RECT_SZ = 0x54;
function decName(b) { let e = b.indexOf(0); if (e < 0) e = b.length; try { return new TextDecoder('euc-kr').decode(b.subarray(0, e)); } catch (_) { return String.fromCharCode(...b.subarray(0, e)); } }
function troopFromRaw(raw, idx) {
  const v = new DataView(raw.buffer, raw.byteOffset, TROOP_SZ);
  return { raw, idx, name: decName(raw.subarray(0, 32)), id: v.getInt32(0x20, true), player: raw[0x24], control: raw[0x25], start: raw[0x26],
    x: v.getFloat32(0x48, true), y: v.getFloat32(0x4c, true), dir: raw[0x50], job: v.getInt32(0x1c4, true), unit: v.getInt16(0x194, true),
    w: v.getInt32(0x198, true), d: v.getInt32(0x19c, true), leader: raw[0x58], level: raw[0x5b] };
}
function refreshTroop(t) { const n = troopFromRaw(t.raw, t.idx); for (const k of ['name', 'id', 'player', 'control', 'start', 'job', 'unit', 'w', 'd', 'leader', 'level']) t[k] = n[k]; }
function parseStg(buf) {
  const u8 = new Uint8Array(buf).slice(), dv = new DataView(u8.buffer);
  const need = n => { if (p + n > u8.length) throw new Error('Stage file ends too early (at byte ' + p + ').'); };
  if (u8.length < 0x250 || dv.getInt32(0, true) !== 0x3e9) throw new Error('This is not a Kingdom Under Fire stage file (version 1001 expected).');
  let p = 0x248;
  const head = u8.slice(0, 0x248);
  need(4); const T = dv.getUint32(p, true); p += 4; need(T * TROOP_SZ);
  const troops = [];
  for (let i = 0; i < T; i++, p += TROOP_SZ) troops.push(troopFromRaw(u8.slice(p, p + TROOP_SZ), i));
  need(4); const R = dv.getUint32(p, true); p += 4; need(R * RECT_SZ);
  const rects = [];
  for (let i = 0; i < R; i++, p += RECT_SZ) {
    const raw = u8.slice(p, p + RECT_SZ), v = new DataView(raw.buffer);
    rects.push({ raw, name: decName(raw.subarray(0, 64)), id: v.getInt32(0x40, true), l: v.getFloat32(0x44, true), t: v.getFloat32(0x48, true), r: v.getFloat32(0x4c, true), b: v.getFloat32(0x50, true) });
  }
  const value = () => {
    need(4); const t = dv.getInt32(p, true); p += 4;
    if (t === 2) { need(4); const n = dv.getUint32(p, true); need(4 + n); const s = u8.slice(p + 4, p + 4 + n); p += 4 + n; return { t, s }; }
    if (t === 0 || t === 1 || t === 3) { need(4); const b = u8.slice(p, p + 4); p += 4; return { t, b }; }
    return { t };
  };
  const vStart = p; need(4); const V = dv.getUint32(p, true); p += 4;
  const varList = [];
  for (let i = 0; i < V; i++) { need(68); const h = u8.slice(p, p + 68); p += 68; varList.push({ h, name: decName(h.subarray(0, 64)), id: new DataView(h.buffer).getInt32(64, true), v: value() }); }
  const vars = u8.slice(vStart, p);
  need(4); const G = dv.getUint32(p, true); p += 4;
  const groups = [];
  const call = () => { need(8); const code = dv.getInt32(p, true), n = dv.getUint32(p + 4, true); p += 8; const params = []; for (let k = 0; k < n; k++) params.push(value()); return { code, params }; };
  for (let g = 0; g < G; g++) {
    need(8); const gid = dv.getInt32(p, true), TC = dv.getUint32(p + 4, true); p += 8;
    const triggers = [];
    for (let t = 0; t < TC; t++) {
      need(72); const name = u8.slice(p, p + 64), id = dv.getInt32(p + 64, true); p += 68;
      const nc = dv.getUint32(p, true); p += 4; const conds = []; for (let k = 0; k < nc; k++) conds.push(call());
      need(4); const na = dv.getUint32(p, true); p += 4; const acts = []; for (let k = 0; k < na; k++) acts.push(call());
      triggers.push({ name, id, conds, acts });
    }
    groups.push({ id: gid, triggers });
  }
  let tail = u8.slice(p), texts = [], mission;
  /* test 37: "custom mission" mark (the game lists the map under Missions): u32 flags (bit 0) + "BFBM", the very last bytes */
  if (tail.length >= 8 && String.fromCharCode(...tail.subarray(tail.length - 4)) === 'BFBM') {
    mission = !!(new DataView(tail.buffer, tail.byteOffset, tail.length).getUint32(tail.length - 8, true) & 1); tail = tail.slice(0, tail.length - 8);
  }
  /* 2026-12-07: the map's own story lines, kept after the end of the stage data (the game's loader reads the sections in order
     and never looks further). Footer: lines (NUL-terminated, Latin-1), u32 count, u32 bytes of the lines, "BFBT". Our patched
     game shows line k as text id 60000 + k. */
  if (tail.length >= 12 && String.fromCharCode(...tail.subarray(tail.length - 4)) === 'BFBT') {
    const tv = new DataView(tail.buffer, tail.byteOffset, tail.length), cnt = tv.getUint32(tail.length - 12, true), len = tv.getUint32(tail.length - 8, true);
    if (len + 12 <= tail.length && cnt <= 1000) {
      const blk = tail.subarray(tail.length - 12 - len, tail.length - 12); let q = 0;
      for (let k = 0; k < cnt && q < blk.length; k++) { let e = blk.indexOf(0, q); if (e < 0) e = blk.length; texts.push(String.fromCharCode(...blk.subarray(q, e))); q = e + 1; }
      tail = tail.slice(0, tail.length - 12 - len);
    }
  }
  const str = o => { let s = ''; for (let i = 0; i < 64 && u8[o + i]; i++) s += String.fromCharCode(u8[o + i]); return s; };
  /* sky and lighting (stage header = the game's StageConfig after the 4-byte version: LIGHTSETNAME at +0x11C, SKYBOXNAME at +0x15C,
     64 bytes each; StageConfig_InitDefaults 0x516460). The sky model sits round the battlefield; the .set file holds the light, fog
     and colour of the scene. Both files are in every game install (Data), so a map only names them. */
  return { head, troops, rects, vars, varList, texts, mission, groups, tail, mapName: str(0x20), miniName: str(0x60), playerType: Array.from(u8.subarray(8, 16)), light: str(0x120), sky: str(0x160) };
}
const pInt = v => new DataView(v.b.buffer, v.b.byteOffset, 4).getInt32(0, true);
const mkInt = n => { const b = new Uint8Array(4); new DataView(b.buffer).setInt32(0, n, true); return { t: 0, b }; };
function setPInt(v, n) { if (!v.b) { v.t = 0; v.b = new Uint8Array(4); } new DataView(v.b.buffer, v.b.byteOffset, 4).setInt32(0, n, true); }
function buildStg(s, mapName, miniName) {
  const parts = [], u32 = n => { const b = new Uint8Array(4); new DataView(b.buffer).setUint32(0, n >>> 0, true); return b; }, i32 = n => { const b = new Uint8Array(4); new DataView(b.buffer).setInt32(0, n, true); return b; };
  const head = s.head.slice();
  const put = (o, str) => { for (let i = 0; i < 64; i++) head[o + i] = i < str.length ? str.charCodeAt(i) : 0; };
  if (mapName && mapName !== s.mapName) put(0x20, mapName);
  if (miniName && miniName !== s.miniName) put(0x60, miniName);
  const hstr = o => { let r = ''; for (let i = 0; i < 64 && s.head[o + i]; i++) r += String.fromCharCode(s.head[o + i]); return r; };
  if (s.light && s.light !== hstr(0x120)) put(0x120, s.light);
  if (s.sky && s.sky !== hstr(0x160)) put(0x160, s.sky);
  parts.push(head, u32(s.troops.length));
  for (const t of s.troops) {
    const r = t.raw.slice(), v = new DataView(r.buffer);
    v.setFloat32(0x48, t.x, true); v.setFloat32(0x4c, t.y, true); r[0x50] = t.dir & 7;
    parts.push(r);
  }
  parts.push(u32(s.rects.length));
  for (const a of s.rects) {
    const r = a.raw.slice(), v = new DataView(r.buffer);
    const l = Math.min(a.l, a.r), rr = Math.max(a.l, a.r), t = Math.min(a.t, a.b), b = Math.max(a.t, a.b);
    v.setFloat32(0x44, l, true); v.setFloat32(0x48, t, true); v.setFloat32(0x4c, rr, true); v.setFloat32(0x50, b, true);
    parts.push(r);
  }
  const val = x => { parts.push(i32(x.t)); if (x.t === 2) { parts.push(u32(x.s.length), x.s); } else if (x.b) parts.push(x.b); };
  if (s.varList) { parts.push(u32(s.varList.length)); for (const v of s.varList) { parts.push(v.h); val(v.v); } } else parts.push(s.vars);
  parts.push(u32(s.groups.length));
  const callOut = c => { parts.push(i32(c.code), u32(c.params.length)); c.params.forEach(val); };
  for (const g of s.groups) {
    parts.push(i32(g.id), u32(g.triggers.length));
    for (const t of g.triggers) { parts.push(t.name, i32(t.id), u32(t.conds.length)); t.conds.forEach(callOut); parts.push(u32(t.acts.length)); t.acts.forEach(callOut); }
  }
  parts.push(s.tail);
  if (s.texts && s.texts.length) {
    const bytes = []; for (const t of s.texts) { for (let i = 0; i < t.length && i < 300; i++) { const c = t.charCodeAt(i); bytes.push(c < 256 ? c : 63); } bytes.push(0); }
    parts.push(new Uint8Array(bytes), u32(s.texts.length), u32(bytes.length), new Uint8Array([66, 70, 66, 84]));
  }
  if (s.mission) parts.push(u32(1), new Uint8Array([66, 70, 66, 77]));
  const out = new Uint8Array(parts.reduce((n, x) => n + x.length, 0)); let o = 0;
  for (const x of parts) { out.set(x, o); o += x.length; }
  return out;
}
/* --- triggers (2026-12-07, Map Forge Triggers panel) --- */
const TEXT_BASE = 60000;
const mkFloat = x => { const b = new Uint8Array(4); new DataView(b.buffer).setFloat32(0, x, true); return { t: 1, b }; };
const mkStr = str => { const s = new Uint8Array(str.length + 1); for (let i = 0; i < str.length; i++) s[i] = str.charCodeAt(i) & 255; return { t: 2, s }; };
const pFloat = v => v.b ? new DataView(v.b.buffer, v.b.byteOffset, 4).getFloat32(0, true) : 0;
const pStr = v => v.s ? String.fromCharCode(...v.s.subarray(0, Math.max(0, v.s.indexOf(0) < 0 ? v.s.length : v.s.indexOf(0)))) : '';
const pVal = v => v.t === 2 ? pStr(v) : v.t === 1 ? pFloat(v) : v.b ? pInt(v) : 0;
const name64 = str => { const b = new Uint8Array(64); for (let i = 0; i < Math.min(63, str.length); i++) b[i] = str.charCodeAt(i) & 255; return b; };
function trigList(s) { if (!s.groups.length) s.groups.push({ id: 0, triggers: [] }); return s.groups[0].triggers; }
function newTrigger(s, name) {
  const list = trigList(s), id = s.groups.reduce((a, g) => Math.max(a, ...g.triggers.map(t => t.id)), 0) + 1;
  const t = { name: name64(name), id, conds: [], acts: [] }; list.push(t); return t;
}
function addVar(s, name, init) {
  if (!s.varList) throw new Error('This stage file has no variable list.');
  const id = s.varList.reduce((a, v) => Math.max(a, v.id), 0) + 1, h = new Uint8Array(68);
  h.set(name64(name)); new DataView(h.buffer).setInt32(64, id, true);
  s.varList.push({ h, name, id, v: mkInt(init | 0) }); return id;
}
function renameVar(v, name) { v.h.fill(0, 0, 64); v.h.set(name64(name)); v.name = name; }
/* a call with parameters of the right stored types (defs from triggerdefs.js: p = [{t: 'i'|'f'|'s'}]) */
function newCall(def, vals) { return { code: def.code, params: def.p.map((p, i) => { const x = vals && vals[i] !== undefined ? vals[i] : (p.t === 's' ? '' : 0); return p.t === 'f' ? mkFloat(+x) : p.t === 's' ? mkStr(String(x)) : mkInt(x | 0); }) }; }
function setParam(call, i, t, x) { call.params[i] = t === 'f' ? mkFloat(+x) : t === 's' ? mkStr(String(x)) : mkInt(Math.round(+x) | 0); }

/* Invasion waves: actions 183 (wave count), 184 (spawn areas + max troops), 185 (wave lines) */
function waveModel(s) {
  const lines = [], w = { begin: null, param: null, lines };
  for (const g of s.groups) for (const t of g.triggers) for (const c of t.acts) {
    if (c.code === 183 && !w.begin) w.begin = c;
    else if (c.code === 184 && !w.param) w.param = c;
    else if (c.code === 185 && c.params.length === 14) lines.push({ call: c, trig: t });
  }
  return w;
}
const lineGet = l => ({ troops: l.call.params.slice(0, 10).map(pInt).filter(x => x !== -1), ai: pInt(l.call.params[10]), from: pInt(l.call.params[11]), to: pInt(l.call.params[12]), level: pInt(l.call.params[13]) });
function lineSet(l, o) {
  const P = l.call.params;
  if (o.troops) for (let i = 0; i < 10; i++) setPInt(P[i], i < o.troops.length ? o.troops[i] : -1);
  if (o.ai != null) setPInt(P[10], o.ai); if (o.from != null) setPInt(P[11], o.from); if (o.to != null) setPInt(P[12], o.to); if (o.level != null) setPInt(P[13], o.level);
}
function addWaveLine(s, w, o) {
  const last = w.lines[w.lines.length - 1];
  const call = { code: 185, params: Array.from({ length: 14 }, () => mkInt(-1)) };
  const l = { call, trig: last ? last.trig : null };
  if (!l.trig) { const t = s.groups[0] && s.groups[0].triggers[0]; if (!t) throw new Error('This stage file has no trigger to hold wave lines.'); l.trig = t; }
  const acts = l.trig.acts, at = last ? acts.indexOf(last.call) + 1 : acts.length;
  acts.splice(at, 0, call);
  lineSet(l, { troops: [], ai: 1, from: 1, to: 1, level: 1, ...o });
  w.lines.push(l);
  return l;
}
function removeWaveLine(w, l) { const a = l.trig.acts, i = a.indexOf(l.call); if (i >= 0) a.splice(i, 1); w.lines.splice(w.lines.indexOf(l), 1); }
/* 2026-12-07 (Nokinsu's 20-wave Camp Ambush: the next wave came before the last one was beaten; his new troops had ids up to
   ~380): the game's Invasion code only looks at troop ids below 230 when a wave starts (0x54A840 - higher ids never come), and
   "every enemy troop beaten" (condition 20, the wave-end check) does not count ids 200 and up. New troops therefore take a free id
   below 200 that no trigger names (first parameter of any action or condition, or a wave group), counting down from 199. */
function scriptRefIds(s) {
  const r = new Set();
  for (const g of s.groups) for (const t of g.triggers) for (const c of [...t.conds, ...t.acts]) {
    if (c.code === 185 && c.params.length === 14) { for (let i = 0; i < 10; i++) { const p = c.params[i]; if (p && p.t === 0 && p.b) r.add(pInt(p)); } continue; }
    const p = c.params[0]; if (p && p.t === 0 && p.b) r.add(pInt(p));
  }
  return r;
}
function freeTroopId(s, taken) {
  const used = new Set(s.troops.map(t => t.id)), refs = scriptRefIds(s);
  for (let id = 199; id >= 0; id--) if (!used.has(id) && !refs.has(id) && !(taken && taken.has(id))) return id;
  return Math.max(s.troops.reduce((m, t) => Math.max(m, t.id), 0), taken ? Math.max(0, ...taken) : 0) + 1;
}
/* wave troops with id 200 or more get a free id below 200 (their wave groups follow); troops some other trigger also names keep theirs */
function renumberWaveTroops(s) {
  const w = waveModel(s), byId = new Map(s.troops.map(t => [t.id, t])), other = new Set(), taken = new Set(), map = new Map();
  for (const g of s.groups) for (const t of g.triggers) for (const c of [...t.conds, ...t.acts]) {
    if (c.code === 185) continue;
    const p = c.params[0]; if (p && p.t === 0 && p.b) other.add(pInt(p));
  }
  let left = 0;
  const ids = new Set(); for (const l of w.lines) for (const id of lineGet(l).troops) ids.add(id);
  for (const id of [...ids].sort((a, b) => a - b)) {
    if (id < 200 || !byId.has(id)) continue;
    if (other.has(id)) { left++; continue; }
    const nid = freeTroopId(s, taken);
    if (nid >= 200) { left++; continue; }
    taken.add(nid); map.set(id, nid);
  }
  for (const [o, n] of map) { const t = byId.get(o); new DataView(t.raw.buffer, t.raw.byteOffset).setInt32(0x20, n, true); refreshTroop(t); }
  for (const l of w.lines) { const g = lineGet(l); if (g.troops.some(x => map.has(x))) lineSet(l, { troops: g.troops.map(x => map.has(x) ? map.get(x) : x) }); }
  return { moved: map.size, left };
}
/* The battle's real length is in the script, not in ACT_INVASION_BEGIN (183 - 8_Ruin and 9_IceStorm both say 50 and run 29 waves):
   the triggers compare the variable WaveNum with E-2 (start the countdown), E-1 (start a wave; "last wave": WaveNum = E) and E
   ("mission over" when every enemy is beaten). Waves 1 .. E-1 bring troops; E = 30 in both shipped maps. */
function varIdByName(s, name) {
  if (s.varList) { const v = s.varList.find(x => x.name.toLowerCase() === name.toLowerCase()); return v ? v.id : -1; }
  const b = s.vars; if (!b || b.length < 4) return -1;
  const dv = new DataView(b.buffer, b.byteOffset, b.length), n = dv.getUint32(0, true); let p = 4;
  for (let i = 0; i < n && p + 72 <= b.length; i++) {
    let nm = ''; for (let k = 0; k < 32 && b[p + k]; k++) nm += String.fromCharCode(b[p + k]);
    const id = dv.getInt32(p + 64, true), t = dv.getInt32(p + 68, true); p += 72;
    if (t === 2) { if (p + 4 > b.length) break; p += 4 + dv.getUint32(p, true); } else p += 4;
    if (nm.toLowerCase() === name.toLowerCase()) return id;
  }
  return -1;
}
function waveConds(s, wid) {
  const r = [];
  for (const g of s.groups) for (const t of g.triggers) for (const c of t.conds) if (c.code === 19 && c.params.length >= 2 && c.params[0].b && c.params[1].b && pInt(c.params[0]) === wid) r.push(c);
  return r;
}
function waveEnd(s) {
  const wid = varIdByName(s, 'WaveNum'); if (wid < 0) return null;
  let end = 0; for (const c of waveConds(s, wid)) end = Math.max(end, pInt(c.params[1]));
  return end >= 3 ? { wid, end } : null;
}
function setWaveCount(s, n) {   /* n = waves that bring troops; the script's end becomes n + 1 */
  const e = waveEnd(s); if (!e || n < 2) return false;
  const d = n + 1 - e.end;
  for (const c of waveConds(s, e.wid)) { const v = pInt(c.params[1]); if (v >= e.end - 2) setPInt(c.params[1], v + d); }
  const w = waveModel(s); if (w.begin) setPInt(w.begin.params[0], n);
  return true;
}
function addTroop(s, from, name) {
  const raw = from.raw.slice(), v = new DataView(raw.buffer);
  const id = freeTroopId(s);
  v.setInt32(0x20, id, true);
  if (name != null) { const b = new Uint8Array(32); const enc = new TextEncoder().encode(name).subarray(0, 31); b.set(enc); raw.set(b, 0); }
  const t = troopFromRaw(raw, s.troops.length); s.troops.push(t); return t;
}
function copyTroopKind(dst, src) {   /* everything but name, id, side, start flags, position, facing and arrival area */
  const keep = dst.raw.slice(), r = src.raw.slice();
  r.set(keep.subarray(0, 0x28), 0); r.set(keep.subarray(0x48, 0x51), 0x48); r[0xA0] = keep[0xA0];   /* and where it arrives */
  dst.raw = r; refreshTroop(dst);
}
/* --- DDS DXT1 (minimap) --- */
function c565(c) { return [((c >> 11) & 31) * 255 / 31 | 0, ((c >> 5) & 63) * 255 / 63 | 0, (c & 31) * 255 / 31 | 0]; }
function decodeDDS(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (u8.length < 128 || dv.getUint32(0, true) !== 0x20534444) throw new Error('Not a DDS picture.');
  const h = dv.getUint32(12, true), w = dv.getUint32(16, true), four = dv.getUint32(84, true);
  if (four !== 0x31545844) throw new Error('Only DXT1 minimaps are supported.');
  const out = new Uint8ClampedArray(w * h * 4); let o = 128;
  for (let by = 0; by < h / 4; by++) for (let bx = 0; bx < w / 4; bx++, o += 8) {
    const a = dv.getUint16(o, true), b = dv.getUint16(o + 2, true), bits = dv.getUint32(o + 4, true);
    const ca = c565(a), cb = c565(b), pal = [ca, cb];
    if (a > b) { pal.push(ca.map((v, i) => (2 * v + cb[i]) / 3 | 0), ca.map((v, i) => (v + 2 * cb[i]) / 3 | 0)); }
    else { pal.push(ca.map((v, i) => (v + cb[i]) / 2 | 0), [0, 0, 0]); }
    for (let k = 0; k < 16; k++) {
      const c = pal[(bits >>> (2 * k)) & 3], px = bx * 4 + (k & 3), py = by * 4 + (k >> 2), q = (py * w + px) * 4;
      out[q] = c[0]; out[q + 1] = c[1]; out[q + 2] = c[2]; out[q + 3] = 255;
    }
  }
  return { w, h, rgba: out };
}
function to565(r, g, b) { return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3); }
function encodeDDS(rgba, w, h) {
  const out = new Uint8Array(128 + (w / 4) * (h / 4) * 8), dv = new DataView(out.buffer);
  const H32 = [0x20534444, 124, 0x81007, h, w, w * h / 2];
  H32.forEach((v, i) => dv.setUint32(i * 4, v, true));
  dv.setUint32(76, 32, true); dv.setUint32(80, 4, true); dv.setUint32(84, 0x31545844, true); dv.setUint32(108, 0x1000, true);
  let o = 128;
  for (let by = 0; by < h / 4; by++) for (let bx = 0; bx < w / 4; bx++, o += 8) {
    let lo = 1e9, hi = -1, cl = null, ch = null; const px = [];
    for (let k = 0; k < 16; k++) {
      const q = ((by * 4 + (k >> 2)) * w + bx * 4 + (k & 3)) * 4, c = [rgba[q], rgba[q + 1], rgba[q + 2]], l = c[0] * 3 + c[1] * 6 + c[2];
      px.push(c); if (l < lo) { lo = l; cl = c; } if (l > hi) { hi = l; ch = c; }
    }
    let a = to565(...ch), b = to565(...cl);
    if (a === b) { dv.setUint16(o, a, true); dv.setUint16(o + 2, b, true); dv.setUint32(o + 4, 0, true); continue; }
    if (a < b) { const t = a; a = b; b = t; }
    const ca = c565(a), cb = c565(b), pal = [ca, cb, ca.map((v, i) => (2 * v + cb[i]) / 3), ca.map((v, i) => (v + 2 * cb[i]) / 3)];
    let bits = 0;
    for (let k = 0; k < 16; k++) {
      let best = 0, bd = 1e9;
      for (let j = 0; j < 4; j++) { const d = (px[k][0] - pal[j][0]) ** 2 + (px[k][1] - pal[j][1]) ** 2 + (px[k][2] - pal[j][2]) ** 2; if (d < bd) { bd = d; best = j; } }
      bits |= best << (2 * k);
    }
    dv.setUint16(o, a, true); dv.setUint16(o + 2, b, true); dv.setUint32(o + 4, bits >>> 0, true);
  }
  return out;
}

/* --- zip (stored) --- */
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function makeZip(files) {
  const enc = new TextEncoder(), parts = [], cent = []; let off = 0;
  for (const f of files) {
    const name = enc.encode(f.name), crc = crc32(f.data), lh = new Uint8Array(30 + name.length), v = new DataView(lh.buffer);
    v.setUint32(0, 0x04034b50, true); v.setUint16(4, 20, true); v.setUint16(8, 0, true); v.setUint16(10, 0, true); v.setUint16(12, 0x21, true);
    v.setUint32(14, crc, true); v.setUint32(18, f.data.length, true); v.setUint32(22, f.data.length, true); v.setUint16(26, name.length, true); lh.set(name, 30);
    const ch = new Uint8Array(46 + name.length), cv = new DataView(ch.buffer);
    cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true); cv.setUint16(14, 0x21, true);
    cv.setUint32(16, crc, true); cv.setUint32(20, f.data.length, true); cv.setUint32(24, f.data.length, true); cv.setUint16(28, name.length, true); cv.setUint32(42, off, true); ch.set(name, 46);
    parts.push(lh, f.data); cent.push(ch); off += lh.length + f.data.length;
  }
  const cs = cent.reduce((s, c) => s + c.length, 0), end = new Uint8Array(22), ev = new DataView(end.buffer);
  ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, files.length, true); ev.setUint16(10, files.length, true); ev.setUint32(12, cs, true); ev.setUint32(16, off, true);
  const all = new Uint8Array(off + cs + 22); let p = 0;
  for (const x of parts.concat(cent, [end])) { all.set(x, p); p += x.length; }
  return all;
}
if (typeof module !== 'undefined') module.exports = { tintRle, tintUnrle, parseTint, buildTint, tintAt, tintLayerOf, TINT_ID, VEG_IDS, parseMap, buildMap, buildNav, parseRiver, riverFacing, riverDrawOrder, riverShapeProblem, resample, riverOutline, riverMask, insidePoly, riverBanks, newMap, parseStg, buildStg, waveModel, lineGet, lineSet, addWaveLine, removeWaveLine, addTroop, copyTroopKind, freeTroopId, renumberWaveTroops, waveEnd, setWaveCount, varIdByName, TEXT_BASE, mkFloat, mkStr, pFloat, pStr, pVal, name64, trigList, newTrigger, addVar, renameVar, newCall, setParam, decodeDDS, encodeDDS, makeZip, groundHeight, propHeight, rebuildForestGrids, tilesetIndex, crc32 };
