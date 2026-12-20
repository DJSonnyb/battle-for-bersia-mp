/* ===== Bersia Map Forge app ===== */
const $ = id => document.getElementById(id);
const BASE_COL = [[196,170,120],[96,132,62],[66,92,52],[112,92,64],[222,230,236],[120,56,60],[110,140,90],[70,104,58],[90,52,40]];
const PLAYER_COL = ['#e8c35a','#5aa9e8','#7bd389','#d98ae0','#e8735a','#9ad0d0','#c9b38a','#b0b0b0'];
const PTYPE = ['empty slot','human player','human player','computer enemy','computer ally','computer, neutral'];
/* 2026-12-07 (USER: "there is never allied AI for human players" in Invasion; "we never get troops later"): IceStorm's player 4 /
   Ruin's player 3 share the players' team but never fight - every troop of theirs starts hidden and the script would hand it to
   a player ("Troop changes side") once the player's P<n>exp passes 200, 300, 400 ... P<n>exp grows by 16-22 per enemy troop the
   player wipes out (condition 61) - always false on PC until test 37, which makes it work in default (variant-free) Invasion.
   Such a slot is labelled as what it is; other computer slots by their kind. */
function holdSlot(s, p) {
  if (!s || !s.troops.some(t => t.player === p) || s.troops.some(t => t.player === p && t.start)) return false;
  const mine = new Set(s.troops.filter(t => t.player === p).map(t => t.id)), given = new Set();
  for (const g of s.groups) for (const t of g.triggers) for (const a of t.acts)
    if (a.code === 25 && a.params.length >= 2 && mine.has(pInt(a.params[0]))) { const to = s.playerType[pInt(a.params[1])]; if (to === 1 || to === 2) given.add(pInt(a.params[0])); }
  return given.size * 2 >= mine.size;   /* most of its troops go to the players (Ruin's enemy also hands a few support troops over too) */
}
const sideLabel = (p, pt) => (pt >= 3 && pt <= 5 && holdSlot(S.stg, p)) ? 'holds reward troops (players earn them with kills, default Invasion)' : (PTYPE[pt] || 'unknown');

/* ---------- state ---------- */
const S = {
  m: null, stg: null, mini: null, tplBytes: null, tplCrc: 0, tplName: '', example: false,
  tileCol: null, tileUsed: null,
  zoom: 3, ox: 0, oy: 0,
  tool: 'select', brush: 8, strength: 40, pstrength: 100, density: 35, level: 300,
  tileSel: new Set([0, 1, 2, 3]), randFlip: true,
  propSel: null, treeSel: new Set(), grassSel: new Set(), grassDensity: 40, grassErase: false, propLift: 0, propStack: false, facing: 0, eraseTreesOnly: true, propGroup: 'build', propFind: '',
  moveSide: false, sel: null, psel: new Set(), clip: null,
  layers: { tint: true, shade: true, blocked: true, obstacle: false, forest: true, slow: false, props: true, edge: true, troops: true, later: true, areas: true, water: true },
  bank: 'A', digDepth: 250,
  tint: { col: '#d89060', str: 60, soft: 70, g: true, p: false, v: false, mode: 'paint' },   /* Colour tool (test 46) */
  undo: [], redo: [], dirtyForest: false,
};
let downloadsNS = null;
(async () => { try { if (window.claude && window.claude.use) downloadsNS = await window.claude.use('downloads'); } catch (_) {} })();

/* ---------- prop catalogue ---------- */
/* names from the prop table (K2PropData): walls, ruins, camps and other buildings */
const PROPNAME = { 1: 'Cliff', 7: 'Ruin piece', 8: 'Ruin piece', 9: 'Kallishire wall piece', 10: 'Kallishire wall piece', 11: 'Kallishire wall piece', 12: 'Kallishire wall piece', 13: 'Bones', 14: 'Bones',
  16: 'Tombstone', 167: 'Tombstone', 213: 'Tombstone', 401: 'Kallishire castle wall', 402: 'Kallishire wall, broken', 421: 'Ruin (small)', 422: 'Ruin (medium)', 423: 'Ruin (large)',
  425: 'Hironeiden castle wall', 426: 'Hironeiden wall, broken', 427: 'Hironeiden wall rubble', 430: 'Esse castle wall', 431: 'Esse wall, broken', 432: 'Esse wall rubble', 434: 'Ecclesia castle wall',
  480: 'Bridge', 484: 'Bridge', 458: 'Camp piece', 459: 'Camp piece', 460: 'Camp piece', 461: 'Camp piece', 462: 'Camp piece', 463: 'Camp piece', 464: 'Camp piece', 465: 'Camp piece', 466: 'Camp piece', 467: 'Camp piece', 468: 'Camp piece', 469: 'Camp piece' };
/* gates and the dam need scripts, a river or the campaign's path data: not offered */
/* 480 / 484 bridges: their prop class loads the bridge code and crashes the game (KeatonKuF) - hidden until the class is handled */
const PROP_HIDDEN = new Set([403, 424, 428, 429, 433, 480, 484]);
function propGroup(id) {
  const k = propKind(id);
  if (k === 'Tree' || k === 'Undergrowth' || k === 'Small plant or prop') return k === 'Small plant or prop' ? 'other' : 'plants';
  if (/wall|Ruin|Camp|Tombstone|Bridge/.test(k)) return 'build';
  if (k === 'Rock or cliff' || k === 'Cliff' || k === 'Bones') return 'rocks';
  return 'other';
}
function propKind(id) {
  if (id === 420) return 'Healing tombstone';
  if (PROPNAME[id]) return PROPNAME[id];
  const c = PROPCAT[id];
  if (!c) return 'Prop';
  const [n, forest, obst] = c;
  if (forest >= 0.9 && obst >= 0.9) return 'Tree';
  if (forest >= 0.6 && obst < 0.5) return 'Undergrowth';
  if (obst >= 0.8) return 'Rock or cliff';
  if (id >= 300 && id <= 314) return 'World-map piece';
  if (id >= 350 && id <= 362) return 'Corpse';
  if (id >= 391 && id <= 399) return 'Fire or smoke';
  return 'Small plant or prop';
}
/* grass, reeds and small bushes: every ID_PROP_THICK row of the game's prop table (Data/Map/K2PropData.txt). The game puts
   these in its thicket manager (position only, they burn); 282/284-286 and 475 are in the table but in no shipped map */
const GRASS_IDS = [23, 24, 25, 26, 27, 77, 78, 84, 85, 86, 87, 88, 112, 113, 114, 115, 116, 117, 281, 282, 283, 284, 285, 286, 61, 108, 161, 211, 475];
const GRASS_SET = new Set(GRASS_IDS);
const GRASS_NAME = id => id === 77 || id === 78 ? 'Small grass' : [61, 108, 161, 211, 475].includes(id) ? 'Bush' : 'Reeds';
const GRASS_TS = { 23: 0, 24: 0, 25: 0, 26: 0, 27: 0, 77: 1, 78: 1, 84: 1, 85: 1, 86: 1, 87: 1, 88: 1, 61: 1, 112: 2, 113: 2, 114: 2, 115: 2, 116: 2, 117: 2, 108: 2, 161: 3, 211: 4, 281: 7, 282: 7, 283: 7, 284: 7, 285: 7, 286: 7, 475: 7 };
const isTreeLike = id => { const k = propKind(id); return k === 'Tree' || k === 'Undergrowth'; };
const propTileset = id => PROPCAT[id] ? PROPCAT[id][3] : -1;

/* ---------- tile colours ---------- */
function computeTileColours() {
  const m = S.m, ts = Math.max(0, tilesetIndex(m.tileset)), base = BASE_COL[ts] || [128,128,128];
  const sum = new Float64Array(84 * 3), cnt = new Uint32Array(84), used = new Uint32Array(84);
  const src = S.origTiles && S.origTiles.length === m.W * m.H ? S.origTiles : m.tiles;
  for (let i = 0; i < m.W * m.H; i++) used[Math.min(83, m.tiles[i] & 0x3fff)]++;
  if (S.mini) {
    const mw = S.mini.w, mh = S.mini.h, px = S.mini.rgba;
    for (let r = 0; r < m.H; r++) for (let c = 0; c < m.W; c++) {
      const t = Math.min(83, src[r * m.W + c] & 0x3fff);
      const x = Math.min(mw - 1, ((c + 0.5) * mw / m.W) | 0), y = Math.min(mh - 1, ((r + 0.5) * mh / m.H) | 0), q = (y * mw + x) * 4;
      sum[t * 3] += px[q]; sum[t * 3 + 1] += px[q + 1]; sum[t * 3 + 2] += px[q + 2]; cnt[t]++;
    }
  }
  S.tileCol = [];
  for (let t = 0; t < 84; t++) {
    if (cnt[t] > 3) S.tileCol.push([sum[t * 3] / cnt[t], sum[t * 3 + 1] / cnt[t], sum[t * 3 + 2] / cnt[t]]);
    else if (t < 4) { const v = 0.97 + (t % 2) * 0.04; S.tileCol.push(base.map(x => Math.min(255, x * v))); }
    else { const earth = [150, 128, 96], k = 0.35 + ((t * 37) % 7) / 25; S.tileCol.push(base.map((x, i) => Math.min(255, x * (1 - k) + earth[i] * k))); }
  }
  S.tileUsed = used;
}

/* ---------- rendering ---------- */
const view = $('view'), vctx = view.getContext('2d');
let baseCv = document.createElement('canvas'), overCv = document.createElement('canvas');
let needBase = true, needOver = true, needDraw = true;
function shadeAt(m, r, c) {
  const s = m.W + 1, h = m.heights;
  const a = h[r * s + c], b = h[r * s + c + 1], d = h[(r + 1) * s + c], e = h[(r + 1) * s + c + 1];
  const dx = ((b + e) - (a + d)) / 2 / CELL * 2.2, dn = ((a + b) - (d + e)) / 2 / CELL * 2.2;  /* dn: rise towards north */
  const nx = -dx, ny = -dn, nz = 1, L = Math.hypot(nx, ny, nz);
  const l = (nx * -0.55 + ny * 0.55 + nz * 0.63) / L;
  return Math.max(0.35, Math.min(1.35, 0.35 + l * 0.95));
}
function renderBase() {
  const m = S.m; if (!m) return;
  if (baseCv.width !== m.W || baseCv.height !== m.H) { baseCv.width = m.W; baseCv.height = m.H; }
  const ctx = baseCv.getContext('2d'), img = ctx.createImageData(m.W, m.H), d = img.data;
  let hmin = 1e9, hmax = -1e9; for (const v of m.heights) { if (v < hmin) hmin = v; if (v > hmax) hmax = v; }
  const span = Math.max(1, hmax - hmin), tg = S.layers.tint && m.tint ? m.tint[0] : null;   /* ground colour layer (rows south -> north) */
  for (let r = 0; r < m.H; r++) for (let c = 0; c < m.W; c++) {
    const i = r * m.W + c, t = m.tiles[i], col = S.tileCol[Math.min(83, t & 0x3fff)];
    let k = 1;
    if (S.layers.shade) { k = shadeAt(m, r, c); const hv = (m.heights[r * (m.W + 1) + c] - hmin) / span; k *= 0.88 + hv * 0.24; }
    const fl = (t >> 14) & 3, jit = fl === 1 ? 0.97 : fl === 2 ? 1.02 : fl === 3 ? 0.99 : 1;
    d[i * 4] = col[0] * k * jit; d[i * 4 + 1] = col[1] * k * jit; d[i * 4 + 2] = col[2] * k * jit; d[i * 4 + 3] = 255;
    if (tg) { const q = 3 * ((m.H - 1 - r) * m.W + c); d[i * 4] *= tg[q] / 128; d[i * 4 + 1] *= tg[q + 1] / 128; d[i * 4 + 2] *= tg[q + 2] / 128; }
  }
  ctx.putImageData(img, 0, 0);
}
function renderOver() {
  const m = S.m; if (!m) return;
  if (overCv.width !== m.W || overCv.height !== m.H) { overCv.width = m.W; overCv.height = m.H; }
  const ctx = overCv.getContext('2d'), img = ctx.createImageData(m.W, m.H), d = img.data, L = S.layers;
  /* with the Colour tool, the ticked props / vegetation layers show as an overlay (their colour where it is not grey) */
  const tov = S.tool === 'tint' && L.tint && m.tint ? [S.tint.p ? 1 : -1, S.tint.v ? 2 : -1].filter(k => k > 0 && m.tint[k]) : [];
  for (let r = 0; r < m.H; r++) for (let c = 0; c < m.W; c++) {
    const ar = Math.min(m.ah - 1, Math.floor((m.H - 1 - r) * m.ah / m.H)), ac = Math.min(m.aw - 1, Math.floor(c * m.aw / m.W));
    const a = m.attr[ar * m.aw + ac], q = (r * m.W + c) * 4;
    let R = 0, G = 0, B = 0, A = 0;
    if (L.forest && (a & 0x80)) { R = 20; G = 120; B = 40; A = 70; }
    if (L.slow && (a & 7)) { R = 150; G = 100; B = 30; A = 40 + (a & 7) * 18; }
    if (L.obstacle && (a & 0x38)) { R = 240; G = 150; B = 40; A = 150; }
    if (L.blocked && (a & 0x40)) { R = 205; G = 40; B = 35; A = ((r + c) & 1) ? 190 : 120; }
    if (tov.length) for (const k of tov) { const t = tintCell(m, k, r, c), dv = Math.max(Math.abs(t[0] - 128), Math.abs(t[1] - 128), Math.abs(t[2] - 128));
      if (dv) { R = Math.min(255, t[0] * 1.25); G = Math.min(255, t[1] * 1.25); B = Math.min(255, t[2] * 1.25); A = Math.max(A, Math.min(170, 40 + dv * 2)); } }
    d[q] = R; d[q + 1] = G; d[q + 2] = B; d[q + 3] = A;
  }
  ctx.putImageData(img, 0, 0);
}
function fitView() {
  const m = S.m; if (!m) return;
  const w = view.clientWidth, h = view.clientHeight;
  S.zoom = Math.max(0.5, Math.min(w / m.W, h / m.H) * 0.94);
  S.ox = (w - m.W * S.zoom) / 2; S.oy = (h - m.H * S.zoom) / 2; needDraw = true;
}
const toScreen = (cx, cy) => [S.ox + cx * S.zoom, S.oy + cy * S.zoom];
const worldToCell = (x, y) => [x / CELL, S.m.H - y / CELL];
const cellToWorld = (cx, cy) => [cx * CELL, (S.m.H - cy) * CELL];
let mouse = { sx: -1, sy: -1, inside: false };
const DOTCOL = [[10, 52, 22, 0.95], [40, 92, 40, 0.85], [240, 120, 60, 0.95], [200, 190, 175, 0.95], [230, 220, 160, 0.85]];
function draw() {
  needDraw = false;
  const dpr = window.devicePixelRatio || 1, w = view.clientWidth, h = view.clientHeight;
  if (view.width !== Math.round(w * dpr) || view.height !== Math.round(h * dpr)) { view.width = Math.round(w * dpr); view.height = Math.round(h * dpr); }
  vctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  vctx.fillStyle = '#0b0908'; vctx.fillRect(0, 0, w, h);
  const m = S.m; if (!m) return;
  if (needBase) { renderBase(); needBase = false; }
  if (needOver) { renderOver(); needOver = false; }
  vctx.imageSmoothingEnabled = S.zoom < 1;
  vctx.drawImage(baseCv, S.ox, S.oy, m.W * S.zoom, m.H * S.zoom);
  vctx.drawImage(overCv, S.ox, S.oy, m.W * S.zoom, m.H * S.zoom);
  const Z = S.zoom, L = S.layers;
  if (L.edge) { /* the game blocks 3000 units (24 cells) at every edge */
    const e = 3000 / CELL * Z, x0 = S.ox, y0 = S.oy, W = m.W * Z, H = m.H * Z;
    vctx.fillStyle = 'rgba(0,0,0,.38)';
    vctx.fillRect(x0, y0, W, e); vctx.fillRect(x0, y0 + H - e, W, e); vctx.fillRect(x0, y0 + e, e, H - 2 * e); vctx.fillRect(x0 + W - e, y0 + e, e, H - 2 * e);
    vctx.strokeStyle = 'rgba(215,163,94,.35)'; vctx.setLineDash([4, 4]); vctx.strokeRect(x0 + e, y0 + e, W - 2 * e, H - 2 * e); vctx.setLineDash([]);
  }
  if (L.water && m.river) drawWater2D(w, h);
  if (L.props && Z >= 1.2) {
    const r = Math.max(1, Z * 0.32);
    for (const p of m.props) {
      const [cx, cy] = worldToCell(p.x, p.y), [sx, sy] = toScreen(cx, cy);
      if (sx < -4 || sy < -4 || sx > w + 4 || sy > h + 4) continue;
      if (p.id === 420) { vctx.fillStyle = '#7ef0c0'; vctx.fillRect(sx - 4, sy - 1.5, 8, 3); vctx.fillRect(sx - 1.5, sy - 4, 3, 8); continue; }
      const k = propKind(p.id);
      const grp = propGroup(p.id);
      vctx.fillStyle = k === 'Tree' ? 'rgba(10,52,22,.95)' : k === 'Undergrowth' ? 'rgba(40,92,40,.85)' : grp === 'build' ? 'rgba(240,120,60,.95)' : grp === 'rocks' ? 'rgba(200,190,175,.95)' : 'rgba(230,220,160,.85)';
      { const t = tintProp(m, p); if (t) { const b = DOTCOL[k === 'Tree' ? 0 : k === 'Undergrowth' ? 1 : grp === 'build' ? 2 : grp === 'rocks' ? 3 : 4]; vctx.fillStyle = `rgba(${Math.min(255, b[0] * t[0] / 128) | 0},${Math.min(255, b[1] * t[1] / 128) | 0},${Math.min(255, b[2] * t[2] / 128) | 0},${b[3]})`; } }
      if (k === 'Tree' || k === 'Undergrowth') { vctx.beginPath(); vctx.arc(sx, sy, r, 0, 6.283); vctx.fill(); } else vctx.fillRect(sx - r, sy - r, 2 * r, 2 * r);
    }
  }
  if (S.psel.size && L.props) {
    vctx.strokeStyle = '#ffd36b'; vctx.lineWidth = 1.6;
    for (const q of S.psel) { const [sx, sy] = toScreen(...worldToCell(q.x, q.y)); vctx.beginPath(); vctx.arc(sx, sy, Math.max(5, Z * 0.6), 0, 6.283); vctx.stroke(); }
  }
  if (drag && drag.box) {
    const [x1, y1] = toScreen(...drag.c0), [x2, y2] = toScreen(...drag.c1);
    vctx.fillStyle = 'rgba(255,211,107,.10)'; vctx.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
    vctx.strokeStyle = '#ffd36b'; vctx.lineWidth = 1; vctx.setLineDash([5, 4]); vctx.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1)); vctx.setLineDash([]);
  }
  if (S.stg && L.areas) {
    vctx.font = '11px "IBM Plex Mono", monospace';
    /* the selected area is drawn last (on top of overlapping ones) with a handle on each corner (USER/Nokinsu: the corner square
       was hard to see - 10 px, the outline's colour, and often under a neighbouring area's border) */
    const selA = S.sel && S.sel.type === 'rect' ? S.sel.obj : null;
    for (const a of [...S.stg.rects.filter(r => r !== selA), ...S.stg.rects.filter(r => r === selA)]) {
      const [x1, y1] = toScreen(...worldToCell(Math.min(a.l, a.r), Math.max(a.t, a.b))), [x2, y2] = toScreen(...worldToCell(Math.max(a.l, a.r), Math.min(a.t, a.b)));
      const sel = a === selA;
      vctx.strokeStyle = sel ? '#d7a35e' : 'rgba(106,166,200,.9)'; vctx.lineWidth = sel ? 2 : 1.2;
      vctx.fillStyle = sel ? 'rgba(215,163,94,.12)' : 'rgba(106,166,200,.08)';
      vctx.fillRect(x1, y1, x2 - x1, y2 - y1); vctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      vctx.fillStyle = sel ? '#d7a35e' : '#9cc8e0'; vctx.fillText('A' + a.id, x1 + 3, y1 + 12);
      if (!sel) for (const [hx, hy] of [[x1, y1], [x2, y1], [x1, y2], [x2, y2]]) { vctx.fillStyle = '#9cc8e0'; vctx.fillRect(hx - 3.5, hy - 3.5, 7, 7); vctx.lineWidth = 1; vctx.strokeStyle = '#10202a'; vctx.strokeRect(hx - 3.5, hy - 3.5, 7, 7); }
      if (sel) for (const [hx, hy] of [[x1, y1], [x2, y1], [x1, y2], [x2, y2]]) {
        vctx.fillStyle = '#ffd36b'; vctx.fillRect(hx - 6, hy - 6, 12, 12);
        vctx.lineWidth = 2; vctx.strokeStyle = '#1b1410'; vctx.strokeRect(hx - 6, hy - 6, 12, 12);
        vctx.lineWidth = 1; vctx.strokeStyle = '#fff'; vctx.strokeRect(hx - 4, hy - 4, 8, 8);
      }
    }
  }
  if (S.stg && L.troops) {
    for (const t of S.stg.troops) {
      if (!t.start && !L.later) continue;
      const [sx, sy] = toScreen(...worldToCell(t.x, t.y)), pt = S.stg.playerType[t.player] || 0;
      const col = PLAYER_COL[t.player] || '#fff', sel = S.sel && S.sel.type === 'troop' && S.sel.obj === t;
      const rad = pt === 1 || pt === 2 ? 6 : 4.5;
      vctx.lineWidth = sel ? 2.5 : 1.5;
      vctx.strokeStyle = sel ? '#fff' : '#000';
      vctx.fillStyle = col;
      vctx.beginPath();
      if (pt === 3) { vctx.moveTo(sx, sy - rad - 1); vctx.lineTo(sx + rad, sy + rad); vctx.lineTo(sx - rad, sy + rad); vctx.closePath(); }
      else vctx.arc(sx, sy, rad, 0, 6.283);
      if (t.start) vctx.fill(); else { vctx.save(); vctx.globalAlpha = 0.35; vctx.fill(); vctx.restore(); }
      vctx.stroke();
      const ang = t.dir * Math.PI / 4; /* 0 = east, 2 = north */
      vctx.strokeStyle = col; vctx.lineWidth = 1.5; vctx.beginPath(); vctx.moveTo(sx, sy); vctx.lineTo(sx + Math.cos(ang) * (rad + 6), sy - Math.sin(ang) * (rad + 6)); vctx.stroke();
      if (t.control || (pt === 1 && t.start && t.unit >= 0 && Z > 1.5 && /^P\d/.test(t.name))) { vctx.fillStyle = '#fff'; vctx.font = '600 11px "IBM Plex Sans", sans-serif'; vctx.fillText(t.name.slice(0, 10), sx + rad + 3, sy - rad); }
    }
  }
  if (mouse.inside && brushTools.has(S.tool)) {
    vctx.strokeStyle = 'rgba(255,255,255,.75)'; vctx.lineWidth = 1;
    vctx.beginPath(); vctx.arc(mouse.sx, mouse.sy, Math.max(2, S.brush * Z), 0, 6.283); vctx.stroke();
  }
}
function frame(now) { if (S.v3) V3.draw(now || performance.now()); else if (needDraw || needBase || needOver) draw(); requestAnimationFrame(frame); }
const redrawAll = () => { needBase = needOver = needDraw = true; };

