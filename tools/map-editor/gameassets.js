/* ===== Game look for the 3D view (USER 2026-12-01) =====
   Reads the player's own game files in the browser - nothing from the game ships with the editor:
   - Data\data2.dat: the mesh pack ("Crusader Resource File"): the ground atlases data\Map\areaNN_maptile.dds and the prop
     models data\Map\Prop\*.SMFX with their DXT1 / DXT3 textures;
   - Data\Map\K2PropData.txt: which model each prop id uses.
   The chosen files are remembered in the browser (IndexedDB) so the next visit can use them without picking again. */
const GA = (() => {
  let data2 = null, propFile = null, idx = null, propModel = null, ready = false, name = '';
  const cache = new Map();   /* name -> Promise<Uint8Array|null> */

  const cstr = (u8, p, n) => { let s = ''; for (let i = 0; i < n && u8[p + i]; i++) s += String.fromCharCode(u8[p + i]); return s; };
  async function slice(f, a, b) { return new Uint8Array(await f.slice(a, b).arrayBuffer()); }

  /* pack index: u32 at the end -> directory; folders (u32 count, 260-byte name) of 40-byte entries (32-byte name, off, size) */
  async function openPack(f) {
    const t = new DataView((await slice(f, f.size - 4, f.size)).buffer), d = t.getUint32(0, true);
    if (d <= 0 || d >= f.size) throw new Error(f.name + ' is not a game data pack.');
    const h = new DataView((await slice(f, d, d + 0x44)).buffer), nf = h.getUint32(0x24, true);
    const b = await slice(f, d + 0x40, f.size - 4), v = new DataView(b.buffer), out = new Map();
    let p = 0;
    for (let i = 0; i < nf && p + 264 <= b.length; i++) {
      const n = v.getUint32(p, true); p += 264;
      for (let k = 0; k < n && p + 40 <= b.length; k++, p += 40) {
        const nm = cstr(b, p, 32).toLowerCase(), off = v.getUint32(p + 32, true), sz = v.getUint32(p + 36, true);
        if (sz && !out.has(nm)) out.set(nm, [off, sz]);
      }
    }
    if (!out.size) throw new Error(f.name + ' has no files in it.');
    return out;
  }
  function read(nm) {
    nm = nm.toLowerCase();
    if (!cache.has(nm)) {
      const e = idx && idx.get(nm);
      cache.set(nm, e ? slice(data2, e[0], e[0] + e[1]).catch(() => null) : Promise.resolve(null));
    }
    return cache.get(nm);
  }

  /* DDS -> RGBA (top level only): DXT1, DXT3, DXT5 and 32-bit BGRA */
  function c565(c) { return [((c >> 11) & 31) * 255 / 31 | 0, ((c >> 5) & 63) * 255 / 63 | 0, (c & 31) * 255 / 31 | 0]; }
  function dds(u8) {
    const v = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (u8.length < 128 || v.getUint32(0, true) !== 0x20534444) return null;
    const h = v.getUint32(12, true), w = v.getUint32(16, true), four = v.getUint32(84, true), bits = v.getUint32(88, true);
    const out = new Uint8Array(w * h * 4);
    const F = { 0x31545844: 1, 0x33545844: 3, 0x35545844: 5 }[four];
    if (!F) {
      if (bits !== 32) return null;
      for (let i = 0; i < w * h; i++) { const o = 128 + i * 4; out[i * 4] = u8[o + 2]; out[i * 4 + 1] = u8[o + 1]; out[i * 4 + 2] = u8[o]; out[i * 4 + 3] = u8[o + 3]; }
      return { w, h, rgba: out };
    }
    let o = 128;
    const bw = Math.max(1, w >> 2), bh = Math.max(1, h >> 2);
    for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++) {
      let alpha = null;
      if (F === 3) { alpha = []; for (let k = 0; k < 16; k++) alpha.push(((u8[o + (k >> 1)] >> ((k & 1) * 4)) & 15) * 17); o += 8; }
      else if (F === 5) {
        const a0 = u8[o], a1 = u8[o + 1], pal = [a0, a1];
        if (a0 > a1) for (let i = 1; i < 7; i++) pal.push(((7 - i) * a0 + i * a1) / 7 | 0); else { for (let i = 1; i < 5; i++) pal.push(((5 - i) * a0 + i * a1) / 5 | 0); pal.push(0, 255); }
        let lo = u8[o + 2] | (u8[o + 3] << 8) | (u8[o + 4] << 16), hi = u8[o + 5] | (u8[o + 6] << 8) | (u8[o + 7] << 16);
        alpha = []; for (let k = 0; k < 16; k++) { const idx3 = k < 8 ? (lo >> (3 * k)) & 7 : (hi >> (3 * (k - 8))) & 7; alpha.push(pal[idx3]); }
        o += 8;
      }
      const a = v.getUint16(o, true), b = v.getUint16(o + 2, true), bt = v.getUint32(o + 4, true); o += 8;
      const ca = c565(a), cb = c565(b), pal = [ca, cb];
      if (a > b || F !== 1) pal.push(ca.map((x, i) => (2 * x + cb[i]) / 3 | 0), ca.map((x, i) => (x + 2 * cb[i]) / 3 | 0));
      else pal.push(ca.map((x, i) => (x + cb[i]) / 2 | 0), null);
      for (let k = 0; k < 16; k++) {
        const px = bx * 4 + (k & 3), py = by * 4 + (k >> 2); if (px >= w || py >= h) continue;
        const ci = (bt >>> (2 * k)) & 3, c = pal[ci], q = (py * w + px) * 4;
        if (!c) { out[q + 3] = 0; continue; }
        out[q] = c[0]; out[q + 1] = c[1]; out[q + 2] = c[2]; out[q + 3] = alpha ? alpha[k] : 255;
      }
    }
    return { w, h, rgba: out };
  }

  /* SMFX mesh (docs: strident-mesh.md): objects with position, normal, uv and triangles; skins are drawn in bind pose */
  function smfx(u8) {
    const v = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    const ver = v.getInt32(0x20, true), cnt = u8[0x24], msize = ver >= 15 ? 0x850 : 0x84C;
    let p = 0x30; const objs = [];
    for (let o = 0; o < cnt; o++) {
      const flags = v.getUint32(p, true); let nuv = u8[p + 4]; const prim = u8[p + 5]; p += 12;
      p += 255; const nm = cstr(u8, p, 255); p += 255;
      const V = v.getUint32(p, true), I = v.getUint32(p + 4, true), hasmat = v.getUint32(p + 8, true); p += 12;
      let tex = null;
      if (hasmat) { tex = cstr(u8, p + 0x150, 255) || null; p += msize; } else nuv = 1;
      const st = 24 + 8 * Math.max(1, nuv);
      const pos = new Float32Array(V * 3), nrm = new Float32Array(V * 3), uv = new Float32Array(V * 2);
      for (let i = 0; i < V; i++) {
        const q = p + i * st;
        pos[i * 3] = v.getFloat32(q, true); pos[i * 3 + 1] = v.getFloat32(q + 4, true); pos[i * 3 + 2] = v.getFloat32(q + 8, true);
        nrm[i * 3] = v.getFloat32(q + 12, true); nrm[i * 3 + 1] = v.getFloat32(q + 16, true); nrm[i * 3 + 2] = v.getFloat32(q + 20, true);
        uv[i * 2] = v.getFloat32(q + 24, true); uv[i * 2 + 1] = v.getFloat32(q + 28, true);
      }
      p += V * st;
      let tris;
      if (prim === 0) { tris = new Uint16Array(3 * I); for (let i = 0; i < 3 * I; i++) tris[i] = v.getUint16(p + i * 2, true); p += 6 * I; }
      else {
        const s = []; for (let i = 0; i < I; i++) s.push(v.getUint16(p + i * 2, true)); p += 2 * I;
        const t = [];
        for (let k = 0; k + 2 < s.length; k++) { const a = s[k], b = s[k + 1], c = s[k + 2]; if (a === b || b === c || a === c) continue; if (k % 2 === 0) t.push(a, b, c); else t.push(b, a, c); }
        tris = new Uint16Array(t);
      }
      if (flags) { const B = v.getUint32(p, true); p += 4 + 255 * B; const W = v.getUint32(p, true); p += 4 + 12 * W; }
      if (!nm.startsWith('booking') && tris.length) objs.push({ name: nm, tex, pos, nrm, uv, tris });
    }
    return objs;
  }

  /* K2PropData.txt: "id "model.smf" KIND ..." rows between BEGIN_MESH_LIST and END_MESH_LIST */
  function parseProps(text) {
    const out = new Map(); let inList = false;
    for (let line of text.split(/\r?\n/)) {
      line = line.replace(/\/\/.*$/, '');
      if (/BEGIN_MESH_LIST/.test(line)) { inList = true; continue; }
      if (/END_MESH_LIST/.test(line)) { inList = false; continue; }
      if (!inList) continue;
      const m = line.match(/^\s*(\d+)\s+"([^"]*)"/);
      if (m && m[2]) out.set(+m[1], m[2].toLowerCase().replace(/\.smf$/, '.smfx'));
    }
    return out;
  }

  /* ---------- remembering the picked files ---------- */
  function db() {
    return new Promise((res, rej) => { const r = indexedDB.open('bersia-map-forge', 1); r.onupgradeneeded = () => r.result.createObjectStore('files'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  }
  async function remember() {
    try { const d = await db(); const tx = d.transaction('files', 'readwrite'); tx.objectStore('files').put({ data2, propFile }, 'game'); await new Promise(r => { tx.oncomplete = r; tx.onerror = r; }); } catch (_) {}
  }
  async function recall() {
    try {
      const d = await db(); const tx = d.transaction('files', 'readonly'), rq = tx.objectStore('files').get('game');
      const v = await new Promise(r => { rq.onsuccess = () => r(rq.result); rq.onerror = () => r(null); });
      return v && v.data2 ? v : null;
    } catch (_) { return null; }
  }
  async function forget() { try { const d = await db(); const tx = d.transaction('files', 'readwrite'); tx.objectStore('files').delete('game'); } catch (_) {} }

  /* use: data2.dat (required) and K2PropData.txt (for the props); returns a short report */
  async function use(d2, pf, quiet) {
    const i = await openPack(d2);
    if (!i.has('area02_maptile.dds') && !i.has('area01_maptile.dds')) throw new Error(d2.name + ' does not hold the map textures - pick Data\\data2.dat.');
    data2 = d2; idx = i; cache.clear(); propFile = pf || null; propModel = null;
    if (pf) propModel = parseProps(new TextDecoder('latin1').decode(await pf.arrayBuffer()));
    ready = true; name = d2.name;
    if (!quiet) await remember();
    return { textures: true, props: propModel ? propModel.size : 0 };
  }
  /* files from a folder pick (or several files): find Data\data2.dat and Data\Map\K2PropData.txt by path */
  function findIn(files) {
    let d2 = null, pf = null;
    for (const f of files) {
      const p = (f.webkitRelativePath || f.name).toLowerCase().replace(/\\/g, '/');
      if (/(^|\/)data2\.dat$/.test(p) && (!d2 || p.length < (d2.webkitRelativePath || d2.name).length)) d2 = f;
      else if (/(^|\/)k2propdata\.txt$/.test(p)) pf = f;
    }
    return { d2, pf };
  }

  return {
    get ready() { return ready; }, get name() { return name; }, get hasProps() { return !!propModel; },
    use, findIn, recall, forget, read, dds, smfx,
    modelFor: id => propModel ? propModel.get(id) || null : null,
  };
})();