/* ---------- tools ---------- */
const ICON = {
  select: '<path d="M5 3l12 8-6 1.5L8.5 19z"/>', pan: '<path d="M12 3v18M3 12h18M12 3l-3 3M12 3l3 3M12 21l-3-3M12 21l3-3M3 12l3-3M3 12l3 3M21 12l-3-3M21 12l-3 3"/>',
  raise: '<path d="M3 19c3-1 4-9 9-12 5 3 6 11 9 12"/><path d="M12 3v5M10 5l2-2 2 2"/>', lower: '<path d="M3 7c3 1 4 9 9 12 5-3 6-11 9-12"/><path d="M12 3v5M10 6l2 2 2-2"/>',
  flatten: '<path d="M3 16h18M6 12h12M3 16c2-4 4-6 6-4M21 16c-2-4-4-6-6-4"/>', smooth: '<path d="M3 15c3-5 6 3 9-2s6 3 9-1"/><path d="M3 19h18"/>',
  level: '<path d="M4 12h16M4 12l3-3M4 12l3 3M20 12l-3-3M20 12l-3 3M4 5v14M20 5v14"/>',
  paint: '<rect x="4" y="4" width="7" height="7"/><rect x="13" y="4" width="7" height="7"/><rect x="4" y="13" width="7" height="7"/><path d="M14 15l5 5M14 20l5-5"/>',
  pick: '<path d="M14 4l6 6-9 9H5v-6z"/><path d="M12 6l6 6"/>',
  tint: '<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11z"/><path d="M9 15a3 3 0 0 0 3 3"/>',
  block: '<rect x="4" y="4" width="16" height="16"/><path d="M4 4l16 16M20 4L4 20"/>', unblock: '<rect x="4" y="4" width="16" height="16" stroke-dasharray="3 3"/>',
  forest: '<path d="M12 3l5 8h-3l4 6H6l4-6H7z"/><path d="M12 17v4"/>', clearforest: '<path d="M12 3l5 8h-3l4 6H6l4-6H7z" stroke-dasharray="2 2"/><path d="M4 20L20 4"/>',
  grass: '<path d="M4 20c1-5 2-8 4-11M9 20c0-5 1-9 3-14M14 20c0-4 1-7 4-10M19 20c-1-3-1-6 1-9"/>',
  prop: '<circle cx="12" cy="10" r="5"/><path d="M12 15v6M8 21h8"/>', eraseprop: '<path d="M7 17l-3-3 9-9 7 7-6 6H8z"/><path d="M11 21h9"/>',
  water: '<path d="M3 9c2-2 4-2 6 0s4 2 6 0 4-2 6 0M3 15c2-2 4-2 6 0s4 2 6 0 4-2 6 0"/>',
  selprop: '<rect x="3.5" y="3.5" width="17" height="17" rx="1" stroke-dasharray="3 2.5"/><circle cx="12" cy="12" r="3.5"/>',
};
const SHORT = { select: 'Select', pan: 'Move view', raise: 'Raise', lower: 'Lower', flatten: 'Flatten', smooth: 'Smooth', level: 'Set height', paint: 'Paint', pick: 'Pick', tint: 'Colour', block: 'Block', unblock: 'Unblock', forest: 'Trees', clearforest: 'Clear trees', grass: 'Grass', prop: 'Prop', selprop: 'Select props', eraseprop: 'Erase prop', water: 'Water' };
const GROUPS = ['Troops', 'Height', 'Ground', 'Marks, trees & water'];
const TOOLS = [
  ['select', 'Select: troops and areas', 'Drag a troop or a spawn area to move it. Drag any corner square of an area to resize it. With a troop selected, press Q or E to turn it.'],
  ['pan', 'Move the view', 'Drag to move around. The mouse wheel zooms anywhere; right-drag also moves the view with any tool.'],
  '-',
  ['raise', 'Raise ground', 'Paint to build hills. Heights are in centimetres; the shipped maps stay between 0 and 6375.'],
  ['lower', 'Lower ground', 'Paint to dig valleys.'],
  ['flatten', 'Flatten', 'Flattens towards the height where the stroke starts.'],
  ['smooth', 'Smooth', 'Softens bumps and sharp edges.'],
  ['level', 'Set height', 'Sets the ground to an exact height.'],
  '-',
  ['paint', 'Paint ground', 'Paints the chosen ground tiles. Tiles are the game\'s own pieces of the ground picture for this ground type.'],
  ['pick', 'Pick ground', 'Click or drag over ground you like: the tiles under the brush become the paint selection.'],
  ['tint', 'Colour', 'Paints a colour over the ground, the props or the vegetation without changing the tiles. Grey means no change: lighter colours brighten, darker ones darken, and a colour shifts things towards it. Erase puts back the game\'s own colours. Players see the colours with Battle for Bersia MP v1.6 or later; the original game shows the map without them.'],
  '-',
  ['block', 'Block', 'Marks cliffs, water edges and walls (red hatching), the same way the game\'s own maps do. No troop can walk onto it, whether you lead it or the computer does: the marks are solid ground for every soldier, and when you export, the editor also makes a navigation file (.nav) from them so troops led by the computer plan their way round. A part of the map closed in all round by Block can only be reached by troops that start there.'],
  ['unblock', 'Open ground', 'Removes blocking and obstacle marks.'],
  ['forest', 'Plant forest', 'Plants trees and marks forest cover (troops hide, arrows hit less, fire spreads).'],
  ['clearforest', 'Clear forest', 'Removes trees and forest cover.'],
  ['grass', 'Plant grass', 'Scatters grass, reeds and small bushes. They don\'t hide troops or block them, but fire spreads through them. Tick "Remove grass instead" to paint it away.'],
  ['prop', 'Place a prop', 'Click to place the chosen prop: rocks, ruins, the healing tombstone and more. "Above ground" places it in the air; "Stack" puts it on top of the prop already on that spot.'],
  ['selprop', 'Select props', 'Click a prop to select it; Shift-click adds or removes one. Drag on empty ground to select every prop in a box. Drag a selected prop to move the selection. Ctrl+C copies, Ctrl+V pastes at the pointer, Delete removes, Q / E turn the selection, Esc clears it. Page Up / Page Down raise or lower the selection.'],
  ['eraseprop', 'Remove props', 'Paint over props to remove them.'],
  ['water', 'Water', 'A river or lake: click along one shore for bank 1, then along the other shore for bank 2, both from the same end. The water fills the space between them at one height. Drag a point to move it, Alt-click a point to remove it. The game has one water per map.'],
];
const brushTools = new Set(['raise', 'lower', 'flatten', 'smooth', 'level', 'paint', 'pick', 'tint', 'block', 'unblock', 'forest', 'clearforest', 'grass', 'eraseprop']);
function buildRail() {
  const rail = $('rail'); rail.innerHTML = ''; let g = 0;
  const head = () => { const h = document.createElement('div'); h.className = 'grp'; h.textContent = GROUPS[g++] || ''; rail.append(h); };
  head();
  for (const t of TOOLS) {
    if (t === '-') { const s = document.createElement('div'); s.className = 'sep'; rail.append(s); head(); continue; }
    const b = document.createElement('button');
    b.className = 'tool'; b.type = 'button'; b.title = t[1]; b.setAttribute('aria-label', t[1]); b.dataset.tool = t[0];
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICON[t[0]] + '</svg><span class="tl">' + SHORT[t[0]] + '</span>';
    b.onclick = () => setTool(t[0]);
    rail.append(b);
  }
}
function setTool(id) {
  S.tool = id;
  document.querySelectorAll('.tool').forEach(b => b.setAttribute('aria-pressed', b.dataset.tool === id ? 'true' : 'false'));
  const t = TOOLS.find(x => x[0] === id);
  $('toolTitle').textContent = t[1]; $('toolHelp').textContent = t[2];
  view.style.cursor = id === 'pan' ? 'grab' : id === 'select' ? 'default' : 'crosshair';
  buildToolOpts(); needOver = true; needDraw = true;
}
function slider(label, key, min, max, step, fmt) {
  const id = 'o_' + key, row = document.createElement('div'); row.className = 'row';
  row.innerHTML = `<label for="${id}">${label}</label><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${S[key]}"><span class="val" id="${id}v"></span>`;
  const inp = row.querySelector('input'), v = row.querySelector('.val');
  const show = () => v.textContent = fmt ? fmt(S[key]) : S[key];
  inp.oninput = () => { S[key] = +inp.value; show(); needDraw = true; }; show();
  return row;
}
/* real ground pictures for the paint squares, cut from the game's ground atlas (needs Game look) */
let thumbs = { name: '', urls: null, busy: '' };
function tileThumbs() {
  if (!S.m || !GA.ready) return null;
  const nm = S.m.tileset.toLowerCase().replace(/\.tga$/, '.dds');
  if (thumbs.name === nm) return thumbs.urls;
  if (thumbs.busy !== nm) {
    thumbs.busy = nm;
    GA.read(nm).then(b => {
      const img = b && GA.dds(b); let urls = null;
      if (img) {
        const src = document.createElement('canvas'); src.width = img.w; src.height = img.h;
        src.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(img.rgba.buffer, img.rgba.byteOffset, img.w * img.h * 4), img.w, img.h), 0, 0);
        const c = document.createElement('canvas'); c.width = c.height = 40; const x = c.getContext('2d'); urls = [];
        for (let i = 0; i < 84; i++) {
          const u0 = (i % 14) * 0.0703125 + 0.0078125, v0 = Math.floor(i / 14) * 0.15625 + 0.03125;
          x.clearRect(0, 0, 40, 40); x.drawImage(src, u0 * img.w, v0 * img.h, 0.0625 * img.w, 0.125 * img.h, 0, 0, 40, 40); urls.push(c.toDataURL('image/jpeg', 0.85));
        }
      }
      thumbs = { name: nm, urls, busy: '' };
      if (S.tool === 'paint' || S.tool === 'pick') buildToolOpts();
    }).catch(() => { thumbs = { name: nm, urls: null, busy: '' }; });
  }
  return null;
}
function buildToolOpts() {
  const box = $('toolOpts'); box.innerHTML = '';
  const id = S.tool;
  if (brushTools.has(id)) box.append(slider('Brush', 'brush', 1, 40, 1, v => v + ' cells'));
  if (['raise', 'lower', 'flatten', 'smooth', 'level', 'forest'].includes(id)) box.append(slider('Strength', 'strength', 1, 100, 1, v => v + '%'));
  if (id === 'paint') box.append(slider('Cover', 'pstrength', 1, 100, 1, v => v + '%'));
  if (id === 'tint') tintOpts(box);
  if (id === 'level') {
    const r = document.createElement('div'); r.className = 'row';
    r.innerHTML = '<label for="o_lv">Height</label><input type="number" id="o_lv" min="0" max="6375" step="25" style="width:110px"><span class="note">cm</span>';
    const i = r.querySelector('input'); i.value = S.level; i.oninput = () => S.level = Math.max(0, Math.min(6375, +i.value || 0)); box.append(r);
  }
  if (id === 'paint' || id === 'pick') {
    const th = tileThumbs();
    const how = document.createElement('p'); how.className = 'note';
    how.innerHTML = id === 'paint'
      ? '<b>1.</b> Click a square below to choose that ground (Shift-click to mix in more). <b>2.</b> Drag on the map to paint it. Easiest of all: use <b>Pick</b> on ground you like first, then come back here.'
      : 'Click or drag over ground you like on the map. Those tiles become your paint, then switch to <b>Paint</b>.';
    box.append(how);
    if (!th) { const g = document.createElement('p'); g.className = 'note'; g.innerHTML = GA.ready ? 'Loading the ground pictures…' : 'Tip: press <b>Game look…</b> (top bar) and pick your game\'s Data folder to see the real ground pictures on these squares.'; box.append(g); }
    const p = document.createElement('div'); p.className = 'tiles' + (th ? ' pics' : ''); p.id = 'tilePal';
    for (let t = 0; t < 84; t++) {
      const b = document.createElement('button'); b.type = 'button';
      const c = S.tileCol ? S.tileCol[t] : [90, 90, 90];
      b.style.background = th ? `url(${th[t]}) center / cover` : `rgb(${c.map(v => v | 0).join(',')})`;
      const n = S.tileUsed ? S.tileUsed[t] : 0;
      b.title = 'Tile ' + t + (n ? ' (' + n + ' cells in this map)' : ' (not used in this map)');
      b.setAttribute('aria-label', b.title);
      if (!n) b.classList.add('unused');
      b.setAttribute('aria-pressed', S.tileSel.has(t) ? 'true' : 'false');
      b.onclick = e => {
        if (e.shiftKey || e.ctrlKey || e.metaKey) { if (S.tileSel.has(t)) { if (S.tileSel.size > 1) S.tileSel.delete(t); } else S.tileSel.add(t); }
        else S.tileSel = new Set([t]);
        if (S.tool === 'pick') setTool('paint'); else buildToolOpts();
      };
      p.append(b);
    }
    box.append(p);
    const n = document.createElement('p'); n.className = 'note';
    n.innerHTML = `Painting with: <b>${[...S.tileSel].sort((a, b) => a - b).join(', ')}</b>${S.tileSel.size > 1 ? ' (mixed at random)' : ''}. The top-left squares (0–3) are the plain ground; the others are paths, patches and edges.` + (th ? '' : ' Without Game look the colours are only rough, taken from the minimap.');
    box.append(n);
    const r = document.createElement('div'); r.className = 'layers';
    r.innerHTML = '<label><input type="checkbox" id="o_flip"> Random turns</label>';
    const cb = r.querySelector('input'); cb.checked = S.randFlip; cb.onchange = () => S.randFlip = cb.checked; box.append(r);
  }
  if (id === 'block') {   /* USER 2026-12-03 (Nokinsu): marks painted before this version stopped only AI-led troops */
    const m = S.m; let old = 0; if (m) for (const a of m.attr) if ((a & 0x60) === 0x40) old++;
    if (old) {
      const n = document.createElement('p'); n.className = 'note';
      n.textContent = `${old} cells have Block marks from an older Map Forge: only troops led by the computer go round those, troops you lead walk through. On a map of the game's own, leave them (the game uses them as soft edges round its cliffs).`;
      const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Make them solid for everyone';
      b.onclick = () => { pushUndo(); for (let i = 0; i < m.attr.length; i++) if ((m.attr[i] & 0x60) === 0x40) m.attr[i] |= 0x20; needOver = true; needDraw = true; refreshInfoSoon(); buildToolOpts(); toast(`${old} Block cells are now solid for every troop.`); };
      box.append(n, b);
    }
  }
  if (id === 'forest') {
    box.append(slider('Trees', 'density', 5, 100, 5, v => v + '%'));
    box.append(propPicker(true));
  }
  if (id === 'grass') {
    box.append(slider('Amount', 'grassDensity', 5, 100, 5, v => v + '%'));
    const r = document.createElement('div'); r.className = 'layers';
    r.innerHTML = '<label><input type="checkbox" id="o_gerase"> Remove grass instead</label>';
    const cb = r.querySelector('input'); cb.checked = S.grassErase; cb.onchange = () => { S.grassErase = cb.checked; };
    box.append(r, grassPicker());
  }
  if (id === 'prop') {
    const r = document.createElement('div'); r.className = 'row';
    r.innerHTML = '<label for="o_face">Facing</label><input type="range" id="o_face" min="0" max="345" step="15"><span class="val"></span>';
    const i = r.querySelector('input'), v = r.querySelector('.val'); i.value = S.facing; v.textContent = S.facing + '°';
    i.oninput = () => { S.facing = +i.value; v.textContent = S.facing + '°'; }; box.append(r);
    box.append(slider('Above ground', 'propLift', 0, 40, 0.5, v => v.toFixed(1) + ' m'));
    const st = document.createElement('div'); st.className = 'layers';
    st.innerHTML = '<label><input type="checkbox" id="o_stack"> Stack on the prop already there</label>';
    const sc = st.querySelector('input'); sc.checked = S.propStack; sc.onchange = () => { S.propStack = sc.checked; }; box.append(st);
    if (S.propStack && !(GA.ready && GA.hasProps)) box.append(el('p', { class: 'note', text: 'Stacking reads each model\'s height from your game files: turn on Game look first.' }));
    box.append(propPicker(false));
  }
  if (id === 'eraseprop' || id === 'clearforest') {
    const r = document.createElement('div'); r.className = 'layers';
    r.innerHTML = '<label><input type="checkbox" id="o_tro"> Trees and undergrowth only</label>';
    const cb = r.querySelector('input'); cb.checked = S.eraseTreesOnly; cb.onchange = () => S.eraseTreesOnly = cb.checked;
    if (id === 'eraseprop') box.append(r);
  }
  if (id === 'selprop') {
    const n = S.psel.size, r = document.createElement('div'); r.className = 'row';
    const info = document.createElement('span'); info.className = 'val'; info.style.flex = '1';
    info.textContent = n ? n + ' prop' + (n === 1 ? '' : 's') + ' selected' : 'Nothing selected';
    r.append(info); box.append(r);
    const r2 = document.createElement('div'); r2.className = 'row';
    const b = (t, fn, dis) => { const x = document.createElement('button'); x.type = 'button'; x.className = 'btn'; x.textContent = t; x.onclick = fn; x.disabled = !!dis; r2.append(x); };
    b('Copy', copyProps, !n); b('Paste', () => pasteProps(), !S.clip); b('Delete', deleteProps, !n); b('Clear', () => { S.psel.clear(); buildToolOpts(); needDraw = true; }, !n);
    box.append(r2);
    const r4 = document.createElement('div'); r4.className = 'row';
    const bb = document.createElement('button'); bb.type = 'button'; bb.className = 'btn'; bb.textContent = 'Block round them'; bb.disabled = !n;
    bb.title = 'Paints Block under and just round each selected prop, so no troop walks through it (tents, walls, ruins, big rocks). Uses the real shape of each model when Game look is on.';
    bb.onclick = () => blockRoundProps([...S.psel]); r4.append(bb);
    const nt = document.createElement('span'); nt.className = 'note'; nt.textContent = GA.ready && GA.hasProps ? ' uses each model\'s real shape' : ' (turn on Game look for exact shapes)'; r4.append(nt);
    box.append(r4);
    if (n) {
      const a = [...S.psel], same = a.every(q => (q.lift || 0) === (a[0].lift || 0));
      const r5 = el('div', { class: 'row' }, el('label', { for: 'o_lift', text: 'Above ground' }));
      const inp = el('input', { type: 'number', id: 'o_lift', step: '0.5', min: '-20', max: '100', style: 'width:72px', title: 'Metres above the ground. The game draws the prop at this height; troops still walk under or through it.' });
      inp.value = same ? ((a[0].lift || 0) / 100).toFixed(1) : ''; if (!same) inp.placeholder = 'mixed';
      inp.onchange = () => { if (inp.value !== '' && isFinite(+inp.value)) liftSel(+inp.value * 100, false); };
      r5.append(inp, el('span', { class: 'note', text: ' m' }),
        el('button', { type: 'button', class: 'btn', text: '▲', title: 'Raise 0.5 m (Page Up)', 'aria-label': 'Raise the selected props 0.5 m', onclick: () => liftSel(50, true) }),
        el('button', { type: 'button', class: 'btn', text: '▼', title: 'Lower 0.5 m (Page Down)', 'aria-label': 'Lower the selected props 0.5 m', onclick: () => liftSel(-50, true) }),
        el('button', { type: 'button', class: 'btn', text: 'On the ground', onclick: () => liftSel(0, false) }));
      box.append(r5);
    }
    if (S.clip) { const r3 = document.createElement('div'); r3.className = 'row'; r3.textContent = 'Copied: ' + S.clip.length + ' prop' + (S.clip.length === 1 ? '' : 's') + '. Paste lands where the pointer is.'; box.append(r3); }
  }
  if (id === 'water') box.append(...waterOpts());
  if (id === 'select') {
    const r = document.createElement('div'); r.className = 'layers';
    r.innerHTML = '<label><input type="checkbox" id="o_side"> Move a troop\'s whole side together</label>';
    const cb = r.querySelector('input'); cb.checked = S.moveSide; cb.onchange = () => S.moveSide = cb.checked; box.append(r);
    if (S.sel) box.append(selInfo());
    if (S.stg) {
      const r2 = document.createElement('div'); r2.className = 'row';
      const add = document.createElement('button'); add.type = 'button'; add.className = 'btn'; add.textContent = 'Add an area'; add.onclick = addArea;
      r2.append(add);
      if (S.sel && S.sel.type === 'rect') { const del = document.createElement('button'); del.type = 'button'; del.className = 'btn'; del.textContent = 'Delete this area'; del.onclick = deleteArea; r2.append(del); }
      box.append(r2);
    }
  }
}
function addArea() {
  if (!S.stg || !S.m) return; pushUndo();
  const s = S.stg, id = s.rects.reduce((m, a) => Math.max(m, a.id), -1) + 1;
  const raw = new Uint8Array(0x54), v = new DataView(raw.buffer);
  const nm = new TextEncoder().encode('Area' + String(id).padStart(2, '0')); raw.set(nm.subarray(0, 63), 0);
  v.setInt32(0x40, id, true);
  const cx = S.m.W * CELL / 2, cy = S.m.H * CELL / 2;
  const a = { raw, name: 'Area' + String(id).padStart(2, '0'), id, l: cx - 1500, t: cy - 1500, r: cx + 1500, b: cy + 1500 };
  s.rects.push(a);
  selectObj({ type: 'rect', obj: a }); toast('Added area A' + id + ' in the middle of the map. Drag it into place; pick it as a spawn area in Waves.');
}
function deleteArea() {
  if (!S.sel || S.sel.type !== 'rect') return; pushUndo();
  const s = S.stg, a = S.sel.obj, w = waveModel(s);
  s.rects.splice(s.rects.indexOf(a), 1);
  let used = 0;
  if (w.param) for (let k = 0; k < 6; k++) if (pInt(w.param.params[k]) === a.id) { setPInt(w.param.params[k], -1); used++; }
  S.sel = null; buildToolOpts(); buildTroopList(); needDraw = true;
  if (!$('waves').hidden) buildWaves();
  toast('Deleted area A' + a.id + (used ? ' and took it out of the wave spawn areas.' : '.'));
}
function propPicker(trees) {
  const wrap = document.createElement('div'); wrap.style.display = 'grid'; wrap.style.gap = '6px';
  const m = S.m, ts = m ? tilesetIndex(m.tileset) : -1, inMap = new Map();
  if (m) for (const p of m.props) inMap.set(p.id, (inMap.get(p.id) || 0) + 1);
  let ids = Object.keys(PROPCAT).map(Number);
  if (!ids.includes(420)) ids.push(420);
  for (const b of [480, 484]) if (!ids.includes(b)) ids.push(b);   /* bridges (Keaton): in the game's prop table, used in no shipped map */
  ids = ids.filter(id => !PROP_HIDDEN.has(id) && (trees ? isTreeLike(id) : (S.propGroup === 'all' || propGroup(id) === S.propGroup)));
  if (!trees && S.propFind) { const q = S.propFind.toLowerCase(); ids = ids.filter(id => String(id) === q || propKind(id).toLowerCase().includes(q)); }
  ids.sort((a, b) => ((inMap.has(b) ? 2 : 0) + (propTileset(b) === ts ? 1 : 0)) - ((inMap.has(a) ? 2 : 0) + (propTileset(a) === ts ? 1 : 0)) || a - b);
  if (trees && S.treeSel.size === 0) for (const id of ids) if (inMap.has(id) && propKind(id) === 'Tree') S.treeSel.add(id);
  if (trees && S.treeSel.size === 0) for (const id of ids) if (propTileset(id) === ts && propKind(id) === 'Tree') { S.treeSel.add(id); if (S.treeSel.size >= 3) break; }
  if (!trees && S.propSel == null) S.propSel = 420;
  const note = document.createElement('p'); note.className = 'note';
  note.innerHTML = trees ? 'Trees to plant (pick several to mix them). Ones already in this map come first, then ones made for this ground type.' : 'Props already in this map come first. The editor shows them as dots (walls and buildings in orange); you see the real model in the game. Walls and buildings don\'t stop troops by themselves: paint Block over them. Castle walls and gates are the exception: they stop troops on their own until they are broken or opened.';
  if (!trees) {
    const bar = document.createElement('div'); bar.className = 'row';
    const sel = document.createElement('select'); sel.id = 'o_pgroup'; sel.setAttribute('aria-label', 'Prop type');
    for (const [v, t] of [['build', 'Walls, ruins, camps and bridges'], ['rocks', 'Rocks and cliffs'], ['plants', 'Trees and plants'], ['other', 'Other props'], ['all', 'Everything']]) { const o = document.createElement('option'); o.value = v; o.textContent = t; sel.append(o); }
    sel.value = S.propGroup; sel.onchange = () => { S.propGroup = sel.value; buildToolOpts(); };
    const find = document.createElement('input'); find.type = 'text'; find.id = 'o_pfind'; find.placeholder = 'Search name or number'; find.value = S.propFind || '';
    find.oninput = () => { S.propFind = find.value; const keep = find.selectionStart; buildToolOpts(); const f = $('o_pfind'); if (f) { f.focus(); f.setSelectionRange(keep, keep); } };
    bar.append(sel, find); wrap.append(bar);
  }
  const list = document.createElement('div'); list.className = 'list';
  for (const id of ids) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'item';
    const on = trees ? S.treeSel.has(id) : S.propSel === id;
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    const pts = propTileset(id), tsName = pts >= 0 ? TILESET_NAMES[pts] : '';
    b.innerHTML = `<span class="n">${id}</span><span class="t">${propKind(id)}${tsName ? ' · ' + tsName : ''}</span><span class="n">${inMap.has(id) ? inMap.get(id) + ' here' : ''}</span>`;
    b.onclick = () => { if (trees) { if (S.treeSel.has(id)) S.treeSel.delete(id); else S.treeSel.add(id); } else S.propSel = id; buildToolOpts(); };
    list.append(b);
  }
  wrap.append(note, list);
  return wrap;
}
function grassPicker() {
  const wrap = document.createElement('div'); wrap.style.display = 'grid'; wrap.style.gap = '6px';
  const m = S.m, ts = m ? tilesetIndex(m.tileset) : -1, inMap = new Map();
  if (m) for (const p of m.props) if (GRASS_SET.has(p.id)) inMap.set(p.id, (inMap.get(p.id) || 0) + 1);
  const ids = GRASS_IDS.slice().sort((a, b) => ((inMap.has(b) ? 2 : 0) + (GRASS_TS[b] === ts ? 1 : 0)) - ((inMap.has(a) ? 2 : 0) + (GRASS_TS[a] === ts ? 1 : 0)) || a - b);
  if (S.grassSel.size === 0) for (const id of ids) if (inMap.has(id) && GRASS_NAME(id) !== 'Bush') S.grassSel.add(id);
  if (S.grassSel.size === 0) for (const id of ids) if (GRASS_TS[id] === ts && GRASS_NAME(id) !== 'Bush') S.grassSel.add(id);
  if (S.grassSel.size === 0) for (const id of [84, 85, 86]) S.grassSel.add(id);
  const note = document.createElement('p'); note.className = 'note';
  note.textContent = 'Grass to plant (pick several to mix them). Ones already in this map come first, then ones made for this ground type.';
  const list = document.createElement('div'); list.className = 'list';
  for (const id of ids) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'item';
    b.setAttribute('aria-pressed', S.grassSel.has(id) ? 'true' : 'false');
    const tsName = GRASS_TS[id] >= 0 ? TILESET_NAMES[GRASS_TS[id]] : '';
    b.innerHTML = `<span class="n">${id}</span><span class="t">${GRASS_NAME(id)}${tsName ? ' · ' + tsName : ''}</span><span class="n">${inMap.has(id) ? inMap.get(id) + ' here' : ''}</span>`;
    b.onclick = () => { if (S.grassSel.has(id)) S.grassSel.delete(id); else S.grassSel.add(id); buildToolOpts(); };
    list.append(b);
  }
  wrap.append(note, list);
  return wrap;
}
function selInfo() {
  const s = S.sel, d = document.createElement('dl'); d.className = 'kv';
  if (s.type === 'troop') {
    const t = s.obj, pt = S.stg.playerType[t.player] || 0;
    d.innerHTML = `<dt>Troop</dt><dd>${esc(t.name) || '#' + t.idx}</dd><dt>Side</dt><dd>Player ${t.player + 1} (${sideLabel(t.player, pt)})</dd><dt>At start</dt><dd>${t.start ? 'yes' : 'no, arrives later'}</dd><dt>Position</dt><dd>${(t.x / 100).toFixed(1)} m, ${(t.y / 100).toFixed(1)} m</dd><dt>Facing</dt><dd>${['east','north-east','north','north-west','west','south-west','south','south-east'][t.dir & 7]}</dd>`;
  } else {
    const a = s.obj;
    d.innerHTML = `<dt>Area</dt><dd>A${a.id} ${esc(a.name)}</dd><dt>West–east</dt><dd>${(Math.min(a.l, a.r) / 100).toFixed(1)}–${(Math.max(a.l, a.r) / 100).toFixed(1)} m</dd><dt>South–north</dt><dd>${(Math.min(a.t, a.b) / 100).toFixed(1)}–${(Math.max(a.t, a.b) / 100).toFixed(1)} m</dd>`;
  }
  return d;
}
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* ---------- layers panel ---------- */
const LAYERS = [['tint', 'Colours', '#c07040'], ['shade', 'Hill shading', '#8a7a68'], ['blocked', 'Blocked', '#cd2823'], ['forest', 'Forest cover', '#147828'], ['obstacle', 'Obstacles', '#f09628'], ['slow', 'Slow ground', '#96641e'], ['props', 'Trees and props', '#0a3416'], ['edge', 'Map edge (no entry)', '#000'], ['water', 'Water', '#3c82c8'], ['areas', 'Spawn areas', '#6aa6c8'], ['troops', 'Troops', '#e8c35a'], ['later', 'Troops that arrive later', '#7a6a3a']];
function buildLayers() {
  const box = $('layers'); box.innerHTML = '';
  for (const [k, label, col] of LAYERS) {
    const l = document.createElement('label');
    l.innerHTML = `<input type="checkbox" id="L_${k}"><span class="swatch" style="background:${col}"></span>${label}`;
    const cb = l.querySelector('input'); cb.checked = S.layers[k];
    cb.onchange = () => { S.layers[k] = cb.checked; if (k === 'shade' || k === 'tint') needBase = true; needOver = true; needDraw = true; };
    box.append(l);
  }
}

/* ---------- info, troops ---------- */
const BIG_MAP = 520, TROOPS_OLD = 70, TROOPS_MAX = 255;   /* original game limits / Test 40 (Keaton's 1.0.3 MapSizeExpansion + TroopExpansion) */
function refreshInfo() {
  const m = S.m, info = $('info');
  syncSky();
  if (!m) { info.innerHTML = ''; return; }
  let hmin = 1e9, hmax = -1e9; for (const v of m.heights) { hmin = Math.min(hmin, v); hmax = Math.max(hmax, v); }
  let blocked = 0, forest = 0; for (const a of m.attr) { if (a & 0x40) blocked++; if (a & 0x80) forest++; }
  const trees = m.props.filter(p => propKind(p.id) === 'Tree').length;
  info.innerHTML = `<dt>Source</dt><dd>${esc(S.tplName || 'new map')}</dd><dt>Size</dt><dd>${m.W} × ${m.H} cells (${m.W * 1.25} m)${Math.max(m.W, m.H) > BIG_MAP ? '<br><span class="warn">Big map: needs Battle for Bersia MP v1.6 or later on every PC</span>' : ''}${mapSizeOk(m.W) ? '' : `<br><span class="warn">The game cannot play this size (it plays 200, 320, 520 and, with Battle for Bersia, 640 to 1000): removing a prop crashes it and the minimap stays empty.</span><br><button type="button" class="btn" id="bFixSize">Resize to ${goodMapSize(m.W)} × ${goodMapSize(m.W)}</button>`}</dd><dt>Heights</dt><dd>${hmin}–${hmax} cm</dd><dt>Trees</dt><dd>${trees}</dd><dt>Other props</dt><dd>${m.props.length - trees}</dd><dt>Blocked</dt><dd>${(100 * blocked / m.attr.length).toFixed(1)}%</dd><dt>Forest</dt><dd>${(100 * forest / m.attr.length).toFixed(1)}%</dd>` + (m.river ? `<dt>Water</dt><dd>${riverReady(m.river) ? 'at ' + Math.round(m.river.water) + ' cm' : 'unfinished (needs 2 points on each bank)'}</dd>` : '') + (S.stg ? `<dt>Stage file</dt><dd>${S.stg.troops.length} troops, ${S.stg.rects.length} areas</dd>` : '');
  const sel = $('tileset'); sel.value = String(Math.max(0, tilesetIndex(m.tileset)));
  const fx = $('bFixSize'); if (fx) fx.onclick = () => {
    const W2 = goodMapSize(S.m.W);
    S.m = resizeMap(S.m, W2); S.tplBytes = null; S.tplCrc = 0; S.origTiles = null; S.mini = null;
    S.undo = []; S.redo = []; updUndo();   /* the undo steps hold the old size */
    computeTileColours(); fitView(); redrawAll(); refreshInfo(); buildToolOpts();
    toast(`Resized to ${W2} × ${W2}. Everything stays where it was; the new ground on the north and east edges is Block, so nobody walks there (paint it open if you want the room). Export again to get the fixed map (this step cannot be undone).`, 9000);
  };
}
let infoTimer = 0;
const refreshInfoSoon = () => { clearTimeout(infoTimer); infoTimer = setTimeout(refreshInfo, 250); };
function buildTroopList() {
  const list = $('troopList'); list.innerHTML = '';
  if (!S.stg) { $('troopNote').hidden = false; return; }
  $('troopNote').hidden = true;
  const s = S.stg, byP = new Map();
  /* 2026-12-07 (USER: make it very clear what a human slot is): human slots = the seats the lobby's players take, in order;
     computer slots are played by the game. Maps without waves can have 1-6 human slots whatever computer sides they have. */
  const inv = waveModel(s).lines.length > 0;
  const nh = s.playerType.filter(x => x === 1 || x === 2).length;
  if (!inv && s.troops.length) {
    const row = el('div', { class: 'row' }, el('label', { for: 'nPlayers', text: 'Human players' }));
    const sel = el('select', { id: 'nPlayers' });
    const free = s.playerType.filter(x => x === 0).length;
    for (let k = 1; k <= Math.min(6, nh + free); k++) sel.append(el('option', { value: String(k), text: k + (k === 1 ? ' human player' : ' human players') }));
    sel.value = String(nh);
    sel.onchange = () => { pushUndo(); setPlayers(+sel.value); };
    row.append(sel);
    list.append(row);
  }
  list.append(el('p', { class: 'note', text: 'Human player = a seat for a real player: the lobby\'s players take the human slots in order (1st player the first human slot, and so on) and bring their own armies; the troops placed here only mark where they start. Computer = played by the game with the troops placed here.' + (inv ? ' Invasion maps: the game adds extra players itself (up to 6).' : ' A new human player starts with 5 troops in the middle of the map: drag them into place (the whole side moves together).') }));
  /* Test 40 (Keaton's Community Patch 1.0.3 TroopExpansion, per player in our exe): up to 255 troops on the field at once;
     the original game kept a list of 70 and broke past it */
  { const atStart = s.troops.filter(t => t.start).length;
    if (atStart > TROOPS_MAX) list.append(el('p', { class: 'note warn', text: `${atStart} troops start on the field: the game can hold ${TROOPS_MAX} at most. Set some to arrive later or remove them.` }));
    else if (atStart > TROOPS_OLD) list.append(el('p', { class: 'note warn', text: `${atStart} troops start on the field: more than ${TROOPS_OLD} needs Battle for Bersia MP v1.6 or later on every PC (up to ${TROOPS_MAX}). Waves and reinforcements add to this while they are out.` })); }
  for (const t of s.troops) { if (!byP.has(t.player)) byP.set(t.player, []); byP.get(t.player).push(t); }
  for (const [p, ts] of [...byP.entries()].sort((a, b) => a[0] - b[0])) {
    const now = ts.filter(t => t.start).length, pt = s.playerType[p] || 0;
    const b = document.createElement('button'); b.type = 'button'; b.className = 'item';
    b.title = 'Click to find this side on the map. "later" = troops that are not on the field at the start (waves or reinforcements).'; const seat = (pt === 1 || pt === 2) ? s.playerType.slice(0, p + 1).filter(x => x === 1 || x === 2).length : 0;
    b.innerHTML = `<span class="dot" style="background:${PLAYER_COL[p] || '#fff'}"></span><span class="t">Player ${p + 1} · ${seat ? '<b>human</b>, lobby seat ' + seat : sideLabel(p, pt)}</span><span class="n">${ts.length - now ? now + ' + ' + (ts.length - now) + ' later' : now + ' troops'}</span>`;
    b.onclick = () => { const t = ts.find(x => x.start) || ts[0]; selectObj({ type: 'troop', obj: t }); centerOn(t.x, t.y); };
    list.append(b);
  }
  for (const a of s.rects) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'item';
    b.setAttribute('aria-pressed', S.sel && S.sel.obj === a ? 'true' : 'false');
    b.innerHTML = `<span class="dot" style="background:var(--sea);border-radius:2px"></span><span class="t">Area ${a.id} ${esc(a.name)}</span><span class="n">${Math.round(Math.abs(a.r - a.l) / 100)}×${Math.round(Math.abs(a.b - a.t) / 100)} m</span>`;
    b.onclick = () => { selectObj({ type: 'rect', obj: a }); centerOn((a.l + a.r) / 2, (a.t + a.b) / 2); };
    list.append(b);
  }
}
function selectObj(s) { S.sel = s; if (S.tool !== 'select') setTool('select'); else buildToolOpts(); buildTroopList(); needDraw = true; }
function centerOn(x, y) { if (S.v3) { V3.focus(x, y); return; } const [cx, cy] = worldToCell(x, y); S.ox = view.clientWidth / 2 - cx * S.zoom; S.oy = view.clientHeight / 2 - cy * S.zoom; needDraw = true; }

/* ---------- human player slots (2026-12-07: any map without waves; computer slots are left alone) ---------- */
function isVersusStage(s) { return s.playerType.every(x => x === 0 || x === 1) && !waveModel(s).lines.length && s.troops.length && s.troops.every(t => s.playerType[t.player] === 1); }
function setPlayers(n) {
  const s = S.stg, m = S.m, hum = [];
  for (let k = 0; k < 8; k++) if (s.playerType[k] === 1 || s.playerType[k] === 2) hum.push(k);
  const cur = hum.length, vs = isVersusStage(s);
  if (n < cur) {   /* the last human slots go, with their troops */
    const gone = new Set(hum.slice(n));
    s.troops = s.troops.filter(t => !gone.has(t.player));
    for (const k of gone) { s.head[8 + k] = 0; s.head[0x10 + k] = 0; s.head[0x18 + k] = 0; }
  }
  for (let k = cur; k < n; k++) {
    const slot = [0, 1, 2, 3, 4, 5, 6, 7].find(q => s.head[8 + q] === 0); if (slot === undefined) break;
    const src = s.troops.filter(t => t.player === (hum[0] !== undefined ? hum[0] : 0));
    if (!src.length) break;
    const cx = m.W * CELL / 2, cy = m.H * CELL / 2, ang = k * Math.PI / 3, ox = Math.cos(ang) * 1500, oy = Math.sin(ang) * 1500;
    const sx = src.reduce((a, t) => a + t.x, 0) / src.length, sy = src.reduce((a, t) => a + t.y, 0) / src.length;
    for (const t0 of src) {
      const t = addTroop(s, t0, null);
      t.raw[0x24] = slot; refreshTroop(t);
      t.x = cx + ox + (t0.x - sx); t.y = cy + oy + (t0.y - sy); t.dir = t0.dir;
    }
    s.head[8 + slot] = 1;
    /* Versus: each player on its own side (the lobby's teams decide); with computer sides: the players' side */
    s.head[0x10 + slot] = vs ? slot : (hum[0] !== undefined ? s.head[0x10 + hum[0]] : 0);
    s.head[0x18 + slot] = 0;
    hum.push(slot); hum.sort((a, b) => a - b);
  }
  s.troops.forEach((t, i) => t.idx = i);
  s.playerType = Array.from(s.head.subarray(8, 16));
  const nh = s.playerType.filter(x => x === 1 || x === 2).length;
  const nm = $('expName').value.replace(/^\d_/, nh + '_'); if (/^\d_/.test($('expName').value)) { $('expName').value = nm; showNameHint(); }
  S.sel = null; buildTroopList(); refreshInfo(); needDraw = true;
  toast(nh > cur ? `Added ${nh - cur} human player${nh - cur > 1 ? 's' : ''} in the middle of the map - drag them into place.` : nh < cur ? `The map now has ${nh} human player${nh > 1 ? 's' : ''}.` : 'No free slot left for another player (8 slots in all, computer sides included).', 6000);
  if (!$('trigs').hidden) buildTriggers();
}

/* ---------- undo ---------- */
function snapshot() {
  const m = S.m;
  return { tiles: m.tiles.slice(), heights: m.heights.slice(), attr: m.attr.slice(), props: m.props.map(p => ({ ...p })), tileset: m.tileset, tsc: m.tilesetChanged,
    open: m.open ? m.open.data.slice() : null, fuel: m.fuel ? m.fuel.data.slice() : null,
    stg: S.stg ? buildStg(S.stg) : null, river: m.river ? JSON.stringify(m.river) : null, rEd: !!m.riverEdited,
    tint: m.tint ? m.tint.map(L => L ? L.slice() : null) : null };
}
function restore(s) {
  const m = S.m;
  S.psel.clear();
  m.tiles = s.tiles; m.heights = s.heights; m.attr = s.attr; m.props = s.props; m.tileset = s.tileset; m.tilesetChanged = s.tsc;
  if (s.open) m.open.data = s.open; if (s.fuel) m.fuel.data = s.fuel;
  m.river = s.river ? JSON.parse(s.river) : null; m.riverEdited = s.rEd; m.tint = s.tint;
  if (s.stg) { S.stg = parseStg(s.stg); S.sel = null; buildTroopList(); if (!$('waves').hidden) buildWaves(); if (!$('trigs').hidden) buildTriggers(); }
  computeTileColours(); redrawAll(); refreshInfo(); buildToolOpts();
}
function pushUndo() { if (!S.m) return; S.undo.push(snapshot()); if (S.undo.length > 30) S.undo.shift(); S.redo = []; updUndo(); }
function doUndo() { if (!S.undo.length) return; S.redo.push(snapshot()); restore(S.undo.pop()); updUndo(); }
function doRedo() { if (!S.redo.length) return; S.undo.push(snapshot()); restore(S.redo.pop()); updUndo(); }
function updUndo() { $('bUndo').disabled = !S.undo.length; $('bRedo').disabled = !S.redo.length; }

/* ---------- Colour tool (test 46): three colour layers, saved in the map's 'TINT' chunk (core.js) ---------- */
const hexRGB = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const rgbHex = c => '#' + c.map(v => Math.max(0, Math.min(255, v | 0)).toString(16).padStart(2, '0')).join('');
const TINT_SW = [['#808080', 'Grey: no change'], ['#a0a0a0', 'Lighter'], ['#5a5a5a', 'Darker'], ['#d89060', 'Warm / sun-baked'], ['#7f8fb8', 'Cold / frosty'],
  ['#6c9a58', 'Lush green'], ['#a89a52', 'Dry, yellowed'], ['#b05a48', 'Reddish earth'], ['#6a5240', 'Scorched'], ['#8f78a8', 'Dusk violet']];
const tintKs = () => [S.tint.g ? 0 : -1, S.tint.p ? 1 : -1, S.tint.v ? 2 : -1].filter(k => k >= 0);
function tintOpts(box) {
  const T = S.tint, row = (html) => { const r = document.createElement('div'); r.className = 'row'; r.innerHTML = html; box.append(r); return r; };
  const mode = row('<span class="lbl">Mode</span><label class="ck"><input type="radio" name="tm" value="paint"> Paint</label><label class="ck"><input type="radio" name="tm" value="erase"> Erase</label><label class="ck"><input type="radio" name="tm" value="pick"> Pick colour</label>');
  mode.querySelectorAll('input').forEach(i => { i.checked = i.value === T.mode; i.onchange = () => { T.mode = i.value; buildToolOpts(); }; });
  const tg = row('<span class="lbl">Colour on</span><label class="ck"><input type="checkbox" id="tg_g"> Ground</label><label class="ck"><input type="checkbox" id="tg_p"> Props</label><label class="ck"><input type="checkbox" id="tg_v"> Vegetation</label>');
  for (const [id, k] of [['tg_g', 'g'], ['tg_p', 'p'], ['tg_v', 'v']]) { const c = tg.querySelector('#' + id); c.checked = T[k]; c.onchange = () => { T[k] = c.checked; needOver = true; needDraw = true; }; }
  if (T.mode !== 'erase') {
    const cr = row('<label for="tcol">Colour</label><input type="color" id="tcol"><span class="val" id="tcolv"></span>');
    const ci = cr.querySelector('input'), cv = cr.querySelector('.val'); ci.value = T.col;
    const showv = () => { const c = hexRGB(T.col); cv.textContent = c.join(' / ') + (c.every(x => x === 128) ? ' (no change)' : ''); };
    ci.oninput = () => { T.col = ci.value; showv(); }; showv();
    const sw = document.createElement('div'); sw.className = 'tiles'; sw.style.gridTemplateColumns = 'repeat(10, 1fr)';
    for (const [h, n] of TINT_SW) { const b = document.createElement('button'); b.type = 'button'; b.style.background = h; b.title = n; b.setAttribute('aria-label', n); b.onclick = () => { T.col = h; buildToolOpts(); }; sw.append(b); }
    box.append(sw);
  }
  if (T.mode !== 'pick') {
    box.append(sliderT('Strength', 'str', 1, 100, v => v + '%'));
    box.append(sliderT('Soft edge', 'soft', 0, 100, v => v + '%'));
  }
  const how = document.createElement('p'); how.className = 'note';
  how.innerHTML = T.mode === 'pick' ? 'Click the map to take the colour of the first ticked layer there.'
    : 'Ground is coloured smoothly across the brush. A prop, tree or clump of grass takes the colour under its centre, all over. ' +
      '<b>Vegetation</b> = trees, grass, reeds and bushes; everything else (rocks, ruins, walls, burnt bushes...) is a <b>prop</b>. ' +
      'Grey (128 / 128 / 128) is no change. One stroke never goes past the strength you set; go over it again to build up.';
  box.append(how);
  const clr = document.createElement('div'); clr.className = 'row';
  clr.innerHTML = '<span class="lbl">Remove all</span><button type="button" class="btn" data-k="0">Ground</button> <button type="button" class="btn" data-k="1">Props</button> <button type="button" class="btn" data-k="2">Vegetation</button>';
  clr.querySelectorAll('button').forEach(b => b.onclick = () => {
    const m = S.m, k = +b.dataset.k; if (!m || !m.tint || !m.tint[k]) { toast('There is no colour on that layer.'); return; }
    pushUndo(); m.tint[k] = null; needBase = true; needOver = true; needDraw = true; refreshInfoSoon(); toast('Colour removed from the ' + ['ground', 'props', 'vegetation'][k] + '. Undo brings it back.');
  });
  box.append(clr);
}
function sliderT(label, key, min, max, fmt) {
  const id = 'o_t' + key, r = document.createElement('div'); r.className = 'row';
  r.innerHTML = `<label for="${id}">${label}</label><input type="range" id="${id}" min="${min}" max="${max}" step="1" value="${S.tint[key]}"><span class="val"></span>`;
  const inp = r.querySelector('input'), v = r.querySelector('.val'), show = () => v.textContent = fmt(S.tint[key]);
  inp.oninput = () => { S.tint[key] = +inp.value; show(); }; show(); return r;
}
/* the colour factor (value / 128) of layer k for display: per cell (2D) or at a prop (both views) */
const tintCell = (m, k, r, c) => { const L = m.tint && m.tint[k]; if (!L) return null; const i = 3 * ((m.H - 1 - r) * m.W + c); return [L[i], L[i + 1], L[i + 2]]; };
const tintProp = (m, p) => { const k = tintLayerOf(p.id); if (!S.layers.tint || !m.tint || !m.tint[k]) return null; const t = tintAt(m, k, p.x, p.y); return t[0] === 128 && t[1] === 128 && t[2] === 128 ? null : t; };
function tintDab(cx, cy) {
  const m = S.m, T = S.tint, ks = tintKs(); if (!ks.length) { if (!stroke.warned) { stroke.warned = true; toast('Tick Ground, Props or Vegetation first.'); } return; }
  if (T.mode === 'pick') {
    const c = Math.floor(cx), r = Math.floor(cy); if (c < 0 || r < 0 || c >= m.W || r >= m.H) return;
    T.col = rgbHex(tintCell(m, ks[0], r, c) || [128, 128, 128]); stroke.picked = true; return;
  }
  if (!m.tint) m.tint = [null, null, null];
  for (const k of ks) if (!m.tint[k]) m.tint[k] = new Uint8Array(m.W * m.H * 3).fill(128);
  const tgt = T.mode === 'erase' ? [128, 128, 128] : hexRGB(T.col), hard = 1 - T.soft / 100, st = T.str / 100;
  if (!stroke.tw) stroke.tw = new Map();
  cellsInBrush(cx, cy, S.brush, (r, c, d) => {
    const f = d <= hard ? 1 : fall((d - hard) / Math.max(1e-6, 1 - hard)), w = st * f; if (w <= 0) return;
    const key = r * m.W + c, i = 3 * ((m.H - 1 - r) * m.W + c);
    let e = stroke.tw.get(key);
    if (!e) { e = { w: 0, s: ks.map(k => [m.tint[k][i], m.tint[k][i + 1], m.tint[k][i + 2]]) }; stroke.tw.set(key, e); }
    if (w <= e.w) return; e.w = w;
    ks.forEach((k, j) => { for (let ch = 0; ch < 3; ch++) m.tint[k][i + ch] = Math.round(e.s[j][ch] + (tgt[ch] - e.s[j][ch]) * w); });
  });
  needBase = true; needOver = true; needDraw = true;
}

/* ---------- brushes ---------- */
let stroke = null;
const rand = Math.random;
function cellsInBrush(cx, cy, rad, fn) {
  const m = S.m, r2 = rad * rad;
  for (let r = Math.max(0, Math.floor(cy - rad)); r <= Math.min(m.H - 1, Math.ceil(cy + rad)); r++)
    for (let c = Math.max(0, Math.floor(cx - rad)); c <= Math.min(m.W - 1, Math.ceil(cx + rad)); c++) {
      const d2 = (c + 0.5 - cx) ** 2 + (r + 0.5 - cy) ** 2; if (d2 <= r2) fn(r, c, Math.sqrt(d2) / rad);
    }
}
const attrIndex = (r, c) => { const m = S.m; return Math.min(m.ah - 1, Math.floor((m.H - 1 - r) * m.ah / m.H)) * m.aw + Math.min(m.aw - 1, Math.floor(c * m.aw / m.W)); };
const fall = d => { const t = 1 - d; return t * t * (3 - 2 * t); };
function dab(cx, cy) {
  const m = S.m, tool = S.tool, rad = S.brush, st = (tool === 'paint' ? S.pstrength : S.strength) / 100;
  if (['raise', 'lower', 'flatten', 'smooth', 'level'].includes(tool)) {
    const s = m.W + 1, src = tool === 'smooth' ? m.heights.slice() : null;
    for (let r = Math.max(0, Math.floor(cy - rad)); r <= Math.min(m.H, Math.ceil(cy + rad)); r++)
      for (let c = Math.max(0, Math.floor(cx - rad)); c <= Math.min(m.W, Math.ceil(cx + rad)); c++) {
        const d = Math.hypot(c - cx, r - cy) / rad; if (d > 1) continue;
        const f = fall(d), i = r * s + c; let h = m.heights[i];
        if (tool === 'raise') h += 40 * st * f;
        else if (tool === 'lower') h -= 40 * st * f;
        else if (tool === 'flatten') h += (stroke.target - h) * Math.min(1, st * f * 0.6);
        else if (tool === 'level') h += (S.level - h) * Math.min(1, st * f * 1.2);
        else { let sum = 0, n = 0; for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) { const rr = r + dr, cc = c + dc; if (rr >= 0 && rr <= m.H && cc >= 0 && cc <= m.W) { sum += src[rr * s + cc]; n++; } } h += (sum / n - h) * Math.min(1, st * f * 0.8); }
        m.heights[i] = Math.max(0, Math.min(6375, Math.round(h)));
      }
    stroke.heights = true; needBase = true;
  } else if (tool === 'paint') {
    const sel = [...S.tileSel];
    cellsInBrush(cx, cy, rad, (r, c) => {
      if (stroke.done.has(r * m.W + c) || rand() > st) return; stroke.done.add(r * m.W + c);
      const i = r * m.W + c, t = sel[(rand() * sel.length) | 0];
      const fl = S.randFlip ? (() => { const f = rand() * 100; return f < 60 ? 0 : f < 74 ? 1 : f < 88 ? 2 : 3; })() : (m.tiles[i] >> 14) & 3;
      m.tiles[i] = (t & 0x3fff) | (fl << 14);
    });
    needBase = true;
  } else if (tool === 'tint') {
    tintDab(cx, cy);
  } else if (tool === 'pick') {
    if (!stroke.picked) { stroke.picked = new Set(); }
    cellsInBrush(cx, cy, rad, (r, c) => stroke.picked.add(m.tiles[r * m.W + c] & 0x3fff));
    S.tileSel = new Set(stroke.picked);
  } else if (tool === 'block' || tool === 'unblock') {
    cellsInBrush(cx, cy, rad, (r, c) => { const k = attrIndex(r, c); if (tool === 'block') m.attr[k] |= 0x60; else m.attr[k] &= ~0x78; });
    needOver = true;
  } else if (tool === 'forest') {
    const ids = [...S.treeSel]; if (!ids.length) return;
    if (!stroke.occ) { stroke.occ = new Set(); for (const p of m.props) if (isTreeLike(p.id)) stroke.occ.add(Math.floor(m.H - p.y / CELL) * m.W + Math.floor(p.x / CELL)); stroke.nextInst = m.props.reduce((a, p) => Math.max(a, p.inst), 0) + 1; }
    cellsInBrush(cx, cy, rad, (r, c, d) => {
      const key = r * m.W + c; if (stroke.done.has(key)) return; stroke.done.add(key);
      if (rand() > st * fall(d * 0.85)) return;
      const k = attrIndex(r, c); m.attr[k] |= 0x80;
      if (!stroke.occ.has(key) && rand() < S.density / 100) {
        const id = ids[(rand() * ids.length) | 0], x = (c + 0.5) * CELL, y = (m.H - r - 0.5) * CELL;
        const yaw = (rand() * 16) | 0, sc = (rand() * 16) | 0;
        m.props.push({ id, inst: stroke.nextInst++, x, y, h: groundHeight(m, x, y), rot: ((yaw << 20) | (sc << 16) | (((sc << 4) | yaw) & 0xff)) >>> 0 });
        stroke.occ.add(key);
        if (propKind(id) === 'Tree') m.attr[k] |= 0x10;
      }
    });
    S.dirtyForest = true; needOver = true;
  } else if (tool === 'grass') {
    /* 2026-12-07 (Nokinsu): grass painter. Up to 2 tufts per cell at free positions inside it (the game's own maps place thickets
       off the cell centres too); no forest-cover or obstacle bits; the 64x64 fire grid (chunk 5) gets the map's own grass value */
    if (S.grassErase) {
      const r2 = (rad * CELL) ** 2, [wx, wy] = cellToWorld(cx, cy);
      m.props = m.props.filter(p => !(GRASS_SET.has(p.id) && ((p.x - wx) ** 2 + (p.y - wy) ** 2) <= r2));
    } else {
      const ids = [...S.grassSel]; if (!ids.length) return;
      if (!stroke.gocc) {
        stroke.gocc = new Map(); for (const p of m.props) if (GRASS_SET.has(p.id) || isTreeLike(p.id)) { const key = Math.floor(m.H - p.y / CELL) * m.W + Math.floor(p.x / CELL); stroke.gocc.set(key, (stroke.gocc.get(key) || 0) + 1); }
        stroke.nextInst = m.props.reduce((a, p) => Math.max(a, p.inst), 0) + 1;
        const cnt = new Map(); if (m.fuel) for (const v of m.fuel.data) if (v > 0 && v < 255) cnt.set(v, (cnt.get(v) || 0) + 1);
        stroke.gfuel = [...cnt].sort((a, b) => b[1] - a[1])[0]?.[0] || 102;
      }
      const n = 64;
      cellsInBrush(cx, cy, rad, (r, c, d) => {
        const key = r * m.W + c; if (stroke.done.has(key)) return; stroke.done.add(key);
        if (rand() > st * fall(d * 0.85)) return;
        for (let k = 0; k < 2; k++) {
          if ((stroke.gocc.get(key) || 0) >= 2 || rand() >= S.grassDensity / 100) continue;
          const id = ids[(rand() * ids.length) | 0], x = (c + 0.15 + rand() * 0.7) * CELL, y = (m.H - r - 0.85 + rand() * 0.7) * CELL;
          m.props.push({ id, inst: stroke.nextInst++, x, y, h: groundHeight(m, x, y), rot: (rand() * 1024) | 0 });
          stroke.gocc.set(key, (stroke.gocc.get(key) || 0) + 1);
        }
        if (m.fuel && m.fuel.w === n && m.fuel.h === n) { const fk = Math.min(n - 1, Math.floor(r * n / m.H)) * n + Math.min(n - 1, Math.floor(c * n / m.W)); if (m.fuel.data[fk] === 0) m.fuel.data[fk] = stroke.gfuel; }
      });
    }
  } else if (tool === 'clearforest' || tool === 'eraseprop') {
    const r2 = (rad * CELL) ** 2, [wx, wy] = cellToWorld(cx, cy);
    const only = tool === 'clearforest' || S.eraseTreesOnly;
    m.props = m.props.filter(p => !(((p.x - wx) ** 2 + (p.y - wy) ** 2) <= r2 && (!only || isTreeLike(p.id))));
    if (tool === 'clearforest') { cellsInBrush(cx, cy, rad, (r, c) => { m.attr[attrIndex(r, c)] &= ~0x90; }); S.dirtyForest = true; needOver = true; }
  }
  needDraw = true;
}
function endStroke() {
  if (!stroke) return;
  const m = S.m;
  if (stroke.heights) for (const p of m.props) p.h = propHeight(m, p);
  if (S.tool === 'tint' && stroke.picked) { buildToolOpts(); toast('Colour picked: ' + hexRGB(S.tint.col).join(' / ') + '. Choose Paint to use it.'); }
  if (S.tool === 'pick') { buildToolOpts(); toast('Picked ' + S.tileSel.size + ' tile' + (S.tileSel.size === 1 ? '' : 's') + '. Switch to Paint ground to use them.'); }
  stroke = null; refreshInfoSoon();
}

/* ---------- select / drag troops and areas ---------- */
function hitTest(sx, sy) {
  if (!S.stg) return null;
  /* 2026-12-07 (Nokinsu: "can't resize the spawn area anymore"): a corner of ANY area (all four, no need to select it first) wins
     over troops standing near it - before, only the selected area had four corners and a troop within 12 px took the click */
  if (S.layers.areas) {
    const order = S.sel && S.sel.type === 'rect' ? [S.sel.obj, ...S.stg.rects.filter(r => r !== S.sel.obj)] : S.stg.rects;
    for (const a of order) {
      if (!S.stg.rects.includes(a)) continue;
      const [x1, y1] = toScreen(...worldToCell(Math.min(a.l, a.r), Math.max(a.t, a.b))), [x2, y2] = toScreen(...worldToCell(Math.max(a.l, a.r), Math.min(a.t, a.b)));
      const xmax = a.r >= a.l ? 'r' : 'l', xmin = xmax === 'r' ? 'l' : 'r', ymax = a.b >= a.t ? 'b' : 't', ymin = ymax === 'b' ? 't' : 'b';
      for (const [hx, hy, xk, yk, cur] of [[x2, y2, xmax, ymin, 'nwse'], [x1, y1, xmin, ymax, 'nwse'], [x2, y1, xmax, ymax, 'nesw'], [x1, y2, xmin, ymin, 'nesw']])
        if (Math.abs(sx - hx) <= 9 && Math.abs(sy - hy) <= 9) return { type: 'rect', obj: a, corner: { xk, yk, cur } };
    }
  }
  if (S.layers.troops) {
    let best = null, bd = 12;
    for (const t of S.stg.troops) { if (!t.start && !S.layers.later) continue; const [x, y] = toScreen(...worldToCell(t.x, t.y)); const d = Math.hypot(x - sx, y - sy); if (d < bd) { bd = d; best = t; } }
    if (best) return { type: 'troop', obj: best };
  }
  if (S.layers.areas) {
    const corners = (a, all) => {
      const [x1, y1] = toScreen(...worldToCell(Math.min(a.l, a.r), Math.max(a.t, a.b))), [x2, y2] = toScreen(...worldToCell(Math.max(a.l, a.r), Math.min(a.t, a.b)));
      const xmax = a.r >= a.l ? 'r' : 'l', xmin = xmax === 'r' ? 'l' : 'r', ymax = a.b >= a.t ? 'b' : 't', ymin = ymax === 'b' ? 't' : 'b';
      const cs = [[x2, y2, xmax, ymin, 'nwse']];
      if (all) cs.push([x1, y1, xmin, ymax, 'nwse'], [x2, y1, xmax, ymax, 'nesw'], [x1, y2, xmin, ymin, 'nesw']);
      for (const [hx, hy, xk, yk, cur] of cs) if (Math.abs(sx - hx) <= 9 && Math.abs(sy - hy) <= 9) return { type: 'rect', obj: a, corner: { xk, yk, cur } };
      return null;
    };
    if (S.sel && S.sel.type === 'rect' && S.stg.rects.includes(S.sel.obj)) { const c = corners(S.sel.obj, true); if (c) return c; }
    for (const a of S.stg.rects) { const c = corners(a, false); if (c) return c; }
    for (const a of S.stg.rects.slice().reverse()) {
      const [x1, y1] = toScreen(...worldToCell(Math.min(a.l, a.r), Math.max(a.t, a.b))), [x2, y2] = toScreen(...worldToCell(Math.max(a.l, a.r), Math.min(a.t, a.b)));
      if (sx >= x1 && sx <= x2 && sy >= y1 && sy <= y2) return { type: 'rect', obj: a };
    }
  }
  return null;
}
const clampW = v => Math.max(0, Math.min(S.m.W * CELL, v));
const clampH = v => Math.max(0, Math.min(S.m.H * CELL, v));

/* ---------- prop selection, copy and paste ---------- */
let lastCell = null;   /* map cell under the pointer in either view: where Ctrl+V pastes */
function propHit2(p) {
  let best = null, bd = Math.max(7, S.zoom * 0.6);
  for (const q of S.m.props) { const [x, y] = toScreen(...worldToCell(q.x, q.y)), d = Math.hypot(x - p.sx, y - p.sy); if (d < bd) { bd = d; best = q; } }
  return best;
}
const blocksCell = id => propGroup(id) === 'rocks' || propGroup(id) === 'build';
/* A rock or building marks the cell it stands on as a soft obstacle (0x10, as the game's maps mark trees and small props):
   soldiers step round it. USER 2026-12-04 (deep dive, Nokinsu's spinning troops): it used to be 0x20 alone, which the game's own
   maps never have - 0x20 is only ever used together with 0x40 (0x60, solid ground with no route over it), and a lone 0x20 cell
   in the middle of walkable ground makes every soldier that touches it get thrown back out (K2Unit::ResolveTerrainCollision). */
function markProp(q) { const m = S.m, c = Math.floor(q.x / CELL), r = Math.floor(m.H - q.y / CELL); if (blocksCell(q.id) && c >= 0 && r >= 0 && c < m.W && r < m.H) m.attr[attrIndex(r, c)] |= 0x10; }
/* ---- Block round props (USER 2026-12-03, Keaton: tents and walls need solid ground under them; the game's own maps
   leave camp pieces walk-through). The prop's ground outline comes from its model (Game look) or, without it, from the
   rough shape the 3D view draws. Every Block cell whose middle is inside the outline, or within 60 of it, gets 0x60. ---- */
const fpCache = new Map();
function propFootprint(id) {   /* -> Promise<Float32Array of triangles as x,z pairs in model space (z north)> */
  if (fpCache.has(id)) return fpCache.get(id);
  const rough = () => {
    const k = propKind(id), g = propGroup(id), box = (w, d) => { const a = w / 2, b = d / 2; return new Float32Array([-a, -b, a, -b, a, b, -a, -b, a, b, -a, b]); };
    const circ = r => { const t = []; for (let i = 0; i < 16; i++) { const a0 = i / 16 * 6.2832, a1 = (i + 1) / 16 * 6.2832; t.push(0, 0, Math.cos(a0) * r, Math.sin(a0) * r, Math.cos(a1) * r, Math.sin(a1) * r); } return new Float32Array(t); };
    if (g === 'build') { if (/Camp/.test(k)) return circ(230); if (/Tombstone/.test(k)) return box(70, 40); if (/Ruin/.test(k)) return box(/large/.test(k) ? 700 : /medium/.test(k) ? 500 : 320, 260); return box(520, 180); }
    if (g === 'rocks') return circ(220);
    return circ(40);
  };
  const pr = (async () => {
    const nm = GA.ready && GA.hasProps ? GA.modelFor(id) : null;
    if (nm) try {
      const b = await GA.read(nm), objs = b ? GA.smfx(b) : [], t = [];
      for (const o of objs) for (let i = 0; i + 2 < o.tris.length; i += 3) {
        const v = [o.tris[i], o.tris[i + 1], o.tris[i + 2]];
        if (v.every(k => o.pos[k * 3 + 1] > 600)) continue;   /* only what stands near the ground */
        for (const k of v) t.push(o.pos[k * 3], o.pos[k * 3 + 2]);
      }
      if (t.length) return new Float32Array(t);
    } catch (_) {}
    return rough();
  })();
  fpCache.set(id, pr); return pr;
}
async function blockRoundProps(list) {
  const m = S.m; if (!m || !list.length) return;
  const fps = new Map(); for (const q of list) if (!fps.has(q.id)) fps.set(q.id, await propFootprint(q.id));
  pushUndo();
  const cw = m.W * CELL / m.aw, ch = m.H * CELL / m.ah, M = 60;
  const segD = (px, py, ax, ay, bx, by) => { const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy, t = L ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / L)) : 0; return Math.hypot(px - ax - dx * t, py - ay - dy * t); };
  let n = 0;
  for (const q of list) {
    const T = fps.get(q.id), yaw = (q.rot & 0x3ff) / 1024 * 6.2832, c = Math.cos(yaw), s = Math.sin(yaw);
    for (let i = 0; i < T.length; i += 6) {
      const P = [0, 2, 4].map(k => [q.x + c * T[i + k] - s * T[i + k + 1], q.y + s * T[i + k] + c * T[i + k + 1]]);
      const x0 = Math.min(P[0][0], P[1][0], P[2][0]) - M, x1 = Math.max(P[0][0], P[1][0], P[2][0]) + M, y0 = Math.min(P[0][1], P[1][1], P[2][1]) - M, y1 = Math.max(P[0][1], P[1][1], P[2][1]) + M;
      for (let ar = Math.max(0, Math.floor(y0 / ch)); ar <= Math.min(m.ah - 1, Math.floor(y1 / ch)); ar++) for (let ac = Math.max(0, Math.floor(x0 / cw)); ac <= Math.min(m.aw - 1, Math.floor(x1 / cw)); ac++) {
        const k = ar * m.aw + ac; if ((m.attr[k] & 0x60) === 0x60) continue;
        const px = (ac + 0.5) * cw, py = (ar + 0.5) * ch, [[ax, ay], [bx, by], [qx, qy]] = P;
        const s1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax), s2 = (qx - bx) * (py - by) - (qy - by) * (px - bx), s3 = (ax - qx) * (py - qy) - (ay - qy) * (px - qx);
        const inside = (s1 >= 0 && s2 >= 0 && s3 >= 0) || (s1 <= 0 && s2 <= 0 && s3 <= 0);
        if (inside || Math.min(segD(px, py, ax, ay, bx, by), segD(px, py, bx, by, qx, qy), segD(px, py, qx, qy, ax, ay)) <= M) { m.attr[k] |= 0x60; n++; }
      }
    }
  }
  needOver = true; needDraw = true; refreshInfoSoon();
  toast(n ? `Blocked ${n} cells round ${list.length} prop${list.length === 1 ? '' : 's'}: no troop can walk through ${list.length === 1 ? 'it' : 'them'} now.` : 'Those props already stand on Block.');
}
function endPropDrag() {
  if (!drag) return;
  if (drag.props && drag.moved) { for (const q of S.psel) markProp(q); needOver = true; refreshInfoSoon(); }
  if (drag.box) {
    const x0 = Math.min(drag.c0[0], drag.c1[0]), x1 = Math.max(drag.c0[0], drag.c1[0]), y0 = Math.min(drag.c0[1], drag.c1[1]), y1 = Math.max(drag.c0[1], drag.c1[1]);
    if (x1 - x0 > 0.05 || y1 - y0 > 0.05) for (const q of S.m.props) { const [cx, cy] = worldToCell(q.x, q.y); if (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) S.psel.add(q); }
    buildToolOpts();
  }
  if (drag.props || drag.box) { drag = null; needDraw = true; }
}
/* 2026-12-07 (Nokinsu: "stack props on each other, flying props"): the top of a prop's model, from the game's own model (Game look) */
const propTopCache = new Map();
async function propTop(id) {
  if (propTopCache.has(id)) return propTopCache.get(id);
  let top = null;
  const nm = GA.ready && GA.hasProps ? GA.modelFor(id) : null;
  if (nm) try { const b = await GA.read(nm), objs = b ? GA.smfx(b) : []; for (const o of objs) for (let i = 1; i < o.pos.length; i += 3) top = Math.max(top ?? -1e9, o.pos[i]); } catch (_) {}
  if (top != null) propTopCache.set(id, top);
  return top;
}
/* puts q on top of the highest other prop whose spot it is on (within 1.5 cells); needs Game look for the model heights */
async function stackOnto(q) {
  const m = S.m, near = m.props.filter(o => o !== q && Math.hypot(o.x - q.x, o.y - q.y) < 1.5 * CELL);
  let best = null;
  for (const o of near) { const t = await propTop(o.id); if (t == null) continue; const top = o.h + t; if (best == null || top > best) best = top; }
  if (best == null) { toast(GA.ready && GA.hasProps ? 'No prop under that spot to stack on: placed on the ground.' : 'Stacking needs Game look on (it reads each model\'s height). Placed on the ground.'); return; }
  q.lift = Math.round(best - groundHeight(m, q.x, q.y)); q.h = propHeight(m, q); delete q.orig;
  toast('Stacked: ' + (q.lift / 100).toFixed(1) + ' m above the ground.'); needDraw = true;
}
function liftSel(v, rel) {
  const m = S.m; if (!S.psel.size) return; pushUndo();
  for (const q of S.psel) { q.lift = Math.round(rel ? (q.lift || 0) + v : v); q.h = propHeight(m, q); delete q.orig; }
  buildToolOpts(); needDraw = true;
}
function copyProps() {
  if (!S.psel.size) return;
  const a = [...S.psel], cx = a.reduce((s, q) => s + q.x, 0) / a.length, cy = a.reduce((s, q) => s + q.y, 0) / a.length;
  S.clip = a.map(q => ({ id: q.id, dx: q.x - cx, dy: q.y - cy, rot: q.rot >>> 0, lift: q.lift || 0 }));
  toast('Copied ' + a.length + ' prop' + (a.length === 1 ? '' : 's') + '. Ctrl+V pastes them where the pointer is.');
  buildToolOpts();
}
function pasteProps(at) {
  const m = S.m; if (!m || !S.clip) return;
  let [wx, wy] = at || (lastCell ? cellToWorld(lastCell[0], lastCell[1]) : [m.W * CELL / 2, m.H * CELL / 2]);
  if (!(wx >= 0 && wy >= 0 && wx <= m.W * CELL && wy <= m.H * CELL)) [wx, wy] = [m.W * CELL / 2, m.H * CELL / 2];
  pushUndo();
  let inst = m.props.reduce((a, q) => Math.max(a, q.inst), 0);
  S.psel.clear();
  for (const c of S.clip) {
    const x = Math.max(0, Math.min(m.W * CELL, wx + c.dx)), y = Math.max(0, Math.min(m.H * CELL, wy + c.dy));
    const q = { id: c.id, inst: ++inst, x, y, lift: c.lift || 0, rot: c.rot }; q.h = propHeight(m, q);
    m.props.push(q); markProp(q); S.psel.add(q);
  }
  if (S.tool !== 'selprop') setTool('selprop'); else buildToolOpts();
  needOver = true; needDraw = true; refreshInfoSoon();
  toast('Pasted ' + S.clip.length + ' prop' + (S.clip.length === 1 ? '' : 's') + '. Drag them to fine-tune.');
}
function deleteProps() {
  if (!S.psel.size) return;
  pushUndo(); const n = S.psel.size;
  S.m.props = S.m.props.filter(q => !S.psel.has(q)); S.psel.clear();
  buildToolOpts(); needOver = true; needDraw = true; refreshInfoSoon();
  toast('Removed ' + n + ' prop' + (n === 1 ? '' : 's') + '. Ctrl+Z brings them back.');
}
/* turn the selection by 15 degrees: each prop turns and the group turns around its centre (the 3D view's convention) */
function turnProps(dir) {
  if (!S.psel.size) return;
  pushUndo();
  const a = [...S.psel], m = S.m, cx = a.reduce((s, q) => s + q.x, 0) / a.length, cy = a.reduce((s, q) => s + q.y, 0) / a.length;
  const d = dir * 1024 / 24, ang = d / 1024 * 2 * Math.PI, c = Math.cos(ang), s = Math.sin(ang);
  for (const q of a) {
    const dx = q.x - cx, dy = q.y - cy;
    if (a.length > 1) { q.x = Math.max(0, Math.min(m.W * CELL, cx + c * dx - s * dy)); q.y = Math.max(0, Math.min(m.H * CELL, cy + s * dx + c * dy)); q.h = propHeight(m, q); }
    q.rot = ((q.rot & ~0x3ff) | ((Math.round((q.rot & 0x3ff) + d) % 1024 + 1024) & 0x3ff)) >>> 0;
    delete q.orig;
  }
  if (a.length > 1) { for (const q of a) markProp(q); needOver = true; }
  needDraw = true;
}

/* ---------- water (one river or lake per map; core.js parseRiver / riverOutline / riverMask) ---------- */
function newRiver() {
  const m = S.m; let lo = 1e9; for (const v of m.heights) lo = Math.min(lo, v);
  const lv = Math.max(50, Math.round((lo + 100) / 25) * 25);
  m.river = { flood: lv + 50, water: lv, cur: 0, curF: 0, i20: 5, i24: 1, A: [], B: [] }; m.riverEdited = true; S.bank = 'A';
}
function waterPointAt(p) {   /* a bank point within 9 px of the pointer */
  const r = S.m.river; if (!r) return null; let best = null, bd = 9;
  for (const k of ['A', 'B']) r[k].forEach((q, i) => { const [sx, sy] = toScreen(...worldToCell(q.x, q.y)), d = Math.hypot(sx - p.sx, sy - p.sy); if (d < bd) { bd = d; best = { bank: k, i }; } });
  return best;
}
function waterDown(p, e) {
  const m = S.m;
  if (p.cx < 0 || p.cy < 0 || p.cx > m.W || p.cy > m.H) return;
  const hitp = m.river && !S.v3 ? waterPointAt(p) : null;   /* moving and removing points is done on the 2D map */
  if (hitp && e.altKey) { pushUndo(); m.river[hitp.bank].splice(hitp.i, 1); m.riverEdited = true; buildToolOpts(); needDraw = true; return; }
  if (hitp) { S.bank = hitp.bank; drag = { wpt: true, bank: hitp.bank, i: hitp.i, moved: false }; buildToolOpts(); needDraw = true; return; }
  pushUndo();
  if (!m.river) newRiver();
  const [wx, wy] = cellToWorld(p.cx, p.cy);
  m.river[S.bank].push({ x: clampW(wx), y: clampH(wy), h: 0 }); m.riverEdited = true;
  if (S.bank === 'A' && m.river.A.length >= 2 && !m.river.B.length && m.river.A.length === 2) toast('Bank 1 started. Carry on along this shore, then pick Bank 2 and click along the other shore, starting from the same end.', 7000);
  buildToolOpts(); refreshInfoSoon(); needDraw = true;
}
function drawWater2D(w, h) {
  const m = S.m, r = m.river, Z = S.zoom, o = riverOutline(r, 120);
  if (o) {
    vctx.beginPath(); o.poly.forEach((q, i) => { const [sx, sy] = toScreen(...worldToCell(q.x, q.y)); if (i) vctx.lineTo(sx, sy); else vctx.moveTo(sx, sy); }); vctx.closePath();
    vctx.fillStyle = 'rgba(60,130,200,.38)'; vctx.fill();
  }
  if (S.tool !== 'water' && Z < 1.2) return;
  for (const k of ['A', 'B']) {
    const P = r[k], on = S.tool === 'water' && S.bank === k;
    vctx.strokeStyle = on ? '#bfe6ff' : 'rgba(150,200,240,.8)'; vctx.lineWidth = on ? 2 : 1.2;
    vctx.beginPath(); P.forEach((q, i) => { const [sx, sy] = toScreen(...worldToCell(q.x, q.y)); if (i) vctx.lineTo(sx, sy); else vctx.moveTo(sx, sy); }); vctx.stroke();
    if (S.tool !== 'water') continue;
    P.forEach((q, i) => {
      const [sx, sy] = toScreen(...worldToCell(q.x, q.y));
      vctx.fillStyle = on ? '#ffffff' : '#8fc4ea'; vctx.strokeStyle = '#0b2a40'; vctx.lineWidth = 1.5;
      vctx.beginPath(); vctx.arc(sx, sy, i === 0 ? 5.5 : 4, 0, 6.283); vctx.fill(); vctx.stroke();
      if (i === 0) { vctx.fillStyle = '#e8f4ff'; vctx.font = '600 11px "IBM Plex Sans", sans-serif'; vctx.fillText(k === 'A' ? '1' : '2', sx + 7, sy - 6); }
    });
  }
}
function waterOpts() {
  const m = S.m, r = m && m.river, out = [];
  const note = html => { const n = document.createElement('p'); n.className = 'note'; n.innerHTML = html; out.push(n); };
  const btnRow = () => { const d = document.createElement('div'); d.className = 'row'; out.push(d); return d; };
  const btn = (row, t, fn, dis) => { const x = document.createElement('button'); x.type = 'button'; x.className = 'btn'; x.textContent = t; x.onclick = fn; x.disabled = !!dis; row.append(x); return x; };
  if (!m) return out;
  const pick = document.createElement('div'); pick.className = 'row'; pick.setAttribute('role', 'radiogroup'); pick.setAttribute('aria-label', 'Which bank to draw');
  for (const [k, t] of [['A', 'Bank 1'], ['B', 'Bank 2']]) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'btn'; b.setAttribute('aria-pressed', S.bank === k ? 'true' : 'false');
    b.textContent = t + ' (' + (r ? r[k].length : 0) + ' points)'; b.onclick = () => { S.bank = k; buildToolOpts(); needDraw = true; }; pick.append(b);
  }
  out.push(pick);
  if (!r || !riverReady(r)) note('Click on the map to put down points for <b>' + (S.bank === 'A' ? 'bank 1' : 'bank 2') + '</b>. Each bank needs at least 2 points. Draw both banks <b>from the same end</b> (for a river, both from its source); for a lake, go along both shores from the left tip to the right tip.');
  if (r) {
    const lv = document.createElement('div'); lv.className = 'row';
    lv.innerHTML = '<label for="o_wl">Water height</label><input type="number" id="o_wl" min="0" max="6000" step="25" style="width:100px"><span class="note">cm</span>';
    const i = lv.querySelector('input'); i.value = Math.round(r.water);
    i.onchange = () => { pushUndo(); r.water = Math.max(0, Math.min(6000, +i.value || 0)); r.flood = r.water + 50; m.riverEdited = true; needDraw = true; refreshInfoSoon(); };
    out.push(lv);
    let lo = 1e9, hi = -1e9, wet = 0, n = 0; const o = riverOutline(r, 80);
    if (o) { const cw = m.W * CELL / 128; for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const wx = (x + 0.5) * cw, wy = (y + 0.5) * m.H * CELL / 128; if (!insidePoly(o.poly, wx, wy)) continue; const g = groundHeight(m, wx, wy); n++; lo = Math.min(lo, g); hi = Math.max(hi, g); if (g < r.water - 100) wet++; } }
    if (n) note(`Ground under the water: ${Math.round(lo)}–${Math.round(hi)} cm. Deep water (more than 1 m, where troops drift and slowly drown): <b>${Math.round(100 * wet / n)}%</b> of it. The water only shows where it is higher than the ground, so dig the bed below the water height.`);
    const dig = document.createElement('div'); dig.className = 'row';
    dig.innerHTML = '<label for="o_dd">Bed depth</label><input type="number" id="o_dd" min="50" max="1500" step="25" style="width:100px"><span class="note">cm below the water</span>';
    const di = dig.querySelector('input'); di.value = S.digDepth; di.onchange = () => S.digDepth = Math.max(50, Math.min(1500, +di.value || 250));
    out.push(dig);
    const b1 = btnRow();
    btn(b1, 'Dig the bed', digRiverBed, !riverReady(r));
    btn(b1, 'Block the water', () => blockWater(true), !riverReady(r));
    btn(b1, 'Unblock', () => blockWater(false), !riverReady(r));
    const b2 = btnRow();
    btn(b2, 'Clear bank ' + (S.bank === 'A' ? '1' : '2'), () => { pushUndo(); r[S.bank] = []; m.riverEdited = true; buildToolOpts(); needDraw = true; }, !r[S.bank].length);
    btn(b2, 'Remove the water', () => { pushUndo(); m.river = null; m.riverEdited = true; buildToolOpts(); refreshInfoSoon(); needDraw = true; toast('Water removed. Ctrl+Z brings it back.'); });
    note('<b>Dig the bed</b> lowers the ground inside the water to the bed depth, sloping up to just under the surface at the banks, and clears the trees and bushes that end up under water. <b>Block the water</b> marks the wet part as Block, so troops go round it instead of wading.');
  }
  return out;
}
/* distance (world units) from a point to the water's outline */
function distToOutline(poly, x, y) {
  let d = 1e12;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[j], b = poly[i], dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy;
    const t = L ? Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / L)) : 0;
    d = Math.min(d, Math.hypot(a.x + dx * t - x, a.y + dy * t - y));
  }
  return d;
}
function digRiverBed() {
  const m = S.m, r = m.river, o = riverOutline(r, 160); if (!o) return;
  pushUndo();
  const s = m.W + 1, slope = 4 * CELL; let n = 0;
  for (let row = 0; row <= m.H; row++) for (let c = 0; c <= m.W; c++) {
    const x = c * CELL, y = (m.H - row) * CELL;
    if (!insidePoly(o.poly, x, y)) continue;
    const f = Math.min(1, distToOutline(o.poly, x, y) / slope), target = r.water - 40 - (S.digDepth - 40) * f, i = row * s + c;
    if (m.heights[i] > target) { m.heights[i] = Math.max(0, Math.round(target)); n++; }
  }
  /* trees and undergrowth under the water go (and their forest cover); other props stay */
  const before = m.props.length;
  m.props = m.props.filter(q => { const k = propKind(q.id); return !((k === 'Tree' || k === 'Undergrowth') && insidePoly(o.poly, q.x, q.y) && groundHeight(m, q.x, q.y) < r.water); });
  const trees = before - m.props.length;
  for (let ar = 0; ar < m.ah; ar++) for (let ac = 0; ac < m.aw; ac++) { const x = (ac + 0.5) * m.W * CELL / m.aw, y = (ar + 0.5) * m.H * CELL / m.ah; if (insidePoly(o.poly, x, y) && groundHeight(m, x, y) < r.water) m.attr[ar * m.aw + ac] &= ~0x90; }
  S.psel.clear(); S.dirtyForest = true;
  for (const q of m.props) q.h = propHeight(m, q);
  m.riverEdited = true; needBase = true; needOver = true; needDraw = true; buildToolOpts(); refreshInfoSoon();
  toast((n ? 'Dug the bed: ' + n + ' height points lowered' : 'The ground there was already below the bed depth') + (trees ? ', ' + trees + ' trees and bushes under the water removed.' : '.'));
}
function blockWater(on) {
  const m = S.m, r = m.river, o = riverOutline(r, 160); if (!o) return;
  pushUndo(); let n = 0;
  for (let ar = 0; ar < m.ah; ar++) for (let ac = 0; ac < m.aw; ac++) {
    const x = (ac + 0.5) * m.W * CELL / m.aw, y = (ar + 0.5) * m.H * CELL / m.ah;
    if (!insidePoly(o.poly, x, y) || groundHeight(m, x, y) >= r.water) continue;
    const k = ar * m.aw + ac, was = m.attr[k];
    m.attr[k] = on ? was | 0x60 : was & ~0x60; if (m.attr[k] !== was) n++;
  }
  needOver = true; needDraw = true; refreshInfoSoon();
  toast(on ? `Blocked ${n} cells of water. Troops will go round it.` : `Opened ${n} cells of water.`);
}

/* ---------- pointer ---------- */
let drag = null;
function cellAt(e) { const r = view.getBoundingClientRect(); const sx = e.clientX - r.left, sy = e.clientY - r.top; return { sx, sy, cx: (sx - S.ox) / S.zoom, cy: (sy - S.oy) / S.zoom }; }
view.addEventListener('contextmenu', e => e.preventDefault());
/* toolDown / toolMove: the tool logic shared by the 2D map and the 3D view. p = { sx, sy, cx, cy } (screen px, map cells);
   hit(p) finds a troop or spawn area under the pointer in that view. */
function toolDown(p, e, hit) {
  if (S.tool === 'water') { waterDown(p, e); return; }
  if (S.tool === 'selprop') {
    const h = S.layers.props ? hit(p, 'prop') : null, add = e.shiftKey || e.ctrlKey || e.metaKey, [wx, wy] = cellToWorld(p.cx, p.cy);
    if (h) {
      if (add) { if (S.psel.has(h)) S.psel.delete(h); else S.psel.add(h); }
      else if (!S.psel.has(h)) { S.psel.clear(); S.psel.add(h); }
      if (S.psel.has(h)) drag = { props: true, wx, wy, moved: false };
    } else { if (!add) S.psel.clear(); drag = { box: true, c0: [p.cx, p.cy], c1: [p.cx, p.cy] }; }
    buildToolOpts(); needDraw = true; return;
  }
  if (S.tool === 'select') {
    const h = hit(p);
    S.sel = h; buildToolOpts(); buildTroopList();
    if (h) { pushUndo(); const [wx, wy] = cellToWorld(p.cx, p.cy); drag = { sel: h, wx, wy }; }
    needDraw = true; return;
  }
  if (S.tool === 'prop') {
    if (S.propSel == null) return;
    const m = S.m, c = Math.floor(p.cx), r = Math.floor(p.cy);
    if (c < 0 || r < 0 || c >= m.W || r >= m.H) return;
    pushUndo();
    const [x, y] = e.shiftKey ? cellToWorld(p.cx, p.cy) : [(c + 0.5) * CELL, (m.H - r - 0.5) * CELL];
    const inst = m.props.reduce((a, q) => Math.max(a, q.inst), 0) + 1, yaw = Math.round(S.facing / 360 * 1024) & 0x3ff;
    const q = { id: S.propSel, inst, x, y, lift: Math.round(S.propLift * 100), rot: S.propSel === 420 ? (0x00640000 | yaw) >>> 0 : yaw };
    q.h = propHeight(m, q); m.props.push(q);
    if (q.lift <= 50 && (propGroup(S.propSel) === 'rocks' || propGroup(S.propSel) === 'build')) m.attr[attrIndex(r, c)] |= 0x10;
    if (S.propStack) stackOnto(q);
    needOver = true; needDraw = true; refreshInfoSoon(); return;
  }
  if (brushTools.has(S.tool)) {
    pushUndo();
    stroke = { done: new Set(), target: groundHeight(S.m, ...cellToWorld(p.cx, p.cy)) };
    dab(p.cx, p.cy);
  }
}
function showPos(p) {
  if (!S.m) return;
  lastCell = [p.cx, p.cy];
  const [wx, wy] = cellToWorld(p.cx, p.cy);
  if (p.cx >= 0 && p.cy >= 0 && p.cx < S.m.W && p.cy < S.m.H) $('hudPos').textContent = `${(wx / 100).toFixed(1)} m E · ${(wy / 100).toFixed(1)} m N · height ${Math.round(groundHeight(S.m, wx, wy))} cm`;
  else $('hudPos').textContent = 'outside the map';
}
function toolMove(p) {
  if (drag && drag.wpt) {
    const [wx, wy] = cellToWorld(p.cx, p.cy), m = S.m;
    if (!drag.moved) { pushUndo(); drag.moved = true; drag.pt = m.river[drag.bank][drag.i]; }
    drag.pt.x = clampW(wx); drag.pt.y = clampH(wy); m.riverEdited = true; needDraw = true; return;
  }
  if (drag && drag.props) {
    const [wx, wy] = cellToWorld(p.cx, p.cy), m = S.m;
    if (!drag.moved) { if (Math.hypot(wx - drag.wx, wy - drag.wy) < 20) return; pushUndo(); drag.moved = true; }
    let dx = wx - drag.wx, dy = wy - drag.wy;
    for (const q of S.psel) { dx = Math.max(-q.x, Math.min(m.W * CELL - q.x, dx)); dy = Math.max(-q.y, Math.min(m.H * CELL - q.y, dy)); }
    for (const q of S.psel) { q.x += dx; q.y += dy; q.h = propHeight(m, q); delete q.orig; }
    drag.wx += dx; drag.wy += dy; needDraw = true; return;
  }
  if (drag && drag.box) { drag.c1 = [p.cx, p.cy]; needDraw = true; return; }
  if (drag && drag.sel) {
    const [wx, wy] = cellToWorld(p.cx, p.cy), dx = wx - drag.wx, dy = wy - drag.wy; drag.wx = wx; drag.wy = wy;
    const s = drag.sel;
    if (s.type === 'troop') {
      const list = S.moveSide ? S.stg.troops.filter(t => t.player === s.obj.player) : [s.obj];
      for (const t of list) { t.x = clampW(t.x + dx); t.y = clampH(t.y + dy); }
    } else if (s.corner) { const a = s.obj; a[s.corner.xk] = clampW(a[s.corner.xk] + dx); a[s.corner.yk] = clampH(a[s.corner.yk] + dy); }
    else { const a = s.obj; a.l = clampW(a.l + dx); a.r = clampW(a.r + dx); a.t = clampH(a.t + dy); a.b = clampH(a.b + dy); }
    needDraw = true; return;
  }
  if (stroke) dab(p.cx, p.cy);
  needDraw = true;
}
view.addEventListener('pointerdown', e => {
  if (!S.m) return;
  view.setPointerCapture(e.pointerId);
  const p = cellAt(e);
  if (e.button === 1 || e.button === 2 || S.tool === 'pan') { drag = { pan: true, sx: p.sx, sy: p.sy, ox: S.ox, oy: S.oy }; view.style.cursor = 'grabbing'; return; }
  toolDown(p, e, (q, k) => k === 'prop' ? propHit2(q) : hitTest(q.sx, q.sy));
});
view.addEventListener('pointermove', e => {
  const p = cellAt(e); mouse = { sx: p.sx, sy: p.sy, inside: true };
  showPos(p);
  if (drag && drag.pan) { S.ox = drag.ox + p.sx - drag.sx; S.oy = drag.oy + p.sy - drag.sy; needDraw = true; return; }
  if (!drag && S.tool === 'select' && !S.v3) { const h = hitTest(p.sx, p.sy); view.style.cursor = h && h.corner ? h.corner.cur + '-resize' : h ? 'move' : 'default'; }
  toolMove(p);
});
const endPointer = () => { endPropDrag(); if (drag && (drag.sel || drag.wpt)) { buildToolOpts(); buildTroopList(); } drag = null; endStroke(); view.style.cursor = S.tool === 'pan' ? 'grab' : S.tool === 'select' ? 'default' : 'crosshair'; };
view.addEventListener('pointerup', endPointer);
view.addEventListener('pointercancel', endPointer);
view.addEventListener('pointerleave', () => { mouse.inside = false; needDraw = true; });
view.addEventListener('wheel', e => {
  if (!S.m) return; e.preventDefault();
  const p = cellAt(e), f = Math.exp(-e.deltaY * 0.0015), z = Math.max(0.4, Math.min(24, S.zoom * f));
  S.ox = p.sx - p.cx * z; S.oy = p.sy - p.cy * z; S.zoom = z; $('hudZoom').textContent = Math.round(z * 100 / 3) + '%'; needDraw = true;
}, { passive: false });
window.addEventListener('keydown', e => {
  if (e.target.matches('input, select, textarea')) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? doRedo() : doUndo(); }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); doRedo(); }
  else if (e.key === '[') { S.brush = Math.max(1, S.brush - 1); buildToolOpts(); needDraw = true; }
  else if (e.key === ']') { S.brush = Math.min(40, S.brush + 1); buildToolOpts(); needDraw = true; }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c' && S.psel.size) { e.preventDefault(); copyProps(); }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'v' && S.clip && S.m) { e.preventDefault(); pasteProps(); }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a' && S.tool === 'selprop' && S.m) { e.preventDefault(); for (const q of S.m.props) S.psel.add(q); buildToolOpts(); needDraw = true; }
  else if ((e.key === 'Delete' || e.key === 'Backspace') && S.tool === 'selprop' && S.psel.size) { e.preventDefault(); deleteProps(); }
  else if ((e.key === 'PageUp' || e.key === 'PageDown') && S.tool === 'selprop' && S.psel.size) { e.preventDefault(); liftSel(e.key === 'PageUp' ? 50 : -50, true); }
  else if (e.key === 'Escape' && S.psel.size) { S.psel.clear(); buildToolOpts(); needDraw = true; }
  else if ((e.key === 'q' || e.key === 'e') && S.tool === 'selprop' && S.psel.size && !e.ctrlKey && !e.metaKey) { e.preventDefault(); turnProps(e.key === 'q' ? 1 : -1); }
  else if ((e.key === 'Delete' || e.key === 'Backspace') && S.sel && S.sel.type === 'rect') { e.preventDefault(); deleteArea(); }
  else if ((e.key === 'q' || e.key === 'e') && S.sel && S.sel.type === 'troop') { pushUndo(); const t = S.sel.obj; t.dir = (t.dir + (e.key === 'q' ? 1 : 7)) & 7; buildToolOpts(); needDraw = true; }
});
window.addEventListener('resize', () => { needDraw = true; });

/* ---------- files ---------- */
function toast(msg, ms) { const t = $('toast'); t.textContent = msg; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, ms || 4200); }
async function openFiles(files) {
  $('drop').hidden = true;
  const arr = [...files]; if (!arr.length) return;
  const by = ext => arr.find(f => f.name.toLowerCase().endsWith(ext));
  if (arr.some(f => /^(data2\.dat|k2propdata\.txt)$/i.test(f.name))) { await useGameFiles(arr); if (!arr.some(f => /\.(map|stg|json)$/i.test(f.name))) return; }
  const fm = by('.map'), fs = by('.stg'), fd = by('.dds'), fj = by('.json');
  let stageNote = '';
  try {
    if (fm) {
      const buf = new Uint8Array(await fm.arrayBuffer());
      const m = parseMap(buf);
      S.m = m; S.origTiles = m.tiles.slice(); S.tplBytes = buf; S.tplCrc = crc32(buf); S.tplName = fm.name; S.example = false; S.mini = null; S.undo = []; S.redo = []; S.sel = null; S.treeSel.clear(); S.dirtyForest = false;
      if (!fs) { S.stg = null; S.stgOrig = null; }
      if (!fj) S.pendStage = null;
      const base = fm.name.replace(/\.map$/i, '');
      $('expName').value = BUILTIN_MAPS.some(b => b.toLowerCase() === base.toLowerCase()) ? base + '_Custom' : base; showNameHint();
      $('banner').hidden = true;
      $('subtitle').textContent = 'Editing ' + fm.name;
      if (!mapSizeOk(m.W)) stageNote = `This map is ${m.W} × ${m.H} cells, a size the game cannot play: it crashes when a trigger removes a prop and shows no minimap. Use "Resize to ${goodMapSize(m.W)} × ${goodMapSize(m.W)}" under Map info.`;
    }
    if (fs) {
      if (!S.m) throw new Error('Open the .map file together with the .stg file.');
      const s = parseStg(await fs.arrayBuffer());
      const maxX = Math.max(...s.troops.map(t => t.x), ...s.rects.map(r => Math.max(r.l, r.r)), 0);
      if (maxX > S.m.W * CELL + 1) toast('This stage file was made for a bigger map than the open one: some troops lie outside it.', 7000);
      S.stg = s; S.stgOrig = new Uint8Array(await fs.arrayBuffer()); S.stgCrc = crc32(S.stgOrig); S.stgName = fs.name; S.waveSide = null; S.aiSeen = [];
      if (!fj && S.pendStage) {   /* a project opened earlier is still waiting for this stage file */
        if (S.pendStage.crc === S.stgCrc) { S.stg = parseStg(patchBytes(S.stgOrig, S.pendStage.ops)); S.pendStage = null; stageNote = 'The project\'s troop, area and wave changes are back.'; }
        else stageNote = 'This is not the stage file the project was made from (' + (S.pendStage.file || 'the original .stg') + '), so the project\'s troop, area and wave changes are still missing.';
      }
      if (!$('waves').hidden) buildWaves();
      if (!$('trigs').hidden) buildTriggers();
    }
    if (fd) { try { S.mini = decodeDDS(await fd.arrayBuffer()); } catch (e) { toast('Minimap not used: ' + e.message); } }
    if (S.m) { computeTileColours(); fitView(); redrawAll(); refreshInfo(); buildTroopList(); buildToolOpts(); updUndo(); if (fm) S.v3fitted = false; if (S.v3 && fm) V3.fit(); }
    if (fj) await loadProject(fj);
    if (fj && S.pendStage) stageNote = 'The troops, spawn areas and waves are NOT loaded yet: open the original ' + (S.pendStage.file || '.stg') + ' (from your game\'s Data\\Mission\\Live folder, not the exported one) and they come back. The project file keeps only your changes, so it needs the original.';
    if (!$('waves').hidden) buildWaves();
    const got = [fm && 'map', fs && 'stage', fd && 'minimap', fj && 'project'].filter(Boolean);
    if (stageNote) toast('Opened ' + got.join(', ') + '. ' + stageNote, 14000);
    else if (got.length) toast('Opened ' + got.join(', ') + '.' + (fm && !fs ? ' Add the .stg to edit troops and spawn areas.' : '') + (fm && !fd ? ' Add the .dds for true ground colours.' : ''), 6000);
  } catch (e) { toast(e.message, 8000); }
}
$('bOpen').onclick = () => $('fileIn').click();
$('fileIn').onchange = e => { openFiles(e.target.files); e.target.value = ''; };
const stage = $('stage');
stage.addEventListener('dragover', e => { e.preventDefault(); $('drop').hidden = false; });
stage.addEventListener('dragleave', e => { if (!e.relatedTarget || !stage.contains(e.relatedTarget)) $('drop').hidden = true; });
stage.addEventListener('pointerdown', () => { $('drop').hidden = true; }, true);
stage.addEventListener('drop', e => { e.preventDefault(); $('drop').hidden = true; openFiles(e.dataTransfer.files); });

async function saveFile(name, data) {
  if (!downloadsNS && window.claude && window.claude.use) {   /* inside the artifact viewer: wait for the save capability once */
    try { downloadsNS = await Promise.race([window.claude.use('downloads'), new Promise(r => setTimeout(() => r(null), 3000))]); } catch (_) { downloadsNS = null; }
    if (!downloadsNS) { showNoSave(); return; }
  }
  if (downloadsNS) {
    try { await downloadsNS.save({ filename: name, data: new Blob([data]) }); toast('Saved ' + name + '.'); return; }
    catch (e) { if (e && e.code === 'declined') { toast('Save cancelled.'); return; } if (e && e.code === 'rate_limited') { toast('A save is already waiting for your answer.'); return; } }
  }
  const url = URL.createObjectURL(new Blob([data])), a = document.createElement('a');
  a.href = url; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 4000);
  toast('Saved ' + name + '.');
}
function showNoSave() {
  const b = $('banner');
  b.innerHTML = 'Saving files is not available in this online preview for your account. Use the <b>Bersia Map Forge</b> HTML file instead: download it from the Battle for Bersia MP Discord or GitHub, open it in Chrome, Edge or Firefox, and everything here works, saving included.';
  b.hidden = false;
  toast('Saving is not available here - see the note at the top of the map.', 7000);
}
function minimapRGBA() {
  const m = S.m, N = 512, out = new Uint8ClampedArray(N * N * 4);
  /* the minimap shows the ground colours as the game will, even with the Colours layer hidden here */
  if (!S.layers.tint && m.tint) { S.layers.tint = true; renderBase(); S.layers.tint = false; needBase = true; }
  else if (needBase) { renderBase(); needBase = false; }
  const base = baseCv.getContext('2d').getImageData(0, 0, m.W, m.H).data;
  const treeAt = new Uint8Array(m.W * m.H);
  for (const p of m.props) if (isTreeLike(p.id)) { const c = Math.floor(p.x / CELL), r = Math.floor(m.H - p.y / CELL); if (c >= 0 && r >= 0 && c < m.W && r < m.H) treeAt[r * m.W + c] = 1; }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const c = Math.min(m.W - 1, (x * m.W / N) | 0), r = Math.min(m.H - 1, (y * m.H / N) | 0), i = r * m.W + c, q = (y * N + x) * 4;
    let R = base[i * 4], G = base[i * 4 + 1], B = base[i * 4 + 2];
    const a = m.attr[attrIndex(r, c)];
    if (treeAt[i] || (a & 0x80)) { R = R * 0.55; G = G * 0.68; B = B * 0.55; }
    if (a & 0x40) { R *= 0.6; G *= 0.6; B *= 0.6; }
    out[q] = R; out[q + 1] = G; out[q + 2] = B; out[q + 3] = 255;
  }
  return out;
}
/* the lobby lists a .stg in Data\Mission\Live as "Custom: <name>" when the name is at most 27 characters and is not one of the
   game's own 27 maps (net.c cm_scan; up to 8 custom maps) */
const BUILTIN_MAPS = ['4_Colonock','4_ForestDubine','4_Posterus','4_ToukenCliff','6_AgerSanguini','6_Blackedmark','6_BronzeWood','6_BurialGround','6_CloudBourne','6_DangerZone','6_DesertDowns','6_DryGlade','6_Gremium','6_Greywood','6_Halmoral','6_Mushroom','6_NorthWind','6_Norwart','6_Nymphbarren','6_Osmond','6_PathFinder','6_Posterus','6_TurtleBeach','6_Whitewolf','8_Ruin','9_IceStorm','9_Plains'];
const cleanName = v => v.trim().replace(/\.(map|stg|dds|zip)$/i, '').replace(/[^A-Za-z0-9_\-]/g, '');
function nameProblem(n) {
  if (!n) return 'Type a name for your map.';
  if (BUILTIN_MAPS.some(b => b.toLowerCase() === n.toLowerCase())) return `"${n}" is one of the game's own maps - exporting under that name would replace it, and the lobby would not list it as a custom map. Pick a new name, e.g. ${n}_2.`;
  if (n.length > 27) return 'Use 27 characters or fewer.';
  return '';
}
function showNameHint() {
  const raw = $('expName').value, n = cleanName(raw), pr = nameProblem(n), h = $('nameHint');
  if (pr) { h.textContent = pr; h.className = 'namehint warn'; }
  else { h.textContent = (n !== raw.trim() ? `Spaces and other symbols are left out: the map will be saved as "${n}". ` : '') + `In the lobby: Custom: ${n}`; h.className = 'namehint note'; }
}
$('expName').addEventListener('input', showNameHint);
function exportName() { return cleanName($('expName').value); }
$('bExport').onclick = async () => {
  if (!S.m) return;
  const m = S.m, name = exportName(), pr = nameProblem(name);
  if (pr) { showNameHint(); $('expName').focus(); toast('Not exported: ' + pr, 8000); return; }
  if (S.example) toast('Note: this is the made-up example map. To make a real map, open one from your game folder first (Help explains how).', 8000);
  else if (!S.stg) toast('Exported without a .stg file: the map has no troops and won\'t show in the lobby. Open the map\'s .stg as well and export again.', 9000);
  if (S.dirtyForest) rebuildForestGrids(m);
  { let n = 0; for (let i = 0; i < m.attr.length; i++) if ((m.attr[i] & 0x60) === 0x20) { m.attr[i] = (m.attr[i] & ~0x20) | 0x10; n++; } if (n) needOver = true; }   /* lone 0x20 (older Map Forge prop marks) -> soft obstacle, see markProp */
  const mapBytes = buildMap(m), dds = encodeDDS(minimapRGBA(), 512, 512);
  if (mapBytes.length > 6 * 1048576) toast('This .map is ' + (mapBytes.length / 1048576).toFixed(1) + ' MB: the game only sends custom maps up to 6 MB to players who don\'t have it, so every player needs these files installed by hand.' + (m.tint && m.tint.some(L => tintUsed(L)) ? ' Colours add to the size - removing a layer you hardly use helps.' : ''), 12000);
  const files = [{ name: 'Data/Mission/Live/' + name + '.map', data: mapBytes }, { name: 'Data/Mission/Live/' + name + '.dds', data: dds }];
  if (S.stg) files.push({ name: 'Data/Mission/Live/' + name + '.stg', data: buildStg(S.stg, name + '.map', name + '.bmp') });
  { const why = m.river && riverReady(m.river) ? riverShapeProblem(m.river) || (riverDrawOrder(m.river) ? '' : 'the banks cross') : '';
    if (why) toast(`The water may not show in the game: ${why}. Draw bank A along one side and bank B along the other, each from one map edge to the other, with their first points across the river from each other (and their last points too).`, 12000); }
  if (m.river && !riverReady(m.river)) toast('The water is not finished (each bank needs at least 2 points), so it was left out of the export.', 9000);
  let nav = null; try { nav = buildNav(m); } catch (e) { console.error(e); toast('Could not make the navigation file (.nav), so troops will be able to walk over Block marks on this map. Please report this.', 9000); }
  if (nav) files.push({ name: 'Data/Mission/Live/' + name + '.nav', data: nav });
  if (nav && S.stg) { const cw = m.W * CELL / m.aw, ch = m.H * CELL / m.ah, onB = S.stg.troops.filter(t => { const c = Math.floor(t.x / cw), r = Math.floor(t.y / ch); return c >= 0 && r >= 0 && c < m.aw && r < m.ah && (m.attr[r * m.aw + c] & 0x40); }).length; if (onB) toast(`Note: ${onB} troop${onB > 1 ? 's start' : ' starts'} on Block marks. Move them onto open ground, or they may get stuck.`, 9000); }
  const readme = `${name} - made with Bersia Map Forge\r\n\r\nHow to install: copy the Data folder from this zip into your Kingdom Under Fire: Heroes game folder (the folder with Heroes.exe).\r\nThe files go into Data\\Mission\\Live (the .nav file, if there is one, is what makes Block marks stop troops). In the multiplayer lobby the map is listed as "Custom: ${name}".\r\nOnly the host needs it: players who join without it get it from the host automatically (Battle for Bersia MP 1.5 and later).\r\n` + (S.stg ? '' : '\r\nThis export has no .stg stage file: open one in the editor to include player starts and spawn areas.\r\n');
  files.push({ name: 'README.txt', data: new TextEncoder().encode(readme) });
  await saveFile(name + '.zip', makeZip(files));
};

/* ---------- project files (your changes only, applied to your own copy of the original map) ---------- */
async function gz(u8) { if (typeof CompressionStream === 'undefined') return { z: false, b: u8 }; const s = new Blob([u8]).stream().pipeThrough(new CompressionStream('gzip')); return { z: true, b: new Uint8Array(await new Response(s).arrayBuffer()) }; }
async function ungz(u8, z) { if (!z) return u8; const s = new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip')); return new Uint8Array(await new Response(s).arrayBuffer()); }
const b64 = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
$('bProject').onclick = async () => {
  if (!S.m) return;
  const m = S.m, fromTpl = !!S.tplBytes && !S.example;
  const orig = fromTpl ? parseMap(S.tplBytes) : null;
  const W = m.W, H = m.H, nT = W * H, nH = (W + 1) * (H + 1);
  const blob = new Uint8Array(nT * 2 + nH * 2 + m.attr.length), dv = new DataView(blob.buffer);
  for (let i = 0; i < nT; i++) dv.setUint16(i * 2, (m.tiles[i] ^ (orig ? orig.tiles[i] : 0)) & 0xffff, true);
  for (let i = 0; i < nH; i++) dv.setInt16(nT * 2 + i * 2, m.heights[i] - (orig ? orig.heights[i] : 0), true);
  for (let i = 0; i < m.attr.length; i++) blob[nT * 2 + nH * 2 + i] = m.attr[i] ^ (orig ? orig.attr[i] : 0);
  const z = await gz(blob);
  /* test 46: colour layers, whole (flags + layers in order) */
  let tz = null; if (m.tint && m.tint.some(L => tintUsed(L))) { const fl = m.tint.map(L => tintUsed(L)), n = fl.filter(x => x).length, tb = new Uint8Array(1 + n * nT * 3); tb[0] = fl.reduce((a, x, k) => a | (x ? 1 << k : 0), 0); let o = 1; for (let k = 0; k < 3; k++) if (fl[k]) { tb.set(m.tint[k], o); o += nT * 3; } const g = await gz(tb); tz = { z: g.z, data: b64(g.b) }; }
  const keep = [], added = [];
  for (const p of m.props) { if (orig && p.orig != null) keep.push(p.orig); else added.push(p.lift ? [p.id, p.inst, +p.x.toFixed(2), +p.y.toFixed(2), p.rot >>> 0, Math.round(p.lift)] : [p.id, p.inst, +p.x.toFixed(2), +p.y.toFixed(2), p.rot >>> 0]); }
  const proj = { format: 'bersia-map-forge', version: 1, base: fromTpl ? { file: S.tplName, crc: S.tplCrc, W, H } : { file: null, W, H }, tileset: m.tileset,
    grids: { z: z.z, data: b64(z.b) }, tint: tz || undefined, keepProps: orig ? keep : null, addProps: added,
    stage: S.stg && S.stgOrig ? { file: S.stgName, crc: S.stgCrc, ops: diffBytes(S.stgOrig, buildStg(S.stg)) } : null, name: exportName(),
    water: m.riverEdited ? (m.river ? { water: m.river.water, flood: m.river.flood, A: m.river.A.map(q => [Math.round(q.x), Math.round(q.y)]), B: m.river.B.map(q => [Math.round(q.x), Math.round(q.y)]) } : 'none') : undefined };
  await saveFile(exportName() + '.mapforge.json', JSON.stringify(proj));
};
async function loadProject(file) {
  const p = JSON.parse(await file.text());
  if (p.format !== 'bersia-map-forge') throw new Error('This JSON file is not a Map Forge project.');
  let m;
  if (p.base.file) {
    if (!S.tplBytes || S.tplCrc !== p.base.crc) throw new Error('This project was made from ' + p.base.file + '. Open that original map file from your own game folder together with the project.');
    m = parseMap(S.tplBytes); S.origTiles = m.tiles.slice();
  } else m = newMap(p.base.W, Math.max(0, tilesetIndex(p.tileset)), 0);
  const W = m.W, H = m.H, nT = W * H, nH = (W + 1) * (H + 1);
  const blob = await ungz(unb64(p.grids.data), p.grids.z), dv = new DataView(blob.buffer);
  for (let i = 0; i < nT; i++) m.tiles[i] ^= dv.getUint16(i * 2, true);
  for (let i = 0; i < nH; i++) m.heights[i] += dv.getInt16(nT * 2 + i * 2, true);
  for (let i = 0; i < m.attr.length; i++) m.attr[i] ^= blob[nT * 2 + nH * 2 + i];
  if (p.tileset !== m.tileset) { m.tileset = p.tileset; m.tilesetChanged = true; }
  const props = p.keepProps ? p.keepProps.map(i => m.props[i]) : [];
  let hz = false; for (let i = 0; i < nH; i++) if (dv.getInt16(nT * 2 + i * 2, true)) { hz = true; break; }
  if (hz) for (const q of props) q.h = propHeight(m, q);   /* the editor re-grounds every prop after a height stroke (keeping its lift) */
  for (const a of p.addProps) props.push({ id: a[0], inst: a[1], x: a[2], y: a[3], rot: a[4], h: 0, lift: a[5] || 0 });
  for (const q of props) if (q.h === 0 && q.orig == null) q.h = propHeight(m, q);
  m.props = props;
  if (p.water === 'none') { m.river = null; m.riverEdited = true; }   /* water drawn or removed in the editor (the original's water needs nothing) */
  else if (p.water) { m.river = { flood: p.water.flood, water: p.water.water, cur: 0, curF: 0, i20: 5, i24: 1, A: p.water.A.map(([x, y]) => ({ x, y, h: 0 })), B: p.water.B.map(([x, y]) => ({ x, y, h: 0 })) }; m.riverEdited = true; }
  let fz = false; for (let i = 0; i < m.attr.length; i++) if (blob[nT * 2 + nH * 2 + i] & 0x90) { fz = true; break; }
  m.tint = null;
  if (p.tint) { const tb = await ungz(unb64(p.tint.data), p.tint.z); m.tint = [null, null, null]; let o = 1; for (let k = 0; k < 3; k++) if (tb[0] >> k & 1) { m.tint[k] = tb.slice(o, o + nT * 3); o += nT * 3; } }
  S.m = m; S.dirtyForest = fz || (p.addProps && p.addProps.length > 0);
  S.pendStage = null;
  if (p.stage && p.stage.ops && S.stgOrig && S.stgCrc === p.stage.crc) { S.stg = parseStg(patchBytes(S.stgOrig, p.stage.ops)); }
  else if (p.stage) { S.pendStage = p.stage; S.stg = null; }   /* applied as soon as the original .stg is opened (applyPendStage) */
  if (p.name) { $('expName').value = p.name; showNameHint(); }
  S.undo = []; S.redo = []; updUndo();
  computeTileColours(); fitView(); redrawAll(); refreshInfo(); buildTroopList(); buildToolOpts();
}

/* ---------- new map ---------- */
$('bNew').onclick = () => { $('nBigNote').hidden = +$('nSize').value <= 520; $('dlgNew').showModal(); };
$('nSize').onchange = () => { $('nBigNote').hidden = +$('nSize').value <= 520; };
$('dlgNew').addEventListener('close', () => {
  if ($('dlgNew').returnValue !== 'ok') return;
  const W = +$('nSize').value, ts = +$('nTile').value, h = Math.max(0, Math.min(6375, +$('nHeight').value || 0));
  if (S.m) pushUndo();
  const keepStg = S.stg && Math.max(...S.stg.troops.map(t => t.x), 0) <= W * CELL;
  S.m = newMap(W, ts, h); S.origTiles = null; S.tplBytes = null; S.tplName = ''; S.example = false; S.mini = null; S.treeSel.clear(); S.dirtyForest = false;
  if (S.stg && !keepStg) { S.stg = null; toast('The open stage file belongs to a bigger map, so it was closed.'); }
  S.undo = []; S.redo = []; updUndo();
  $('banner').hidden = true; $('subtitle').textContent = 'New ' + TILESET_NAMES[ts].toLowerCase() + ' map';
  if (W > BIG_MAP) toast(`A ${W} × ${W} map needs Battle for Bersia MP v1.6 or later on every player's PC.`, 7000);
  computeTileColours(); fitView(); redrawAll(); refreshInfo(); buildTroopList(); buildToolOpts();
});
$('tileset').onchange = () => {
  if (!S.m) return; pushUndo();
  const i = +$('tileset').value; S.m.tileset = TILESETS[i]; S.m.tilesetChanged = true; S.mini = null;
  computeTileColours(); redrawAll(); buildToolOpts();
  toast('Ground type set to ' + TILESET_NAMES[i] + '. Tiles keep their numbers, so check paths and edges in the game.');
};
/* sky and lighting pairs used by the game's own stages (Data\Mission, Live, Custom): [group, label, light set, sky model] */
const SKIES = [["Sunny", "Sunny 1 - Forest Dubine, Blackedmark, Burial Ground; mission 0070, 1050, 3060", "(01)000152.set", "sun01.smf"], ["Sunny", "Sunny 2 - mission 0090, 2020", "(02)000223.set", "sun02.smf"], ["Sunny", "Sunny 3 - custom 7005", "(03)000116.set", "sun03.smf"], ["Sunny", "Sunny 4 - custom 7015", "(04)000169.set", "sun04.smf"], ["Sunny", "Sunny 5 - Posterus; mission 1070, 6060", "(05)000273.set", "sun05.smf"], ["Sunny", "Sunny 7 - mission 0000, 0080", "(07)000291.set", "sun07.smf"], ["Sunny", "Sunny 8 - custom 7009", "(08)000292.set", "sun08.smf"], ["Sunny", "Sunny 9 - custom 7004", "(09)000277.set", "sun09.smf"], ["Sunny", "Sunny 10 - custom 7023", "(10)000299.set", "sun10.smf"], ["Cloudy", "Cloudy 1 - custom 7018", "(01)000137.set", "cloud01.smf"], ["Cloudy", "Cloudy 2 - mission 1000, 1010, 4050", "(02)000138.set", "cloud02.smfx"], ["Cloudy", "Cloudy 3 - Norwart; mission 5060", "(03)000171.set", "cloud03.smf"], ["Cloudy", "Cloudy 5 - custom 7010", "(05)000256.set", "cloud05.smf"], ["Cloudy", "Cloudy 6 - Colonock; mission 0050, 0060, 2050", "(06)000167.set", "cloud06.smf"], ["Cloudy", "Cloudy 7 - custom 7016", "(07)000239.set", "cloud07.smf"], ["Cloudy", "Cloudy 8 - mission 1060, 3020", "(08)000114.set", "cloud08.smf"], ["Cloudy", "Cloudy 10 - mission 1030", "(10)000227.set", "cloud10.smf"], ["Cloudy", "Cloudy 12 - mission 3030", "(12)000232.set", "cloud12.smfx"], ["Cloudy", "Cloudy 13 - mission 3000", "(13)000225.set", "cloud13.smfx"], ["Cloudy", "Cloudy 15 - mission 5000, 5020", "(15)000145.set", "cloud15.smf"], ["Cloudy", "Cloudy 16 - Touken Cliff; mission 1020, 4000", "(16)000144.set", "cloud16.smf"], ["Cloudy", "Cloudy 17 - Dry Glade; mission 2010", "(17)000231.set", "cloud17.smf"], ["Cloudy", "Cloudy 19 - Ager Sanguini; mission 0020, 4020, 5080", "(19)000012.set", "cloud19.smf"], ["Cloudy", "Cloudy 21 - custom 7003", "(21)000274.set", "cloud21.smf"], ["Cloudy", "Cloudy 22 - Whitewolf", "(22)000275.set", "cloud22.smf"], ["Cloudy", "Cloudy 23 - mission 4070", "(23)000309.set", "cloud23.smf"], ["Sunset", "Sunset 1 - mission 4060", "(01)000131.set", "sunset01.smf"], ["Sunset", "Sunset 3 - mission 3080, 5090", "(03)000161.set", "sunset03.smf"], ["Sunset", "Sunset 5 - Nymphbarren; mission 3050", "(05)000118.set", "sunset05.smf"], ["Sunset", "Sunset 7 - custom 7013", "(07)000288.set", "sunset07.smf"], ["Sunset", "Sunset 9 - mission 0010", "(09)000205.set", "sunset09.smf"], ["Sunset", "Sunset 10 - custom 7014", "(10)000204.set", "sunset10.smf"], ["Sunset", "Sunset 15 - Greywood; mission 2040", "(15)000293.set", "sunset15.smf"], ["Sunset", "Sunset 17 - Bronze Wood", "(17)000297.set", "sunset17.smf"], ["Night", "Night 1 - custom 7021", "(01)000180.set", "night01.smf"], ["Night", "Night 2 - custom 7012", "(02)000179.set", "night02.smf"], ["Night", "Night 3 - mission 2000, 3010, 6000", "(03)000306.set", "night03.smfx"], ["Other", "Snow - mission 0030", "(30)000000.set", "snow30.smf"], ["Other", "Dark, no sky (cave) - the cave missions 0040 and 3040", "(29)000000.set", "black29.smf"], ["Other", "Yellow haze - mission 2030", "(27)000000.set", "yellow27.smfx"], ["Other", "Encablossa sky - mission 4080", "(enka02)000313.set", "skyenka01.smf"]];
function syncSky() {
  const sel = $('sky'), st = S.stg;
  sel.disabled = !st;
  if (!sel.options.length || sel.dataset.custom) {
    sel.innerHTML = ''; delete sel.dataset.custom;
    const og = {};
    SKIES.forEach((k, i) => { if (!og[k[0]]) { og[k[0]] = document.createElement('optgroup'); og[k[0]].label = k[0]; sel.appendChild(og[k[0]]); } const o = document.createElement('option'); o.value = i; o.textContent = k[1]; og[k[0]].appendChild(o); });
  }
  if (!st) { sel.value = ''; $('skyHint').textContent = 'Open the map\'s .stg to choose the sky. It also sets the light and fog. For a cave, pick "Dark, no sky (cave)".'; return; }
  const i = SKIES.findIndex(k => k[3].toLowerCase() === (st.sky || '').toLowerCase() && k[2].toLowerCase() === (st.light || '').toLowerCase());
  if (i < 0) {
    const o = document.createElement('option'); o.value = 'own'; o.textContent = 'This map\'s own: ' + (st.sky || '?') + ' with ' + (st.light || '?');
    sel.insertBefore(o, sel.firstChild); sel.dataset.custom = '1'; sel.value = 'own';
  } else sel.value = i;
  $('skyHint').textContent = 'Sets the sky round the battlefield and the light and fog with it. For a cave, pick "Dark, no sky (cave)" and build the walls with cliffs and rock props.';
}
$('sky').onchange = () => {
  if (!S.stg || $('sky').value === 'own') return;
  const k = SKIES[+$('sky').value]; pushUndo();
  S.stg.light = k[2]; S.stg.sky = k[3]; refreshInfoSoon();
  toast('Sky set to ' + k[1].split(' - ')[0] + '. You see it in the game; the editor does not draw the sky.');
};
function fillSelects() {
  for (const id of ['tileset', 'nTile']) {
    const s = $(id); s.innerHTML = '';
    TILESET_NAMES.forEach((n, i) => { if (i === 5 || i === 6) return; const o = document.createElement('option'); o.value = i; o.textContent = n; s.append(o); });
  }
  $('nTile').value = '1';
}

/* ---------- example map (made up here, no game data) ---------- */
function exampleMap() {
  const m = newMap(200, 1, 0, 0x51ED), W = 200, rnd = rng(77);
  const s = W + 1;
  const bumps = []; for (let i = 0; i < 14; i++) bumps.push([rnd() % 200, rnd() % 200, 12 + rnd() % 26, 120 + rnd() % 380]);
  for (let r = 0; r <= W; r++) for (let c = 0; c <= W; c++) {
    let h = 160;
    for (const [bx, by, rad, amp] of bumps) { const d = Math.hypot(c - bx, r - by) / rad; if (d < 1) h += amp * (1 - d * d) ** 2; }
    const ridge = Math.abs(c - (70 + Math.sin(r / 23) * 18)); if (ridge < 4 && r > 40 && r < 150) h += (4 - ridge) * 140;
    m.heights[r * s + c] = Math.round(h);
  }
  for (let i = 0; i < W * W; i++) { const r = (i / W) | 0, c = i % W; if (Math.abs(c - 120 - Math.sin(r / 15) * 10) < 2.2) m.tiles[i] = (40 + (rnd() & 3)) | ((rnd() & 3) << 14); }
  const trees = [57, 58, 59];
  const blobs = [[150, 60, 18], [40, 150, 22], [165, 160, 14]];
  let inst = 1;
  for (let r = 0; r < W; r++) for (let c = 0; c < W; c++) {
    let inF = false; for (const [bx, by, rad] of blobs) if (Math.hypot(c - bx, r - by) < rad * (0.8 + 0.3 * Math.sin(c * 0.7 + r))) inF = true;
    const k = (W - 1 - r) * W + c;
    if (inF) { m.attr[k] |= 0x80; if (rnd() % 100 < 38) { const x = (c + 0.5) * CELL, y = (W - r - 0.5) * CELL; m.props.push({ id: trees[rnd() % 3], inst: inst++, x, y, h: 0, rot: ((rnd() & 15) << 20 | (rnd() & 15) << 16) >>> 0 }); m.attr[k] |= 0x10; } }
    const ridge = Math.abs(c - (70 + Math.sin(r / 23) * 18)); if (ridge < 1.5 && r > 40 && r < 150) m.attr[k] |= 0x40;
  }
  for (const p of m.props) p.h = groundHeight(m, p.x, p.y);
  rebuildForestGrids(m);
  return m;
}

/* ---------- change-only byte diff (projects never carry the original stage file) ---------- */
function diffBytes(a, b) {
  const K = 16, idx = new Map(), ops = [];
  const key = (u, i) => { let h = 2166136261; for (let k = 0; k < K; k++) h = Math.imul(h ^ u[i + k], 16777619); return h >>> 0; };
  for (let i = 0; i + K <= a.length; i++) { const h = key(a, i); const l = idx.get(h); if (!l) idx.set(h, [i]); else if (l.length < 8) l.push(i); }
  let i = 0, lit = [], lastEnd = 0;
  const flush = () => { if (lit.length) { ops.push([1, b64(Uint8Array.from(lit))]); lit = []; } };
  while (i < b.length) {
    let best = -1, bl = 0;
    if (i + K <= b.length) {
      const cands = (idx.get(key(b, i)) || []).slice();
      if (lastEnd + K <= a.length) cands.unshift(lastEnd);
      for (const c of cands) { let n = 0; while (c + n < a.length && i + n < b.length && a[c + n] === b[i + n]) n++; if (n > bl) { bl = n; best = c; } }
    }
    if (bl >= K) { flush(); ops.push([0, best, bl]); i += bl; lastEnd = best + bl; } else { lit.push(b[i]); i++; }
  }
  flush();
  return ops;
}
function patchBytes(a, ops) {
  const parts = ops.map(o => o[0] === 0 ? a.subarray(o[1], o[1] + o[2]) : unb64(o[1]));
  const out = new Uint8Array(parts.reduce((n, x) => n + x.length, 0)); let p = 0;
  for (const x of parts) { out.set(x, p); p += x.length; }
  return out;
}

/* ---------- Invasion waves ---------- */
const JOBNAME = ['Archer','Longbow','Infantry','Spearmen','Heavy Infantry','Knight','Paladin','Cavalry','Heavy Cavalry','Storm Rider','Sapper','Pyrotechnician','Bomber Wing','Mortar','Ballista','Ballista (2)','Catapult','Battaloon',
  'Dark Elf Archer','Cavalry Archer','Dark Elf Fighter','Dark Knight','Dark Cavalry','Orc Infantry','Orc Rider','Orc Heavy Rider','Orc Axemen','Orc Heavy','Orc Sapper','Scorpion','Swamp Mammoth','Dirigible','Black Wyvern','Ghoul','Bone Dragon',
  'Wall Guards','Scout','Exploding Ghoul','Encablossa','Encablossa Flyer','Encablossa Spitter','Dark Wall Guards','Encablossa (2)',
  'Earth Golem','Ice Maiden','Thunder Rhino','Flame Wraith','Earth Golem (dark 1)','Ice Maiden (dark 1)','Thunder Rhino (dark 1)','Flame Wraith (dark 1)','Earth Golem (dark 2)','Ice Maiden (dark 2)','Thunder Rhino (dark 2)','Flame Wraith (dark 2)',
  'Encablossa Infested','Dwarf','Elf Warrior','Dark Elf Guard','Lich','Ogre','Encablossa (E build)','Encablossa Spitter (E build)','Encablossa Infested (E build)','Encablossa Flyer (E build)','Elf Ranger','Sand-Stalkers','Heavy Maulers','Javelineers','Spellswords','Sergeant Spearmen','Arein High Knights','Dwarf Battle Tank','Dwarven Cannoneers','Scorpion Catapult'];
/* colour per kind of troop, so a wave can be read at a glance */
const JOBCAT = [['Bows', '#7bd389', [0, 1, 18, 19, 65, 66, 68]], ['Foot', '#d7a35e', [2, 3, 4, 20, 23, 26, 27, 35, 41, 56, 57, 58, 67, 69, 70, 71]], ['Horse', '#5aa9e8', [5, 6, 7, 8, 21, 22, 24, 25]],
  ['Air', '#9ad0d0', [9, 12, 31, 32, 34, 39, 64]], ['Siege & support', '#e8735a', [10, 11, 13, 14, 15, 16, 17, 28, 29, 30, 72, 73, 74]], ['Monsters & elementals', '#d98ae0', []]];
const jobCat = j => JOBCAT.find(c => c[2].includes(j)) || JOBCAT[5];
const jobName = j => JOBNAME[j] || ('Job ' + j);
/* heroes a computer troop can be led by (v1.5.1 test 15 keeps them in Invasion; the game builds the computer version of the
   hero, as in the campaign). Character ids as in the game (net.c ach_hero_ch); foot troops only, like the Randomiser. */
const HEROES = [[33, 'Ellen'], [36, 'Rupert'], [44, 'Leinhart'], [35, 'Morene'], [26, 'Urukubarr'], [38, 'Cirith'], [68, 'Walter'], [32, 'Gerald'], [34, 'Regnier'], [37, 'Kendal'], [43, 'Lucretia']];
const heroOf = t => { const h = HEROES.find(h => h[0] === t.raw[0x58]); return h ? h[1] : ''; };
const heroFoot = j => (j >= 2 && j <= 6) || j === 20 || j === 21 || j === 23 || j === 26 || j === 27;
const tLabel = t => jobName(t.job) + (heroOf(t) ? ' led by ' + heroOf(t) : '') + ' #' + t.id;
S.ai = {}; S.waveFilter = 0; S.importPool = []; S.importName = '';
/* built-in troop kinds (troopkinds.js, made from the game's own missions by make_troopkinds.py): any kind can be added to a wave
   or a troop turned into it without borrowing from another map. Walls, the scout, the Encablossa column and the player-side
   Encablossa jobs (61-64) are left out - not troops that attack in waves. */
const WORKJOB = new Set([10, 11, 28]);
const KINDS = (() => { const m = new Map(); try { for (const [j, b] of Object.entries(typeof TROOPKINDS === 'object' ? TROOPKINDS : {})) { const raw = Uint8Array.from(atob(b), c => c.charCodeAt(0)); if (raw.length === TROOP_SZ) m.set(+j, troopFromRaw(raw, -1)); } } catch (_) {} return m; })();
const kindText = t => jobName(t.job) + ' · ' + t.w * t.d + ' soldiers' + (WORKJOB.has(t.job) ? ' (work troop - does not attack)' : '');
function kindGroups() {   /* one option group per colour of the key: "New troop: Bows", ... values k:<job> */
  return JOBCAT.map(([cat]) => {
    const g = el('optgroup', { label: 'New troop: ' + cat });
    /* Orc Sapper (28) left out: one crashed both PCs in an Invasion map that never had them (2026-12-04 dump, Randomiser) */
    for (const [j, t] of [...KINDS].filter(([j]) => j !== 28 && jobCat(j)[0] === cat).sort((a, b) => jobName(a[0]).localeCompare(jobName(b[0])))) g.append(el('option', { value: 'k:' + j, text: kindText(t) }));
    return g;
  }).filter(g => g.children.length);
}
/* 2026-12-07 (Nokinsu: "the troop list is one big dropdown"): a searchable picker built from a <select>'s groups and options.
   The <select> stays the model: picking sets its value and runs its onchange, so the code behind it is unchanged. */
function pickerFor(sel, label, aria) {
  const btn = el('button', { type: 'button', class: 'btn wv-addbtn', text: label, 'aria-label': aria, 'aria-haspopup': 'dialog' });
  btn.onclick = () => openPicker(sel, btn);
  return btn;
}
function openPicker(sel, btn) {
  const groups = [...sel.querySelectorAll('optgroup')].map(g => {
    const cat = JOBCAT.find(c => g.label === 'New troop: ' + c[0]);
    return { label: g.label, short: cat ? cat[0] : g.label.replace(/^New troop copied from one in this map.*/, 'Copy of a troop here').replace(/^Enemy troops not in any group yet$/, 'Unused enemy troops').replace(/^Enemy troops already in another group$/, 'In another group'), colour: cat ? cat[1] : 'var(--dim)', opts: [...g.children].map(o => ({ value: o.value, text: o.textContent })) };
  }).filter(g => g.opts.length);
  openPickerGroups(groups, btn, v => { sel.value = v; sel.onchange && sel.onchange(); });
}
/* groups: [{ short, colour, opts: [{ value, text ("name · detail"), title? }] }] */
function openPickerGroups(groups, btn, onPick, placeholder, start) {
  document.querySelectorAll('.tp-pop').forEach(p => p.remove());
  if (!groups.length) return;
  let cur = Math.max(0, start || 0), q = '';
  const pop = el('div', { class: 'tp-pop', role: 'dialog', 'aria-label': btn.getAttribute('aria-label') || 'Pick a troop' });
  const find = el('input', { type: 'search', class: 'tp-find', placeholder: placeholder || 'Search troop kinds, e.g. archer, golem, 64', 'aria-label': 'Search' });
  const cats = el('div', { class: 'tp-cats', role: 'tablist' }), list = el('div', { class: 'tp-list' });
  const close = () => { pop.remove(); document.removeEventListener('pointerdown', outside, true); btn.focus(); };
  const outside = e => { if (!pop.contains(e.target) && e.target !== btn) { pop.remove(); document.removeEventListener('pointerdown', outside, true); } };
  const pick = v => { close(); onPick(v); };
  const render = () => {
    cats.innerHTML = ''; list.innerHTML = '';
    groups.forEach((g, i) => {
      const b = el('button', { type: 'button', class: 'tp-cat', role: 'tab', 'aria-selected': !q && i === cur ? 'true' : 'false' }, el('span', { class: 'tp-dot', style: 'background:' + g.colour }), el('span', { text: g.short }), el('span', { class: 'tp-n', text: String(g.opts.length) }));
      b.onclick = () => { cur = i; q = ''; find.value = ''; render(); };
      cats.append(b);
    });
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    const show = q ? groups.map(g => ({ ...g, opts: g.opts.filter(o => words.every(w => (o.text + ' ' + g.short).toLowerCase().includes(w))) })).filter(g => g.opts.length) : [groups[cur]];
    if (!show.length) list.append(el('p', { class: 'note', text: 'No troop kind matches "' + q + '".' }));
    for (const g of show) {
      if (q) list.append(el('div', { class: 'tp-h', text: g.short }));
      const grid = el('div', { class: 'tp-grid' });
      for (const o of g.opts) {
        const [name, ...rest] = o.text.split(' · ');
        grid.append(el('button', { type: 'button', class: 'tp-item', style: '--c:' + g.colour, title: o.title || '', onclick: () => pick(o.value) }, el('span', { class: 'tp-name', text: name }), el('span', { class: 'tp-sub', text: rest.join(' · ').replace(/^1 soldiers/, '1 soldier') })));
      }
      list.append(grid);
    }
  };
  find.oninput = () => { q = find.value.trim(); render(); };
  pop.onkeydown = e => {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); }
    else if (e.key === 'Enter' && e.target === find) { const f = list.querySelector('.tp-item'); if (f) { e.preventDefault(); f.click(); } }
    else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      const items = [...list.querySelectorAll('.tp-item')], i = items.indexOf(document.activeElement);
      if (!items.length) return; e.preventDefault();
      const cols = Math.max(1, Math.round(list.querySelector('.tp-grid').clientWidth / (items[0].offsetWidth || 1)));
      const n = e.key === 'ArrowDown' ? (i < 0 ? 0 : Math.min(items.length - 1, i + cols)) : i - cols;
      if (n < 0) find.focus(); else items[n].focus();
    }
  };
  pop.append(find, el('div', { class: 'tp-body' }, cats, list));
  (btn.closest('dialog') || document.body).append(pop);
  render();
  const r = btn.getBoundingClientRect(), w = Math.min(620, innerWidth - 24), h = Math.min(460, innerHeight - 24);
  pop.style.width = w + 'px'; pop.style.maxHeight = h + 'px';
  pop.style.left = Math.max(12, Math.min(r.left, innerWidth - w - 12)) + 'px';
  const ph = pop.offsetHeight || h;
  pop.style.top = (r.bottom + 6 + ph < innerHeight ? r.bottom + 6 : Math.max(12, r.top - 6 - ph)) + 'px';
  setTimeout(() => document.addEventListener('pointerdown', outside, true), 0);
  find.focus();
}
function parseAI(text) {
  const out = {}, re = /TROOP_AI_DEF([\s\S]*?)(?=TROOP_AI_DEF|$)/g; let m;
  const human = tok => tok.replace(/^AI_MODE_/, '').replace(/^ABILITY_/, '').toLowerCase().replace(/_/g, ' ');
  while ((m = re.exec(text))) {
    const body = m[1].replace(/\/\/[^\n]*/g, ''), id = /\bID\s+0*(\d+)/.exec(body); if (!id) continue;
    const name = /\bNAME\s+"([^"]*)"/.exec(body);
    const modes = [...new Set((body.match(/\bAI_MODE_[A-Z0-9_]+/g) || []).map(human))].slice(0, 3);
    const abil = [...new Set((body.match(/\bABILITY_[A-Z0-9_]+/g) || []).filter(x => !/DELAY/.test(x)).map(human))].slice(0, 2);
    const sum = [modes.join(', '), abil.length ? 'uses ' + abil.join(', ') : ''].filter(Boolean).join('; ');
    out[+id[1]] = { name: name ? name[1] : '', sum: sum || 'no orders' };
  }
  return out;
}
function wavePlayer(w) {
  const c = new Map();
  for (const l of w.lines) for (const id of lineGet(l).troops) { const t = S.stg.troops.find(x => x.id === id); if (t) c.set(t.player, (c.get(t.player) || 0) + 1); }
  if (c.size) return [...c.entries()].sort((a, b) => b[1] - a[1])[0][0];
  if (S.waveSide != null) return S.waveSide;                          /* the side the groups had before "from scratch" */
  /* no troops in any group: the computer player NOT on player 1's team (an allied computer player, like IceStorm's player 4,
     would make the waves friendly - Maskullking 2026-12-06), the one with most troops if there are several */
  const H = S.stg.head, team = o => H[16 + o], comp = o => H[8 + o] >= 3 && H[8 + o] <= 5;
  const n = o => S.stg.troops.filter(t => t.player === o).length;
  const foes = [0, 1, 2, 3, 4, 5, 6, 7].filter(o => comp(o) && team(o) !== team(0)).sort((a, b) => n(b) - n(a));
  if (foes.length) return foes[0];
  const p = S.stg.playerType.findIndex(x => x === 3); return p < 0 ? 1 : p;
}
function newWaveTroop(src, w) {
  const wp = wavePlayer(w), ref = S.stg.troops.find(t => t.player === wp) || S.stg.troops[0];
  const t = addTroop(S.stg, src, null);
  t.raw[0x24] = wp; t.raw[0x25] = 0; t.raw[0x26] = 0; t.raw[0x27] = 0; t.raw[0x5a] = 0xff;
  refreshTroop(t); t.x = ref.x; t.y = ref.y; t.dir = ref.dir;
  return t;
}
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === 'class') e.className = v; else if (k.startsWith('on')) e[k] = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v); }
  for (const k of kids) if (k != null) e.append(k);
  return e;
}
function numIn(id, val, min, max, onchange) {
  const i = el('input', { type: 'number', id, min, max, step: 1, class: 'wv-num' }); i.value = val;
  i.onchange = () => { let v = Math.round(+i.value); if (!isFinite(v)) v = min; v = Math.max(min, Math.min(max, v)); pushUndo(); onchange(v); buildWaves(); };
  return i;
}
function chipFor(t, id) {
  const c = el('span', { class: 'wv-chip', role: 'button', tabindex: '0', title: t ? `${jobName(t.job)} · ${t.w * t.d} soldiers · leader level ${t.level || '?'} · troop #${t.id}${t.name ? ' "' + t.name + '"' : ''}. Click to find it in Wave troops.` : 'This troop is missing from the stage file' });
  if (t) { c.append(el('span', { class: 'cd', style: 'background:' + jobCat(t.job)[1] }), el('span', { text: jobName(t.job) }), el('span', { class: 'sm', text: '#' + t.id + ' · ' + t.w * t.d })); }
  else c.append(el('span', { text: 'missing #' + id }));
  const go = () => { const r = document.getElementById('wk' + (t ? t.idx : -1)); if (!r) return; const row = r.closest('.wv-row'); row.scrollIntoView({ block: 'center', behavior: 'smooth' }); row.classList.add('flash'); setTimeout(() => row.classList.remove('flash'), 1600); r.focus({ preventScroll: true }); };
  c.onclick = e => { if (e.target.tagName !== 'BUTTON') go(); };
  c.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
  return c;
}
function legend() {
  const l = el('div', { class: 'wv-legend', 'aria-label': 'Troop colours' });
  for (const [n, col] of JOBCAT) l.append(el('span', {}, el('span', { class: 'cd', style: `width:8px;height:8px;border-radius:50%;background:${col}` }), n));
  l.append(el('span', { text: '· the number after # is the troop\'s id, then its soldiers' }));
  return l;
}
function buildWaves() {
  const box = $('wavesBody'); box.innerHTML = '';
  if (!S.stg) { box.append(el('p', { class: 'note', text: 'Open an Invasion map first: press Open map files… and pick 8_Ruin or 9_IceStorm (.map, .stg and .dds) from Data\\Mission\\Live in your game folder.' })); return; }
  const w = waveModel(S.stg);
  if (!w.lines.length && !w.begin) { box.append(el('p', { class: 'note', text: 'This map has no Invasion waves - it is a Versus map. Only Invasion maps (8_Ruin, 9_IceStorm and maps made from them) have waves. To make an Invasion map, start from one of those two.' })); return; }
  const lines = w.lines.map(l => ({ l, ...lineGet(l) }));
  const byId = new Map(S.stg.troops.map(t => [t.id, t]));
  const maxN = w.param ? pInt(w.param.params[6]) : 0, begin = w.begin ? pInt(w.begin.params[0]) : 0;
  const lastWave = Math.max(1, ...lines.map(x => x.to));
  /* 2026-12-07 (Nokinsu: "I only made 20 waves and it carried on"): the number of waves is in the script (WaveNum checks, core.js
     waveEnd), not in the Begin action - 8_Ruin / 9_IceStorm say 50 there and run 29 waves. Shown and set through the script. */
  const wEnd = waveEnd(S.stg), nWaves = wEnd ? wEnd.end - 1 : begin;

  /* guide */
  const guide = el('details', { class: 'wv-card wv-guide' });
  try { if (localStorage.getItem('bmf.wvGuide') !== 'closed') guide.open = true; } catch (_) { guide.open = true; }
  guide.ontoggle = () => { try { localStorage.setItem('bmf.wvGuide', guide.open ? 'open' : 'closed'); } catch (_) {} };
  const ol = el('ol');
  [['Groups. ', 'Each row under Wave groups is one group of enemy troops. A group attacks in every wave from its first wave to its last (1 – 1 means wave 1 only; 3 – 10 means waves 3 to 10), at the level you give it, with the AI orders you pick.'],
   ['Number of waves. ', 'Under Settings: how many waves bring troops. The battle is won once the last of them is beaten, so make it the last wave your groups reach (the orange box offers to fix it when they differ).'],
   ['Adding troops. ', 'Use + troop at the end of a row and pick any kind under "New troop": every troop kind of the game is there (Bows, Foot, Horse, Air, Siege & support, Monsters & elementals), nothing to borrow. You can also copy a troop of this map or reuse an enemy troop that is not used yet. × removes a troop from that group (the troop stays in the map).'],
   ['Starting fresh. ', '"Start the waves from scratch" (under the groups) removes every group and the troops in them, and leaves one empty group for wave 1 to fill. Enemy troops that are in no group are left as they are: ones marked "At start: yes" (click a troop on the map) are on the field from the beginning, the others never come.'],
   ['Finding a troop. ', 'Every troop has a colour for its kind (see the key), its id after # and its number of soldiers. Click it to jump to it in Wave troops, where you can turn it into another kind of troop.'],
   ['Where they arrive. ', 'Normally each troop comes out of one of the six spawn areas in Settings, picked at random. To make a group always arrive in the same place (archers on a cliff top, cavalry on a flank), pick an area under its AI orders: "Arrives: Area 3". Any area works, also ones not in the six. Drag the blue boxes on the map (Back to the map) to move them. Fixed areas need Battle for Bersia MP v1.6 or later; older versions pick at random.'],
   ['Before you export, ', 'fix anything listed in the orange Check these box. The bar chart shows how many troops each wave has - red bars have more than can be out at once.']]
    .forEach(([b, t]) => ol.append(el('li', {}, el('b', { text: b }), t)));
  guide.append(el('summary', { text: 'How waves work (click to show or hide)' }), ol);
  box.append(guide);

  /* settings */
  const set = el('div', { class: 'wv-card' }, el('h3', { text: 'Settings' }));
  const r1 = el('div', { class: 'row' });
  if (wEnd) r1.append(el('label', { for: 'wvBegin', text: 'Number of waves', title: 'How many waves bring enemy troops. The battle is won when the last one is beaten.' }), numIn('wvBegin', nWaves, 2, 200, v => setWaveCount(S.stg, v)));
  else if (w.begin) r1.append(el('label', { for: 'wvBegin', text: 'Number of waves', title: 'How many waves the battle has' }), numIn('wvBegin', begin, 1, 999, v => setPInt(w.begin.params[0], v)));
  if (w.param) r1.append(el('label', { for: 'wvMax', text: 'Most enemy troops out at once', title: 'When a wave starts, at most this many of its troops come; the rest of that wave never arrive' }), numIn('wvMax', maxN, 1, 230, v => setPInt(w.param.params[6], v)));
  set.append(r1);
  if (w.param) {
    const r2 = el('div', { class: 'row' }, el('span', { class: 'note', text: 'Spawn areas (each troop picks one of these at random, unless its group has a fixed area; "none" = slot not used):' }));
    for (let k = 0; k < 6; k++) {
      const sel = el('select', { id: 'wvArea' + k, 'aria-label': 'Spawn area ' + (k + 1) });
      sel.append(el('option', { value: '-1', text: 'none' }));
      for (const a of S.stg.rects) sel.append(el('option', { value: String(a.id), text: 'Area ' + a.id }));
      sel.value = String(pInt(w.param.params[k]));
      sel.onchange = () => { pushUndo(); setPInt(w.param.params[k], +sel.value); buildWaves(); needDraw = true; };
      r2.append(sel);
    }
    set.append(r2, el('p', { class: 'note', text: 'The areas are the blue boxes on the map, labelled A0, A1… Press Back to the map to drag or resize them, or to add a new one (Select tool → Add an area).' }));
  }
  box.append(set);

  /* chart: troops per wave */
  const counts = [], lv = [];
  for (let n = 1; n <= lastWave; n++) { const ls = lines.filter(x => x.from <= n && n <= x.to); counts.push(ls.reduce((s, x) => s + x.troops.length, 0)); lv.push(ls.length ? Math.round(ls.reduce((s, x) => s + x.level, 0) / ls.length) : 0); }
  const top = Math.max(1, ...counts, maxN && maxN < 60 ? maxN : 0);
  const chart = el('div', { class: 'wv-card' }, el('h3', { text: 'Troops per wave' }), el('p', { class: 'note', text: 'Bar height = number of troops in the wave; the small number above = their average level; the number below = the wave. Click a wave to show only its groups; click it again to show all.' }));
  const bars = el('div', { class: 'wv-bars', role: 'list' });
  counts.forEach((c, i) => {
    const n = i + 1, over = maxN && c > maxN;
    const b = el('button', { type: 'button', class: 'wv-bar' + (S.waveFilter === n ? ' on' : '') + (over ? ' over' : ''), title: `Wave ${n}: ${c} troops, average level ${lv[i]}` + (over ? ` (only ${maxN} come, the rest never arrive)` : ''), 'aria-label': `Wave ${n}, ${c} troops` });
    b.append(el('span', { class: 'wv-lv', text: lv[i] ? String(lv[i]) : '' }), el('span', { class: 'wv-fill', style: `height:${Math.round(100 * c / top)}%` }), el('span', { class: 'wv-n', text: String(n) }));
    b.onclick = () => { S.waveFilter = S.waveFilter === n ? 0 : n; buildWaves(); };
    bars.append(b);
  });
  chart.append(bars);
  box.append(chart);

  /* warnings */
  const warn = [];
  const seen = new Map();
  lines.forEach((x, li) => {
    if (!x.troops.length) warn.push(`Group ${li + 1} has no troops: add some with + troop, or delete the group.`);
    if (x.from > x.to) warn.push(`Group ${li + 1} runs from wave ${x.from} to ${x.to}, so it never comes. Make the first wave the smaller number.`);
    if (nWaves && x.from > nWaves) warn.push(`Group ${li + 1} starts at wave ${x.from}, after the last wave (${nWaves}). Raise Number of waves or lower its first wave.`);
    for (const id of x.troops) {
      if (!byId.has(id)) warn.push(`Group ${li + 1} lists troop #${id}, which is not in this map. Remove it with ×.`);
      for (const [lj, y] of seen.get(id) || []) if (Math.max(x.from, y.from) <= Math.min(x.to, y.to)) warn.push(`${byId.has(id) ? tLabel(byId.get(id)) : '#' + id} is in groups ${lj + 1} and ${li + 1} for the same waves: only group ${lj + 1} counts. Use a new troop (+ troop → Make a new troop like…) instead.`);
      if (!seen.has(id)) seen.set(id, []); seen.get(id).push([li, x]);
    }
  });
  counts.forEach((c, i) => { if (maxN && c > maxN) warn.push(`Wave ${i + 1} has ${c} troops but only ${maxN} come when a wave starts - the other ${c - maxN} never arrive. Raise Most enemy troops out at once or move troops to another wave.`); });
  /* 2026-12-07 (Nokinsu's Camp Ambush, the next wave started early; ids up to ~380): limits of the game's Invasion code */
  const fixes = [], wtop = [];
  if (wEnd && lastWave < nWaves) { wtop.push(`The battle has ${nWaves} waves but your groups stop at wave ${lastWave}: waves ${lastWave + 1}-${nWaves} bring nobody, they just count down and pass.`); fixes.push([`Make it ${lastWave} waves`, () => setWaveCount(S.stg, lastWave)]); }
  const hiW = [], midW = []; for (const id of new Set(lines.flatMap(x => x.troops))) { if (id >= 230) hiW.push(id); else if (id >= 200) midW.push(id); }
  if (hiW.length) wtop.push(`${hiW.length} wave troop${hiW.length > 1 ? 's have ids' : ' has an id'} of 230 or more (#${hiW.slice(0, 6).join(', #')}${hiW.length > 6 ? '…' : ''}): the game never brings a troop like that into a wave.`);
  if (midW.length) wtop.push(`${midW.length} wave troop${midW.length > 1 ? 's have ids' : ' has an id'} from 200 to 229 (#${midW.slice(0, 6).join(', #')}${midW.length > 6 ? '…' : ''}): the game does not count them when it checks that a wave is beaten, so the next wave starts while they are still fighting.`);
  warn.unshift(...wtop);
  if (hiW.length || midW.length) fixes.push(['Give them ids below 200', () => { const r = renumberWaveTroops(S.stg); toast(r.left ? `${r.moved} troops renumbered; ${r.left} could not be (no free ids below 200 - put fewer troops in the groups and reuse troops across waves)` : `${r.moved} troops renumbered`); }]);
  if (warn.length) { const wc = el('div', { class: 'wv-card wv-warn' }, el('h3', { text: 'Check these' })); const ul = el('ul'); for (const x of warn.slice(0, 12)) ul.append(el('li', { text: x })); if (warn.length > 12) ul.append(el('li', { text: `…and ${warn.length - 12} more.` })); wc.append(ul);
    if (fixes.length) { const fr = el('div', { class: 'row' }); for (const [t, f] of fixes) { const b = el('button', { type: 'button', class: 'btn', text: t }); b.onclick = () => { pushUndo(); f(); buildWaves(); needDraw = true; }; fr.append(b); } wc.append(fr); }
    box.append(wc); }

  /* groups */
  /* AI numbers on offer: the ones the groups use (and used before "from scratch"), the AI file opened with "Explain the AI
     numbers…", else the game's own Invasion AI file when the map uses it (AI2_Ruin.txt, built in) */
  const aiFile = (() => { let e = 0x1A0; while (e < 0x1C8 && S.stg.head[e]) e++; return String.fromCharCode(...S.stg.head.slice(0x1A0, e)).toLowerCase(); })();
  const aiDefs = Object.keys(S.ai).length ? S.ai : (typeof BUILTIN_AI === 'object' && BUILTIN_AI[aiFile]) || {};
  const aiIds = [...new Set([...lines.map(x => x.ai), ...(S.aiSeen || []), ...Object.keys(aiDefs).map(Number)])].sort((a, b) => a - b);
  const aiLabel = id => aiDefs[id] ? `${id} · ${aiDefs[id].sum}` : `AI ${id}`;
  const enemy = S.stg.troops.filter(t => (S.stg.playerType[t.player] || 0) === 3);
  const lc = el('div', { class: 'wv-card' }, el('h3', { text: S.waveFilter ? `Groups in wave ${S.waveFilter}` : 'Wave groups' }),
    el('p', { class: 'note', text: 'One row = one group of troops that attacks in every wave from its first to its last, at its level and with its AI orders.' + (Object.keys(S.ai).length ? '' : ' AI orders: if unsure, keep the number the group already has. "Explain the AI numbers…" (top) shows what each number does.') }), legend());
  { /* troops in the groups that belong to a player on player 1's team would fight for the players (made with the first
       "from scratch" Map Forge, Maskullking 2026-12-06): offer to hand them to the enemy */
    const H = S.stg.head, friend = o => H[16 + o] === H[16];
    const bad = S.stg.troops.filter(t => friend(t.player) && lines.some(x => x.troops.includes(t.id)));
    const foe = (() => { const n = o => S.stg.troops.filter(t => t.player === o).length; return [0, 1, 2, 3, 4, 5, 6, 7].filter(o => H[8 + o] >= 3 && H[8 + o] <= 5 && !friend(o)).sort((a, b) => n(b) - n(a))[0]; })();
    if (bad.length && foe != null) lc.append(el('div', { class: 'row wv-warn' }, el('span', { class: 'note', text: `${bad.length} troop${bad.length > 1 ? 's' : ''} in the groups belong${bad.length > 1 ? '' : 's'} to player ${bad[0].player + 1}, on your side, so ${bad.length > 1 ? 'they' : 'it'} would fight for you.` }),
      el('button', { type: 'button', class: 'btn', id: 'wvSide', text: `Make them enemies (player ${foe + 1})`, onclick: () => { pushUndo(); for (const t of bad) { t.raw[0x24] = foe; refreshTroop(t); } S.waveSide = foe; buildWaves(); buildTroopList(); needDraw = true; toast(`${bad.length} troops moved to player ${foe + 1}.`); } })));
  }
  const tbl = el('div', { class: 'wv-table', role: 'table' });
  tbl.append(el('div', { class: 'wv-row wv-th', role: 'row' }, ...['Waves (first – last)', 'Level', 'AI orders · arrives at', 'Troops', ''].map(h => el('span', { role: 'columnheader', text: h }))));
  lines.forEach((x, li) => {
    if (S.waveFilter && !(x.from <= S.waveFilter && S.waveFilter <= x.to)) return;
    const row = el('div', { class: 'wv-row', role: 'row' });
    const wv = el('span', { class: 'wv-cell' }, el('span', { class: 'wv-tag', text: (li + 1) + '.' }), numIn('wf' + li, x.from, 1, 999, v => lineSet(x.l, { from: v })), el('span', { class: 'note', text: '–' }), numIn('wt' + li, x.to, 1, 999, v => lineSet(x.l, { to: v })));
    wv.querySelector('#wf' + li).setAttribute('aria-label', `Group ${li + 1}: first wave`); wv.querySelector('#wt' + li).setAttribute('aria-label', `Group ${li + 1}: last wave`);
    const lvl = el('span', { class: 'wv-cell' }, numIn('wl' + li, x.level, 1, 99, v => lineSet(x.l, { level: v })));
    lvl.querySelector('input').setAttribute('aria-label', `Group ${li + 1}: level`);
    const ai = el('select', { id: 'wa' + li, 'aria-label': 'AI orders for group ' + (li + 1) });
    for (const id of aiIds) ai.append(el('option', { value: String(id), text: aiLabel(id) }));
    ai.value = String(x.ai); ai.onchange = () => { pushUndo(); lineSet(x.l, { ai: +ai.value }); buildWaves(); };
    /* where this group's troops arrive: a fixed area, or a random one of the six (troop record +0xA0, 0xFF = random) */
    const gTroops = x.troops.map(id => byId.get(id)).filter(Boolean), gAreas = new Set(gTroops.map(t => t.raw[0xA0]));
    const gArea = gAreas.size === 1 ? [...gAreas][0] : (gAreas.size ? -2 : 0xFF);
    const ar = el('select', { id: 'wr' + li, 'aria-label': 'Where group ' + (li + 1) + ' arrives', title: 'Where this group\'s troops come in. Random = one of the six spawn areas in Settings, picked for each troop.' });
    ar.append(el('option', { value: '255', text: 'Arrives: random area' }));
    for (const a of S.stg.rects) if (a.id >= 0 && a.id < 255) ar.append(el('option', { value: String(a.id), text: 'Arrives: Area ' + a.id }));
    if (gArea === -2) ar.append(el('option', { value: '-2', text: 'Arrives: mixed', disabled: true }));
    else if (gArea !== 0xFF && !S.stg.rects.some(a => a.id === gArea)) ar.append(el('option', { value: String(gArea), text: 'Arrives: Area ' + gArea + ' (missing)' }));
    ar.value = String(gArea);
    ar.onchange = () => {
      pushUndo(); for (const t of gTroops) t.raw[0xA0] = +ar.value; buildWaves(); needDraw = true;
      const also = lines.map((y, j) => j !== li && y.troops.some(id => x.troops.includes(id)) ? j + 1 : 0).filter(Boolean);   /* the area belongs to the troop, so it goes with it into its other groups */
      if (also.length) toast(`Some of these troops are also in group${also.length > 1 ? 's' : ''} ${also.join(', ')}: they arrive there the same way. To keep the groups apart, give one of them new troops (+ troop → Make a new troop like…).`, 10000);
    };
    const chips = el('span', { class: 'wv-chips' });
    x.troops.forEach((id, k) => {
      const t = byId.get(id), c = chipFor(t, id);
      c.append(el('button', { type: 'button', 'aria-label': 'Remove ' + (t ? tLabel(t) : id) + ' from this group', title: 'Remove from this group', text: '×', onclick: () => { pushUndo(); const tr = x.troops.slice(); tr.splice(k, 1); lineSet(x.l, { troops: tr }); buildWaves(); } }));
      chips.append(c);
    });
    if (x.troops.length < 10) {
      const add = el('select', { id: 'wn' + li, 'aria-label': 'Add a troop to group ' + (li + 1), class: 'wv-add' });
      add.append(el('option', { value: '', text: '+ troop' }));
      const used = new Set(lines.flatMap(y => y.troops));
      const og3 = el('optgroup', { label: 'New troop copied from one in this map' + (S.importPool.length ? ' or ' + S.importName : '') }), og1 = el('optgroup', { label: 'Enemy troops not in any group yet' }), og2 = el('optgroup', { label: 'Enemy troops already in another group' });
      for (const t of enemy) if (!x.troops.includes(t.id)) (used.has(t.id) ? og2 : og1).append(el('option', { value: 'id:' + t.id, text: tLabel(t) + ' · ' + t.w * t.d + ' soldiers' }));
      const kinds = new Map(); for (const t of S.stg.troops.concat(S.importPool)) { const k = t.job + ':' + t.unit + ':' + t.w * t.d; if (!kinds.has(k) && t.job >= 0 && t.unit >= 0) kinds.set(k, t); }
      for (const [k, t] of [...kinds].sort((a, b) => jobName(a[1].job).localeCompare(jobName(b[1].job)))) og3.append(el('option', { value: 'new:' + (S.importPool.includes(t) ? 'i' + S.importPool.indexOf(t) : t.idx), text: kindText(t) + (S.importPool.includes(t) ? ' (from ' + S.importName + ')' : '') }));
      [...kindGroups(), og3, og1, og2].forEach(g => { if (g.children.length) add.append(g); });
      add.onchange = () => {
        const v = add.value; if (!v) return; pushUndo();
        let id;
        if (v.startsWith('id:')) id = +v.slice(3);
        else if (v.startsWith('k:')) id = newWaveTroop(KINDS.get(+v.slice(2)), w).id;
        else { const key = v.slice(4), src = key[0] === 'i' ? S.importPool[+key.slice(1)] : S.stg.troops[+key]; id = newWaveTroop(src, w).id; }
        { const nt = S.stg.troops.find(t => t.id === id); if (nt && gArea !== -2) nt.raw[0xA0] = gArea; }   /* joins the group's arrival area */
        lineSet(x.l, { troops: x.troops.concat([id]) }); buildWaves(); buildTroopList(); needDraw = true;
        toast('Added ' + tLabel(byId.get(id) || S.stg.troops.find(t => t.id === id)) + ' to group ' + (li + 1) + '.');
      };
      add.hidden = true; chips.append(add, pickerFor(add, '+ troop', 'Add a troop to group ' + (li + 1)));
    } else chips.append(el('span', { class: 'note', text: 'full (10 troops)' }));
    const del = el('button', { type: 'button', class: 'btn wv-del', text: 'Delete', title: 'Delete this group (its troops stay in the map)', 'aria-label': 'Delete group ' + (li + 1), onclick: () => { pushUndo(); removeWaveLine(w, x.l); buildWaves(); toast(`Group ${li + 1} deleted. Ctrl+Z brings it back.`); } });
    row.append(wv, lvl, el('span', { class: 'wv-cell', style: 'flex-direction:column;align-items:stretch;gap:4px' }, ai, ar), chips, el('span', { class: 'wv-cell' }, del));
    tbl.append(row);
  });
  lc.append(tbl);
  lc.append(el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: S.waveFilter ? `Add a group for wave ${S.waveFilter}` : 'Add a group (for the next wave)', onclick: () => {
    pushUndo(); const n = S.waveFilter || lastWave + 1;
    addWaveLine(S.stg, w, { from: n, to: n, level: Math.max(1, lv[n - 2] || lv[lv.length - 1] || 1), ai: lines.length ? lines[lines.length - 1].ai : 1 }); buildWaves();
    toast(`Added an empty group for wave ${n}. Add troops to it with + troop.`);
  } }), lines.length ? el('button', { type: 'button', class: 'btn', id: 'wvFresh', text: 'Start the waves from scratch', title: 'Remove every group and the enemy troops in them, then fill the empty group for wave 1 with + troop', onclick: () => {
    pushUndo();
    S.waveSide = wavePlayer(w); S.aiSeen = [...new Set([...(S.aiSeen || []), ...lines.map(x => x.ai)])];
    const enemyIds = new Set(enemy.map(t => t.id)), inGroups = new Set(lines.flatMap(x => x.troops)), keep = lines[0];
    for (const x of lines.slice(1)) removeWaveLine(w, x.l);
    lineSet(keep.l, { troops: [], from: 1, to: 1, level: keep.level || 1 });
    const n0 = S.stg.troops.length;
    S.stg.troops = S.stg.troops.filter(t => !(inGroups.has(t.id) && enemyIds.has(t.id)));
    S.stg.troops.forEach((t, i) => t.idx = i); S.sel = null; S.waveFilter = 0;
    buildWaves(); buildTroopList(); needDraw = true;
    toast(`Cleared: ${lines.length} groups and ${n0 - S.stg.troops.length} wave troops removed. Add troops to group 1 with + troop → New troop, and more groups with "Add a group". Ctrl+Z brings the old waves back.`, 12000);
  } }) : null));
  box.append(lc);

  /* troop kinds */
  const tk = el('div', { class: 'wv-card' }, el('h3', { text: 'Wave troops' }), el('p', { class: 'note', text: 'Every enemy troop that can come in a wave. To change what a troop is, pick any kind under "Turn it into…": the troop takes that kind\'s job, look, soldiers and leader, and keeps its place in the groups and where it arrives. "Led by" puts one of the 11 heroes at the head of a foot troop: the computer fights with that hero, as in the campaign (needs v1.5.1 Test 15 or later). "Borrow troop types from another map…" (top) is only needed for a troop set up in a special way in another map, such as a campaign mission.' }), legend());
  const list = el('div', { class: 'wv-table' });
  list.append(el('div', { class: 'wv-row wv-row2 wv-th' }, ...['Troop', 'Soldiers', 'In waves', 'Turn it into…', 'Led by'].map(h => el('span', { text: h }))));
  const inWaves = id => lines.filter(x => x.troops.includes(id)).map(x => x.from === x.to ? String(x.from) : x.from + '–' + x.to).join(', ');
  const srcKinds = new Map(); for (const t of S.stg.troops.concat(S.importPool)) { const k = t.job + ':' + t.unit + ':' + t.w * t.d; if (!srcKinds.has(k) && t.job >= 0 && t.unit >= 0) srcKinds.set(k, t); }
  const kindsSorted = [...srcKinds].sort((a, b) => jobName(a[1].job).localeCompare(jobName(b[1].job)));
  for (const t of enemy) {
    const sel = el('select', { 'aria-label': 'Turn ' + tLabel(t) + ' into another kind', id: 'wk' + t.idx });
    sel.append(el('option', { value: '', text: 'keep as it is' }));
    for (const g of kindGroups()) sel.append(g);
    const ogm = el('optgroup', { label: 'Like a troop in this map' + (S.importPool.length ? ' or ' + S.importName : '') });
    for (const [k, s] of kindsSorted) if (s !== t) ogm.append(el('option', { value: S.importPool.includes(s) ? 'i' + S.importPool.indexOf(s) : String(s.idx), text: kindText(s) + (S.importPool.includes(s) ? ' (' + S.importName + ')' : '') }));
    if (ogm.children.length) sel.append(ogm);
    sel.onchange = () => { if (!sel.value) return; pushUndo(); const s = sel.value.startsWith('k:') ? KINDS.get(+sel.value.slice(2)) : sel.value[0] === 'i' ? S.importPool[+sel.value.slice(1)] : S.stg.troops[+sel.value]; copyTroopKind(t, s); buildWaves(); needDraw = true; toast(`Troop #${t.id} is now ${jobName(t.job)}.`); };
    const name = el('span', { class: 'wv-cell', title: t.name || '' }, el('span', { class: 'cd', style: `width:8px;height:8px;border-radius:50%;flex:none;background:${jobCat(t.job)[1]}` }), el('span', { text: tLabel(t) }));
    let led;
    if (heroFoot(t.job) || heroOf(t)) {
      led = el('select', { 'aria-label': 'Hero leading ' + tLabel(t), id: 'wh' + t.idx });
      led.append(el('option', { value: '', text: 'its own leader' }));
      for (const [c, n] of HEROES) led.append(el('option', { value: String(c), text: n }));
      led.value = heroOf(t) ? String(t.raw[0x58]) : '';
      led.onchange = () => {
        pushUndo();
        if (led.value) { if (!heroOf(t)) t.ldr0 = [t.raw[0x58], t.raw[0x59]]; t.raw[0x58] = +led.value; t.raw[0x59] = 0; }
        else { const o = t.ldr0 || (S.stg.troops.find(x => x.job === t.job && !heroOf(x)) || { raw: [] }).raw; t.raw[0x58] = t.ldr0 ? o[0] : (o[0x58] || 0); t.raw[0x59] = t.ldr0 ? o[1] : (o[0x59] || 0); }
        refreshTroop(t); buildWaves(); needDraw = true;
        toast(led.value ? `Troop #${t.id} is now led by ${heroOf(t)} (Invasion, Battle for Bersia MP v1.5.1 Test 15 and later). A knocked-out hero leaves the field after 10 seconds.` : `Troop #${t.id} has its own leader again.`, 8000);
      };
    } else led = el('span', { class: 'note', text: '—', title: 'Heroes can lead foot troops only' });
    list.append(el('div', { class: 'wv-row wv-row2' }, name, el('span', { text: String(t.w * t.d) }), el('span', { class: 'note', text: inWaves(t.id) || 'not in any group' }), sel, led));
  }
  tk.append(list);
  box.append(tk);
}
function initWaves() {
  { const real = buildWaves; buildWaves = function () {   /* never leave the page blank: show what went wrong */
      try { real(); } catch (e) { console.error(e); const box = $('wavesBody'); box.innerHTML = ''; box.append(el('p', { class: 'note', text: 'The waves page could not be shown for this map (' + (e && e.message || e) + '). Please send a screenshot of this to the map editor thread, with the name of the map you opened.' })); }
    }; }
  $('bWaves').onclick = () => { if (!$('trigs').hidden && $('waves').hidden) $('bTrig').click(); const p = $('waves'); p.hidden = !p.hidden; document.querySelector('.app').classList.toggle('wv-open', !p.hidden); $('bWaves').setAttribute('aria-pressed', p.hidden ? 'false' : 'true'); $('bWaves').textContent = p.hidden ? 'Waves' : 'Back to the map'; if (!p.hidden) buildWaves(); needDraw = true; };
  $('bAI').onclick = () => $('aiIn').click();
  $('aiIn').onchange = async e => {
    const f = e.target.files[0]; e.target.value = ''; if (!f) return;
    let txt; try { txt = new TextDecoder('euc-kr').decode(await f.arrayBuffer()); } catch (_) { txt = await f.text(); }
    S.ai = parseAI(txt); const n = Object.keys(S.ai).length;
    toast(n ? `Read ${n} AI order lists from ${f.name}.` : f.name + ' has no TROOP_AI_DEF lists.'); buildWaves();
  };
  $('bImp').onclick = () => $('impIn').click();
  $('impIn').onchange = async e => {
    const f = e.target.files[0]; e.target.value = ''; if (!f) return;
    try { const s = parseStg(await f.arrayBuffer()); S.importPool = s.troops.filter(t => t.job >= 0 && t.unit >= 0); S.importName = f.name; toast(`Borrowed the troop types of ${f.name}: pick them under + troop → Make a new troop like…, or under Turn it into….`, 8000); buildWaves(); }
    catch (err) { toast(err.message, 7000); }
  };
}

/* ---------- start ---------- */
buildRail(); buildLayers(); fillSelects(); initWaves();
async function useGameFiles(files, quiet) {
  const { d2, pf } = GA.findIn(files);
  if (!d2) { if (!quiet) toast('Pick your game\'s Data folder (the one with data2.dat in it).', 7000); return false; }
  try {
    const r = await GA.use(d2, pf);
    V3.resetGame(); thumbs = { name: '', urls: null, busy: '' }; buildToolOpts();
    toast(r.props ? `Using your game's ground textures and ${r.props} prop models in the 3D view.` : 'Using your game\'s ground textures in the 3D view. (Map\\K2PropData.txt was not in the picked folder, so props stay as simple shapes.)', 8000);
    if (!S.v3) $('b3d').click();
    return true;
  } catch (e) { toast(e.message, 8000); return false; }
}
$('bLook').onclick = () => $('gameIn').click();
$('gameIn').onchange = async e => { const f = [...e.target.files]; e.target.value = ''; await useGameFiles(f); };
GA.recall().then(async v => { if (!v) return; try { await GA.use(v.data2, v.propFile, true); V3.resetGame(); thumbs = { name: '', urls: null, busy: '' }; buildToolOpts(); } catch (_) { GA.forget(); } });
$('b3d').onclick = () => { const v = !S.v3; if (V3.set(v)) { $('b3d').setAttribute('aria-pressed', v ? 'true' : 'false'); $('b3d').textContent = v ? '2D map' : '3D view'; $('hud3d').hidden = !v; } };
S.m = exampleMap(); S.example = true; S.tplName = 'example (made up)';
computeTileColours();
$('banner').innerHTML = 'This is a made-up example map for trying the tools. <b>Open map files…</b> to load a real one from your game folder (<span style="font-family:var(--mono)">Data\\Mission\\Live</span>: the .map, .stg and .dds), or drop them here. New here? Press <b>Help</b>.';
$('banner').hidden = false;
setTool('select'); refreshInfo(); buildTroopList(); updUndo(); showNameHint();
/* help: shown by the Help button, and once when the editor first opens */
$('bHelp').onclick = () => { try { $('helpNoShow').checked = localStorage.getItem('bmf.helpSeen') === '1'; } catch (_) {} $('dlgHelp').showModal(); };
$('dlgHelp').addEventListener('close', () => { try { localStorage.setItem('bmf.helpSeen', $('helpNoShow').checked ? '1' : '0'); } catch (_) {} });
try { if (localStorage.getItem('bmf.helpSeen') !== '1') setTimeout(() => $('bHelp').click(), 400); } catch (_) { }
requestAnimationFrame(() => { fitView(); redrawAll(); $('hudZoom').textContent = Math.round(S.zoom * 100 / 3) + '%'; frame(); });
