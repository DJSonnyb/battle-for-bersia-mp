/* ===== 3D view (USER 2026-11-30: "more hands-on than the 2D editor") =====
   A WebGL2 view of the same map: the ground from the height grid (heights in cm, a cell is 125 cm), its tile colours and the
   map layers, props as simple shapes (trees, rocks, walls, bridges...), troops as banners and spawn areas as outlines.
   Every tool works here too: the pointer is traced onto the ground and handed to the same tool code as the 2D map
   (toolDown / toolMove / endStroke), so 2D and 3D always edit the same map. No game files are used or needed. */
const V3 = (() => {
  const cv = document.getElementById('view3');
  let gl = null, ok = false, on = false;
  const cam = { tx: 0, tz: 0, ty: 0, yaw: 0.6, pitch: 0.75, dist: 20000 };
  let progT, progP, progL, progM, hTex, cTex, oTex, tTex, aTex, gTex, useG = false, aName = '', aWant = '', aSize = [1024, 512], texW = 0, texH = 0, shapes = {}, instBuf, lineBuf, lineVao;
  const models = new Map(), texs = new Map();   /* prop id -> { state, parts }, texture name -> GL texture */
  let proj = new Float32Array(16), viewM = new Float32Array(16), vp = new Float32Array(16), eye = [0, 0, 0];
  let camDrag = null, keys = new Set(), last = 0, mouse3 = null;
  const SKY = [0.42, 0.52, 0.62];

  /* ---------- small matrix helpers ---------- */
  function persp(o, fy, a, n, f) { const t = 1 / Math.tan(fy / 2); o.fill(0); o[0] = t / a; o[5] = t; o[10] = (f + n) / (n - f); o[11] = -1; o[14] = 2 * f * n / (n - f); }
  function lookAt(o, e, c) {
    let fx = c[0] - e[0], fy = c[1] - e[1], fz = c[2] - e[2], l = Math.hypot(fx, fy, fz); fx /= l; fy /= l; fz /= l;
    let sx = -fz, sz = fx; l = Math.hypot(sx, sz) || 1; sx /= l; sz /= l;            /* s = f x up(0,1,0) */
    const ux = -sz * fy, uy = sz * fx - sx * fz, uz = sx * fy;                         /* u = s x f (s.y = 0) */
    o.set([sx, ux, -fx, 0, 0, uy, -fy, 0, sz, uz, -fz, 0, -(sx * e[0] + sz * e[2]), -(ux * e[0] + uy * e[1] + uz * e[2]), fx * e[0] + fy * e[1] + fz * e[2], 1]);
  }
  function mul(o, a, b) { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; } }
  function inv(m) {
    const o = new Float32Array(16), a = m;
    const b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4], b03 = a[1] * a[6] - a[2] * a[5], b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6];
    const b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12], b08 = a[8] * a[15] - a[11] * a[12], b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
    const d = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
    o[0] = (a[5] * b11 - a[6] * b10 + a[7] * b09) * d; o[1] = (a[2] * b10 - a[1] * b11 - a[3] * b09) * d; o[2] = (a[13] * b05 - a[14] * b04 + a[15] * b03) * d; o[3] = (a[10] * b04 - a[9] * b05 - a[11] * b03) * d;
    o[4] = (a[6] * b08 - a[4] * b11 - a[7] * b07) * d; o[5] = (a[0] * b11 - a[2] * b08 + a[3] * b07) * d; o[6] = (a[14] * b02 - a[12] * b05 - a[15] * b01) * d; o[7] = (a[8] * b05 - a[10] * b02 + a[11] * b01) * d;
    o[8] = (a[4] * b10 - a[5] * b08 + a[7] * b06) * d; o[9] = (a[1] * b08 - a[0] * b10 - a[3] * b06) * d; o[10] = (a[12] * b04 - a[13] * b02 + a[15] * b00) * d; o[11] = (a[9] * b02 - a[8] * b04 - a[11] * b00) * d;
    o[12] = (a[5] * b07 - a[4] * b09 - a[6] * b06) * d; o[13] = (a[0] * b09 - a[1] * b07 + a[2] * b06) * d; o[14] = (a[13] * b01 - a[12] * b03 - a[14] * b00) * d; o[15] = (a[8] * b03 - a[9] * b01 + a[10] * b00) * d;
    return o;
  }

  /* ---------- shaders ---------- */
  const VT = `#version 300 es
  precision highp float; precision highp int;
  uniform highp sampler2D uH; uniform mat4 uVP; uniform int uW; uniform int uHh;
  out vec2 vUV; out vec3 vN; out vec3 vP;
  float hh(int c, int r) { return texelFetch(uH, ivec2(clamp(c, 0, uW), clamp(r, 0, uHh)), 0).r; }
  void main() {
    int cell = gl_VertexID / 6, k = gl_VertexID - cell * 6;
    int dx = (k == 1 || k == 3 || k == 4) ? 1 : 0, dz = (k == 2 || k == 4 || k == 5) ? 1 : 0;
    int c = cell - (cell / uW) * uW + dx, r = cell / uW + dz;
    float h = hh(c, r);
    vN = normalize(vec3(hh(c - 1, r) - hh(c + 1, r), 250.0, hh(c, r - 1) - hh(c, r + 1)));
    vP = vec3(float(c) * 125.0, h, float(r) * 125.0);
    vUV = vec2(float(c), float(r));
    gl_Position = uVP * vec4(vP, 1.0);
  }`;
  const FT = `#version 300 es
  precision highp float;
  uniform sampler2D uC; uniform sampler2D uO; uniform vec2 uSize; uniform vec3 uEye; uniform vec3 uSky; uniform float uEdge; uniform float uFog;
  uniform highp usampler2D uT; uniform sampler2D uA; uniform float uUseA; uniform vec2 uAS; uniform sampler2D uG; uniform float uUseG;
  in vec2 vUV; in vec3 vN; in vec3 vP; out vec4 o;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  void main() {
    vec2 uv = vUV / uSize;
    vec3 col;
    if (uUseA > 0.5) {   /* the game's own ground atlas: 14 x 6 tiles, flip code in bits 14-15 (docs map.md) */
      ivec2 cell = ivec2(clamp(floor(vUV), vec2(0.0), uSize - 1.0));
      uint t = texelFetch(uT, cell, 0).r;
      int i = int(t & 0x3fffu), fl = int(t >> 14u);
      vec2 f = clamp(vUV - vec2(cell), 0.0, 1.0);
      float du = 0.0625 - 2.0 / uAS.x, dv = 0.125 - 2.0 / uAS.y;
      float u0 = float(i - (i / 14) * 14) * 0.0703125 + 0.0078125 + 1.0 / uAS.x, v0 = float(i / 14) * 0.15625 + 0.03125 + 1.0 / uAS.y;
      float uu = (fl == 1 || fl == 3) ? 1.0 - f.x : f.x, vv = (fl == 0 || fl == 1) ? 1.0 - f.y : f.y;
      col = textureGrad(uA, vec2(u0 + uu * du, v0 + vv * dv), dFdx(vUV) * vec2(du, dv), dFdy(vUV) * vec2(du, dv)).rgb;
    } else {
      col = texture(uC, uv).rgb;
      vec2 q = floor(vP.xz / 31.25);
      col *= 0.93 + 0.12 * hash(q) + 0.05 * hash(floor(vP.xz / 125.0));
    }
    if (uUseG > 0.5) col *= texture(uG, uv).rgb * (255.0 / 128.0);   /* Colour tool ground layer: value / 128, as the game */
    vec4 ov = texture(uO, uv);
    col = mix(col, ov.rgb, ov.a * 0.85);
    vec3 L = normalize(vec3(-0.45, 0.8, 0.4));
    float d = max(dot(normalize(vN), L), 0.0);
    col *= 0.42 + 0.72 * d;
    if (uEdge > 0.5) { vec2 e = min(vUV, uSize - vUV); if (min(e.x, e.y) < 24.0) col *= 0.55; }
    float dist = length(vP - uEye);
    col = mix(col, uSky, clamp((dist - uFog) / (uFog * 2.5), 0.0, 0.75));
    o = vec4(col, 1.0);
  }`;
  const VP = `#version 300 es
  precision highp float;
  layout(location=0) in vec3 aP; layout(location=1) in vec3 aN;
  layout(location=2) in vec4 iP; layout(location=3) in vec3 iS; layout(location=4) in vec4 iC;
  uniform mat4 uVP; out vec3 vN; out vec4 vC; out vec3 vW;
  void main() {
    float c = cos(iP.w), s = sin(iP.w);
    vec3 p = aP * iS; p = vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z);
    vN = vec3(c * aN.x + s * aN.z, aN.y, -s * aN.x + c * aN.z);
    vW = p + iP.xyz; vC = iC;
    gl_Position = uVP * vec4(vW, 1.0);
  }`;
  const FP = `#version 300 es
  precision highp float;
  uniform vec3 uEye; uniform vec3 uSky; uniform float uFog;
  in vec3 vN; in vec4 vC; in vec3 vW; out vec4 o;
  void main() {
    vec3 L = normalize(vec3(-0.45, 0.8, 0.4));
    vec3 col = vC.rgb * (0.45 + 0.7 * max(dot(normalize(vN), L), 0.0));
    float dist = length(vW - uEye);
    col = mix(col, uSky, clamp((dist - uFog) / (uFog * 2.5), 0.0, 0.75));
    o = vec4(col, vC.a);
  }`;
  const VM = `#version 300 es
  precision highp float;
  layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=5) in vec2 aUV;
  layout(location=2) in vec4 iP; layout(location=3) in vec3 iS; layout(location=4) in vec4 iC;
  uniform mat4 uVP; out vec3 vN; out vec4 vC; out vec3 vW; out vec2 vT;
  void main() {
    float c = cos(iP.w), s = sin(iP.w);
    vec3 p = aP * iS; p = vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z);
    vN = vec3(c * aN.x + s * aN.z, aN.y, -s * aN.x + c * aN.z);
    vW = p + iP.xyz; vC = iC; vT = aUV;
    gl_Position = uVP * vec4(vW, 1.0);
  }`;
  const FM = `#version 300 es
  precision highp float;
  uniform vec3 uEye; uniform vec3 uSky; uniform float uFog; uniform sampler2D uTx; uniform float uHasTx;
  in vec3 vN; in vec4 vC; in vec3 vW; in vec2 vT; out vec4 o;
  void main() {
    vec4 t = uHasTx > 0.5 ? texture(uTx, vT) : vec4(0.62, 0.6, 0.55, 1.0);
    if (t.a < 0.45) discard;
    vec3 L = normalize(vec3(-0.45, 0.8, 0.4)), n = normalize(vN);
    vec3 col = t.rgb * vC.rgb * (0.5 + 0.65 * abs(dot(n, L)));
    float dist = length(vW - uEye);
    col = mix(col, uSky, clamp((dist - uFog) / (uFog * 2.5), 0.0, 0.75));
    o = vec4(col, vC.a);
  }`;
  const VL = `#version 300 es
  layout(location=0) in vec3 aP; uniform mat4 uVP; void main() { gl_Position = uVP * vec4(aP, 1.0); gl_Position.z -= 0.0004 * gl_Position.w; }`;
  const FL = `#version 300 es
  precision highp float; uniform vec4 uC; out vec4 o; void main() { o = uC; }`;

  function prog(vs, fs) {
    const mk = (t, src) => { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const p = gl.createProgram(); gl.attachShader(p, mk(gl.VERTEX_SHADER, vs)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }

  /* ---------- shapes: unit meshes, base at y = 0 ---------- */
  function meshBox() {
    const P = [], N = [];
    const f = (n, a, b, c, d) => { for (const v of [a, b, c, a, c, d]) { P.push(...v); N.push(...n); } };
    const x0 = -0.5, x1 = 0.5, z0 = -0.5, z1 = 0.5;
    f([0, 1, 0], [x0, 1, z0], [x0, 1, z1], [x1, 1, z1], [x1, 1, z0]);
    f([0, -1, 0], [x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1]);
    f([1, 0, 0], [x1, 0, z0], [x1, 1, z0], [x1, 1, z1], [x1, 0, z1]);
    f([-1, 0, 0], [x0, 0, z0], [x0, 0, z1], [x0, 1, z1], [x0, 1, z0]);
    f([0, 0, 1], [x0, 0, z1], [x1, 0, z1], [x1, 1, z1], [x0, 1, z1]);
    f([0, 0, -1], [x0, 0, z0], [x0, 1, z0], [x1, 1, z0], [x1, 0, z0]);
    return { P, N };
  }
  function meshCone(seg) {
    const P = [], N = [];
    for (let i = 0; i < seg; i++) {
      const a0 = i / seg * 6.2832, a1 = (i + 1) / seg * 6.2832, am = (a0 + a1) / 2;
      const p0 = [Math.cos(a0), 0, Math.sin(a0)], p1 = [Math.cos(a1), 0, Math.sin(a1)];
      const n = [Math.cos(am) * 0.8, 0.6, Math.sin(am) * 0.8];
      P.push(...p0, 0, 1, 0, ...p1); N.push(...n, ...n, ...n);
      P.push(...p0, ...p1, 0, 0, 0); N.push(0, -1, 0, 0, -1, 0, 0, -1, 0);
    }
    return { P, N };
  }
  function meshRock() {   /* a lumpy octahedron-ish boulder */
    const t = [[1, .35, 0], [0, .35, 1], [-1, .35, 0], [0, .35, -1]].map((v, i) => [v[0] * (0.85 + 0.2 * (i % 2)), v[1], v[2] * (0.9 + 0.15 * ((i + 1) % 2))]);
    const top = [0.1, 1, -0.05], bot = [0, 0, 0], P = [], N = [];
    const tri = (a, b, c) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]]; let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n) || 1; n = n.map(x => x / l); P.push(...a, ...b, ...c); N.push(...n, ...n, ...n); };
    for (let i = 0; i < 4; i++) { const a = t[i], b = t[(i + 1) % 4]; tri(a, top, b); tri(a, b, bot); }
    return { P, N };
  }
  function makeShape(m) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    const d = new Float32Array(m.P.length * 2);
    for (let i = 0; i < m.P.length / 3; i++) { d.set(m.P.slice(i * 3, i * 3 + 3), i * 6); d.set(m.N.slice(i * 3, i * 3 + 3), i * 6 + 3); }
    gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
    gl.bindBuffer(gl.ARRAY_BUFFER, instBuf);
    const st = 44;
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, st, 0); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, st, 16); gl.vertexAttribDivisor(3, 1);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 4, gl.FLOAT, false, st, 28); gl.vertexAttribDivisor(4, 1);
    gl.bindVertexArray(null);
    return { vao, n: m.P.length / 3, list: [] };
  }

  function init() {
    if (gl) return ok;
    gl = cv.getContext('webgl2', { antialias: true });
    if (!gl) { toast('3D needs a browser with WebGL 2 (Chrome, Edge or Firefox).', 7000); return false; }
    try {
      progT = prog(VT, FT); progP = prog(VP, FP); progL = prog(VL, FL); progM = prog(VM, FM);
      instBuf = gl.createBuffer();
      shapes = { box: makeShape(meshBox()), cone: makeShape(meshCone(9)), rock: makeShape(meshRock()) };
      hTex = gl.createTexture(); cTex = gl.createTexture(); oTex = gl.createTexture(); tTex = gl.createTexture(); aTex = gl.createTexture(); gTex = gl.createTexture();
      lineBuf = gl.createBuffer(); lineVao = gl.createVertexArray(); gl.bindVertexArray(lineVao); gl.bindBuffer(gl.ARRAY_BUFFER, lineBuf);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0); gl.bindVertexArray(null);
      ok = true;
    } catch (e) { toast('3D view could not start: ' + e.message, 9000); ok = false; }
    return ok;
  }

  /* ---------- map data -> textures ---------- */
  function upHeights() {
    const m = S.m, w = m.W + 1, h = m.H + 1, f = new Float32Array(w * h);
    for (let i = 0; i < f.length; i++) f[i] = m.heights[i];
    gl.bindTexture(gl.TEXTURE_2D, hTex);
    if (texW !== m.W || texH !== m.H) gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, w, h, 0, gl.RED, gl.FLOAT, f);
    else gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RED, gl.FLOAT, f);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  }
  function upColours() {
    const m = S.m, d = new Uint8Array(m.W * m.H * 4);
    for (let i = 0; i < m.W * m.H; i++) {
      const t = m.tiles[i], col = S.tileCol[Math.min(83, t & 0x3fff)], fl = (t >> 14) & 3, j = fl === 1 ? 0.97 : fl === 2 ? 1.02 : fl === 3 ? 0.99 : 1;
      d[i * 4] = Math.min(255, col[0] * j); d[i * 4 + 1] = Math.min(255, col[1] * j); d[i * 4 + 2] = Math.min(255, col[2] * j); d[i * 4 + 3] = 255;
    }
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.bindTexture(gl.TEXTURE_2D, tTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, m.W, m.H, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, m.tiles);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.bindTexture(gl.TEXTURE_2D, cTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, m.W, m.H, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    /* ground colour layer: rows south -> north in the map, the view's rows run north -> south */
    const L = S.layers.tint && m.tint ? m.tint[0] : null; useG = !!L;
    if (L) {
      const g = new Uint8Array(m.W * m.H * 4);
      for (let r = 0; r < m.H; r++) for (let c = 0; c < m.W; c++) { const i = 3 * ((m.H - 1 - r) * m.W + c), q = 4 * (r * m.W + c); g[q] = L[i]; g[q + 1] = L[i + 1]; g[q + 2] = L[i + 2]; g[q + 3] = 255; }
      gl.bindTexture(gl.TEXTURE_2D, gTex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, m.W, m.H, 0, gl.RGBA, gl.UNSIGNED_BYTE, g);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    }
  }
  function upOverlay() {
    renderOver();
    gl.bindTexture(gl.TEXTURE_2D, oTex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, overCv);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  }

  /* ---------- the game's own look (GA, gameassets.js) ---------- */
  function glTex(img, rep, maxLevel) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, img.w, img.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, img.rgba);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, rep ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, rep ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    if (maxLevel != null) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, maxLevel);
    return t;
  }
  function wantAtlas() {
    const nm = GA.ready ? S.m.tileset.toLowerCase().replace(/\.tga$/, '.dds') : '';
    if (nm === aWant) return; aWant = nm;
    if (!nm) { aName = ''; return; }
    GA.read(nm).then(b => {
      if (aWant !== nm) return;
      const img = b && GA.dds(b); if (!img) { aName = ''; return; }
      if (aTex) gl.deleteTexture(aTex); aTex = glTex(img, false, 3); aSize = [img.w, img.h]; aName = nm; needDraw = true;
    });
  }
  function texFor(name) {
    if (!name) return null;
    const key = name.toLowerCase().replace(/\.[a-z0-9]+$/, '') + '.dds';
    if (!texs.has(key)) { texs.set(key, null); GA.read(key).then(b => { const img = b && GA.dds(b); if (img) { texs.set(key, glTex(img, true)); needDraw = true; } }); }
    return texs.get(key);
  }
  function model(id) {
    let e = models.get(id); if (e) return e;
    e = { state: 'loading', parts: [], list: [] }; models.set(id, e);
    const nm = GA.modelFor(id);
    if (!nm) { e.state = 'none'; return e; }
    GA.read(nm).then(b => {
      if (!b) { e.state = 'none'; return; }
      let objs; try { objs = GA.smfx(b); } catch (_) { e.state = 'none'; return; }
      for (const o of objs) {
        const V = o.pos.length / 3, d = new Float32Array(V * 8);
        for (let i = 0; i < V; i++) {   /* model z points north; the 3D view's z points south */
          d.set([o.pos[i * 3], o.pos[i * 3 + 1], -o.pos[i * 3 + 2], o.nrm[i * 3], o.nrm[i * 3 + 1], -o.nrm[i * 3 + 2], o.uv[i * 2], o.uv[i * 2 + 1]], i * 8);
        }
        const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
        const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0);
        gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 32, 12);
        gl.enableVertexAttribArray(5); gl.vertexAttribPointer(5, 2, gl.FLOAT, false, 32, 24);
        const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, o.tris, gl.STATIC_DRAW);
        gl.bindBuffer(gl.ARRAY_BUFFER, instBuf);
        gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 44, 0); gl.vertexAttribDivisor(2, 1);
        gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, 44, 16); gl.vertexAttribDivisor(3, 1);
        gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 4, gl.FLOAT, false, 44, 28); gl.vertexAttribDivisor(4, 1);
        gl.bindVertexArray(null);
        e.parts.push({ vao, n: o.tris.length, tex: o.tex });
      }
      e.state = e.parts.length ? 'ok' : 'none'; needDraw = true;
    });
    return e;
  }
  function resetGame() { models.clear(); texs.clear(); aWant = ''; aName = ''; needDraw = true; }

  /* ---------- props, troops -> instances ---------- */
  const hex = h => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
  const Z = y => S.m.H * CELL - y;   /* north (map y) -> 3D z */
  function addI(shape, x, h, z, yaw, sx, sy, sz, c, a) { shapes[shape].list.push(x, h, z, yaw, sx, sy, sz, c[0], c[1], c[2], a == null ? 1 : a); }
  function propInst(p, al) {
    const tn = tintProp(S.m, p), tf = tn ? tn.map(v => v / 128) : null;   /* Colour tool: one colour per prop, as the game */
    if (GA.ready && GA.hasProps) {
      const e = model(p.id);
      if (e.state === 'ok') { e.list.push(p.x, p.h, Z(p.y), (p.rot & 0x3ff) / 1024 * 6.2832, 1, 1, 1, tf ? tf[0] : 1, tf ? tf[1] : 1, tf ? tf[2] : 1, al); return; }
      if (e.state === 'loading') return;
    }
    const k = propKind(p.id), g = propGroup(p.id), z = Z(p.y), yaw = (p.rot & 0x3ff) / 1024 * 6.2832, v = 0.85 + (((p.rot >>> 16) & 15) / 15) * 0.3;
    const A = (sh, x, h, zz, yw, sx, sy, sz, c) => addI(sh, x, h, zz, yw, sx, sy, sz, tf ? c.map((v, i) => v * tf[i]) : c, al);
    if (p.id === 420) { A('box', p.x, p.h, z, yaw, 90, 170, 50, [0.45, 0.95, 0.78]); return; }
    if (k === 'Tree') { A('box', p.x, p.h, z, yaw, 55 * v, 320 * v, 55 * v, [0.33, 0.22, 0.13]); A('cone', p.x, p.h + 220 * v, z, yaw, 250 * v, 820 * v, 250 * v, [0.12, 0.3, 0.13]); }
    else if (k === 'Undergrowth') A('cone', p.x, p.h, z, yaw, 150 * v, 210 * v, 150 * v, [0.24, 0.42, 0.18]);
    else if (k === 'Bridge') A('box', p.x, p.h + 40, z, yaw, 420, 70, 1000, [0.45, 0.32, 0.2]);
    else if (g === 'rocks') A('rock', p.x, p.h - 20, z, yaw, 240 * v, 230 * v, 240 * v, [0.55, 0.53, 0.5]);
    else if (g === 'build') {
      if (/Camp/.test(k)) A('cone', p.x, p.h, z, yaw, 230, 320, 230, [0.72, 0.62, 0.45]);
      else if (/Tombstone/.test(k)) A('box', p.x, p.h, z, yaw, 70, 140, 40, [0.6, 0.6, 0.58]);
      else if (/Ruin/.test(k)) A('box', p.x, p.h, z, yaw, /large/.test(k) ? 700 : /medium/.test(k) ? 500 : 320, 260, 260, [0.62, 0.58, 0.5]);
      else A('box', p.x, p.h, z, yaw, 520, 450, 180, [0.7, 0.64, 0.54]);
    }
    else if (k === 'Fire or smoke') A('cone', p.x, p.h, z, yaw, 70, 160, 70, [0.95, 0.5, 0.15]);
    else if (k === 'Corpse' || k === 'Bones') A('box', p.x, p.h, z, yaw, 160, 30, 80, [0.5, 0.45, 0.38]);
    else A('box', p.x, p.h, z, yaw, 90, 90, 90, [0.8, 0.76, 0.6]);
  }
  function buildInstances() {
    for (const k in shapes) shapes[k].list = [];
    for (const e of models.values()) e.list = [];
    const m = S.m, L = S.layers;
    if (L.props) for (const p of m.props) propInst(p, 1);
    /* the prop tool shows the chosen prop under the pointer before it is placed */
    if (S.tool === 'prop' && S.propSel != null && mouse3) {
      const c = Math.floor(mouse3.cx), r = Math.floor(mouse3.cy);
      if (c >= 0 && r >= 0 && c < m.W && r < m.H) {
        const x = (c + 0.5) * CELL, y = (m.H - r - 0.5) * CELL;
        propInst({ id: S.propSel, x, y, h: groundHeight(m, x, y) + Math.round(S.propLift * 100), rot: Math.round(S.facing / 360 * 1024) & 0x3ff }, 0.55);
      }
    }
    if (S.stg && L.troops) for (const t of S.stg.troops) {
      if (!t.start && !L.later) continue;
      const h = groundHeight(m, t.x, t.y), z = Z(t.y), col = hex(PLAYER_COL[t.player] || '#ffffff'), sel = S.sel && S.sel.type === 'troop' && S.sel.obj === t;
      const pt = S.stg.playerType[t.player] || 0, big = pt === 1 || pt === 2, a = t.start ? 1 : 0.55, k = Math.max(1, Math.min(4, cam.dist / 9000));
      const ang = -t.dir * Math.PI / 4;   /* dir 0 = east, 2 = north */
      addI('box', t.x, h, z, 0, (sel ? 40 : 26) * k, (big ? 620 : 460) * k, (sel ? 40 : 26) * k, sel ? [1, 1, 1] : [0.2, 0.17, 0.14]);
      addI('box', t.x + Math.cos(ang) * 110 * k, h + (big ? 440 : 300) * k, z + Math.sin(ang) * 110 * k, -ang, 220 * k, 160 * k, 12 * k, col.map(c => c * a + (sel ? 0.15 : 0)));
      addI('cone', t.x, h, z, 0, (big ? 130 : 95) * k, 30 * k, (big ? 130 : 95) * k, col.map(c => c * 0.8 * a));
    }
  }

  /* ---------- lines: brush ring, spawn areas ---------- */
  function ringAt(cx, cy, rad) {
    const m = S.m, out = [];
    for (let i = 0; i <= 64; i++) {
      const a = i / 64 * 6.2832, x = (cx + Math.cos(a) * rad) * CELL, z = (cy + Math.sin(a) * rad) * CELL;
      out.push(x, groundHeight(m, Math.max(0, Math.min(m.W * CELL, x)), Math.max(0, Math.min(m.H * CELL, m.H * CELL - z))) + 15, z);
    }
    return out;
  }
  function rectLine(a) {
    const m = S.m, x0 = Math.min(a.l, a.r), x1 = Math.max(a.l, a.r), y0 = Math.min(a.t, a.b), y1 = Math.max(a.t, a.b), out = [];
    const seg = (xa, ya, xb, yb) => { const n = Math.max(2, Math.ceil(Math.hypot(xb - xa, yb - ya) / 250)); for (let i = 0; i <= n; i++) { const x = xa + (xb - xa) * i / n, y = ya + (yb - ya) * i / n; out.push(x, groundHeight(m, x, y) + 20, Z(y)); } };
    seg(x0, y0, x1, y0); seg(x1, y0, x1, y1); seg(x1, y1, x0, y1); seg(x0, y1, x0, y0);
    return out;
  }
  function drawLine(pts, col) {
    if (pts.length < 6) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, lineBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pts), gl.DYNAMIC_DRAW);
    gl.uniform4fv(progL.u.uC, col); gl.bindVertexArray(lineVao); gl.drawArrays(gl.LINE_STRIP, 0, pts.length / 3);
  }

  /* ---------- camera ---------- */
  function fit() {
    const m = S.m; if (!m) return;
    cam.tx = m.W * CELL / 2; cam.tz = m.H * CELL / 2; cam.ty = groundHeight(m, cam.tx, m.H * CELL - cam.tz);
    cam.dist = Math.max(m.W, m.H) * CELL * 0.9; cam.pitch = 0.8; cam.yaw = 0.5;
  }
  function updCam(w, h) {
    const cp = Math.cos(cam.pitch);
    eye = [cam.tx + cam.dist * cp * Math.sin(cam.yaw), cam.ty + cam.dist * Math.sin(cam.pitch), cam.tz + cam.dist * cp * Math.cos(cam.yaw)];
    const m = S.m, gx = Math.max(0, Math.min(m.W * CELL, eye[0])), gz = Math.max(0, Math.min(m.H * CELL, eye[2]));
    eye[1] = Math.max(eye[1], groundHeight(m, gx, m.H * CELL - gz) + 180);   /* never below the ground */
    const size = Math.max(S.m.W, S.m.H) * CELL;
    persp(proj, 0.9, w / Math.max(1, h), Math.max(20, cam.dist * 0.02), cam.dist * 3 + size * 2);
    lookAt(viewM, eye, [cam.tx, cam.ty, cam.tz]); mul(vp, proj, viewM);
  }
  function project(x, y, z) {
    const r = cv.getBoundingClientRect(), v = vp;
    const X = v[0] * x + v[4] * y + v[8] * z + v[12], Y = v[1] * x + v[5] * y + v[9] * z + v[13], W = v[3] * x + v[7] * y + v[11] * z + v[15];
    if (W <= 0) return null;
    return [(X / W * 0.5 + 0.5) * r.width, (0.5 - Y / W * 0.5) * r.height];
  }
  /* trace a screen point onto the ground: march along the ray, then refine */
  function pick(sx, sy) {
    const m = S.m, r = cv.getBoundingClientRect(), iv = inv(vp);
    const nx = sx / r.width * 2 - 1, ny = 1 - sy / r.height * 2;
    const un = (z) => { const x = iv[0] * nx + iv[4] * ny + iv[8] * z + iv[12], y = iv[1] * nx + iv[5] * ny + iv[9] * z + iv[13], zz = iv[2] * nx + iv[6] * ny + iv[10] * z + iv[14], w = iv[3] * nx + iv[7] * ny + iv[11] * z + iv[15]; return [x / w, y / w, zz / w]; };
    const a = un(-1), b = un(1), d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], len = Math.hypot(...d); d[0] /= len; d[1] /= len; d[2] /= len;
    const gh = (x, z) => groundHeight(m, Math.max(0, Math.min(m.W * CELL, x)), Math.max(0, Math.min(m.H * CELL, m.H * CELL - z)));
    const step = 60, maxT = Math.min(len, cam.dist * 4 + Math.max(m.W, m.H) * CELL * 2);
    let t0 = 0, prevAbove = true;
    for (let t = 0; t < maxT; t += step * (1 + t / 20000)) {
      const x = a[0] + d[0] * t, y = a[1] + d[1] * t, z = a[2] + d[2] * t;
      const above = y > gh(x, z);
      if (!above && prevAbove && t > 0) {
        let lo = t0, hi = t;
        for (let i = 0; i < 20; i++) { const mid = (lo + hi) / 2, mx = a[0] + d[0] * mid, my = a[1] + d[1] * mid, mz = a[2] + d[2] * mid; if (my > gh(mx, mz)) lo = mid; else hi = mid; }
        const x2 = a[0] + d[0] * hi, z2 = a[2] + d[2] * hi;
        return { x: x2, z: z2, cx: x2 / CELL, cy: z2 / CELL };
      }
      prevAbove = above; t0 = t;
    }
    /* no ground hit (looking at the sky): use the plane at the camera target height */
    if (d[1] < -1e-4) { const t = (cam.ty - a[1]) / d[1], x = a[0] + d[0] * t, z = a[2] + d[2] * t; return { x, z, cx: x / CELL, cy: z / CELL }; }
    return null;
  }
  function hit3(p, kind) {
    if (kind === 'prop') {
      let best = null, bd = 18;
      for (const q of S.m.props) { const pr = project(q.x, q.h + 80, Z(q.y)); if (!pr) continue; const d = Math.hypot(pr[0] - p.sx, pr[1] - p.sy); if (d < bd) { bd = d; best = q; } }
      return best;
    }
    if (!S.stg) return null;
    if (S.layers.troops) {
      let best = null, bd = 18;
      for (const t of S.stg.troops) {
        if (!t.start && !S.layers.later) continue;
        const h = groundHeight(S.m, t.x, t.y);
        for (const yy of [h + 60, h + 350 * Math.max(1, Math.min(4, cam.dist / 9000))]) { const q = project(t.x, yy, Z(t.y)); if (!q) continue; const dd = Math.hypot(q[0] - p.sx, q[1] - p.sy); if (dd < bd) { bd = dd; best = t; } }
      }
      if (best) return { type: 'troop', obj: best };
    }
    if (S.layers.areas) {
      const [wx, wy] = cellToWorld(p.cx, p.cy), tol = Math.max(160, cam.dist * 0.012);
      /* USER 2026-12-20 (Nokinsu: "the resize box for spawn areas is not working"): the 3D view returned corner: true, but the shared
         drag (app.js toolMove) moves the edges named by corner.xk / corner.yk - a 3D corner drag changed nothing (and wrote
         a[undefined]). Now the same corner records as the 2D view, all four corners, the selected area first. */
      const order = S.sel && S.sel.type === 'rect' && S.stg.rects.includes(S.sel.obj) ? [S.sel.obj, ...S.stg.rects.filter(r => r !== S.sel.obj)] : S.stg.rects;
      for (const a of order) {
        const xmax = a.r >= a.l ? 'r' : 'l', xmin = xmax === 'r' ? 'l' : 'r', ymax = a.b >= a.t ? 'b' : 't', ymin = ymax === 'b' ? 't' : 'b';
        for (const [xk, yk] of [[xmax, ymin], [xmin, ymax], [xmax, ymax], [xmin, ymin]])
          if (Math.abs(wx - a[xk]) < tol && Math.abs(wy - a[yk]) < tol) return { type: 'rect', obj: a, corner: { xk, yk, cur: 'move' } };
      }
      for (const a of S.stg.rects.slice().reverse()) if (wx >= Math.min(a.l, a.r) && wx <= Math.max(a.l, a.r) && wy >= Math.min(a.t, a.b) && wy <= Math.max(a.t, a.b)) return { type: 'rect', obj: a };
    }
    return null;
  }

  /* ---------- frame ---------- */
  function draw(now) {
    const m = S.m; if (!m || !ok) return;
    const dt = Math.min(0.1, (now - (last || now)) / 1000); last = now;
    if (keys.size) {
      const sp = cam.dist * 1.1 * dt, fx = -Math.sin(cam.yaw), fz = -Math.cos(cam.yaw);
      if (keys.has('w') || keys.has('arrowup')) { cam.tx += fx * sp; cam.tz += fz * sp; }
      if (keys.has('s') || keys.has('arrowdown')) { cam.tx -= fx * sp; cam.tz -= fz * sp; }
      if (keys.has('a') || keys.has('arrowleft')) { cam.tx += fz * sp; cam.tz -= fx * sp; }
      if (keys.has('d') || keys.has('arrowright')) { cam.tx -= fz * sp; cam.tz += fx * sp; }
      if (keys.has('q')) cam.yaw += 1.6 * dt; if (keys.has('e')) cam.yaw -= 1.6 * dt;
      if (keys.has('r')) cam.pitch = Math.min(1.5, cam.pitch + 1.2 * dt); if (keys.has('f')) cam.pitch = Math.max(0.08, cam.pitch - 1.2 * dt);
      clampTarget();
    }
    const dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    if (texW !== m.W || texH !== m.H || needBase) {
      const heightsOnly = stroke && ['raise', 'lower', 'flatten', 'smooth', 'level'].includes(S.tool) && texW === m.W && texH === m.H;
      upHeights(); if (!heightsOnly) upColours(); texW = m.W; texH = m.H; needBase = false;
    }
    if (needOver) { upOverlay(); needOver = false; }
    needDraw = false;
    updCam(w, h);
    gl.viewport(0, 0, cv.width, cv.height);
    gl.clearColor(SKY[0], SKY[1], SKY[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    const fog = Math.max(8000, cam.dist * 1.6);
    /* ground */
    gl.useProgram(progT.p);
    gl.uniformMatrix4fv(progT.u.uVP, false, vp); gl.uniform1i(progT.u.uW, m.W); gl.uniform1i(progT.u.uHh, m.H);
    gl.uniform2f(progT.u.uSize, m.W, m.H); gl.uniform3fv(progT.u.uEye, eye); gl.uniform3fv(progT.u.uSky, SKY);
    gl.uniform1f(progT.u.uEdge, S.layers.edge ? 1 : 0); gl.uniform1f(progT.u.uFog, fog);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, hTex); gl.uniform1i(progT.u.uH, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, cTex); gl.uniform1i(progT.u.uC, 1);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, oTex); gl.uniform1i(progT.u.uO, 2);
    wantAtlas();
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, tTex); gl.uniform1i(progT.u.uT, 3);
    gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, aTex); gl.uniform1i(progT.u.uA, 4);
    gl.uniform1f(progT.u.uUseA, aName ? 1 : 0); gl.uniform2f(progT.u.uAS, aSize[0], aSize[1]);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, gTex); gl.uniform1i(progT.u.uG, 5); gl.uniform1f(progT.u.uUseG, useG ? 1 : 0);
    gl.bindVertexArray(null);
    gl.drawArrays(gl.TRIANGLES, 0, m.W * m.H * 6);
    /* props and troops */
    buildInstances();
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(progP.p);
    gl.uniformMatrix4fv(progP.u.uVP, false, vp); gl.uniform3fv(progP.u.uEye, eye); gl.uniform3fv(progP.u.uSky, SKY); gl.uniform1f(progP.u.uFog, fog);
    for (const k in shapes) {
      const s = shapes[k]; if (!s.list.length) continue;
      gl.bindBuffer(gl.ARRAY_BUFFER, instBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(s.list), gl.DYNAMIC_DRAW);
      gl.bindVertexArray(s.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, s.n, s.list.length / 11);
    }
    /* the game's own prop models */
    let any = false; for (const e of models.values()) if (e.list.length) { any = true; break; }
    if (any) {
      gl.useProgram(progM.p);
      gl.uniformMatrix4fv(progM.u.uVP, false, vp); gl.uniform3fv(progM.u.uEye, eye); gl.uniform3fv(progM.u.uSky, SKY); gl.uniform1f(progM.u.uFog, fog);
      gl.activeTexture(gl.TEXTURE0); gl.uniform1i(progM.u.uTx, 0);
      for (const e of models.values()) {
        if (!e.list.length) continue;
        gl.bindBuffer(gl.ARRAY_BUFFER, instBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(e.list), gl.DYNAMIC_DRAW);
        for (const pt of e.parts) {
          const t = texFor(pt.tex); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1f(progM.u.uHasTx, t ? 1 : 0);
          gl.bindVertexArray(pt.vao); gl.drawElementsInstanced(gl.TRIANGLES, pt.n, gl.UNSIGNED_SHORT, 0, e.list.length / 11);
        }
      }
    }
    /* lines */
    gl.useProgram(progL.p); gl.uniformMatrix4fv(progL.u.uVP, false, vp);
    if (S.layers.water && m.river) {   /* the water surface: a flat strip between the banks at the water height */
      const o = riverOutline(m.river, 120), wl = m.river.water;
      if (o) {
        const t = [];
        for (let i = 0; i < o.a.length - 1; i++) {
          const a0 = o.a[i], a1 = o.a[i + 1], b0 = o.b[i], b1 = o.b[i + 1];
          t.push(a0.x, wl, Z(a0.y), a1.x, wl, Z(a1.y), b1.x, wl, Z(b1.y), a0.x, wl, Z(a0.y), b1.x, wl, Z(b1.y), b0.x, wl, Z(b0.y));
        }
        gl.bindBuffer(gl.ARRAY_BUFFER, lineBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(t), gl.DYNAMIC_DRAW);
        gl.uniform4fv(progL.u.uC, [0.24, 0.5, 0.78, 0.62]); gl.bindVertexArray(lineVao); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, t.length / 3); gl.depthMask(true);
      }
      for (const k of ['A', 'B']) { const P = m.river[k]; if (P.length > 1) drawLine(P.flatMap(q => [q.x, Math.max(groundHeight(m, q.x, q.y), wl) + 25, Z(q.y)]), S.tool === 'water' && S.bank === k ? [0.85, 0.95, 1, 1] : [0.55, 0.78, 0.94, 0.9]); }
    }
    if (S.stg && S.layers.areas) for (const a of S.stg.rects) {
      const sel = S.sel && S.sel.type === 'rect' && S.sel.obj === a, col = sel ? [0.84, 0.64, 0.37, 1] : [0.42, 0.65, 0.78, 1];
      drawLine(rectLine(a), col);
      /* 2026-12-20: a small square on each corner (the 3D view had none) - grab one to resize, as on the 2D map */
      const hs = Math.max(60, cam.dist * (sel ? 0.007 : 0.005)), hc = sel ? [1, 0.83, 0.42, 1] : col;
      for (const [cx, cy] of [[a.l, a.t], [a.r, a.t], [a.l, a.b], [a.r, a.b]]) drawLine(rectLine({ l: cx - hs, r: cx + hs, t: cy - hs, b: cy + hs }), hc);
    }
    if (S.psel.size && S.layers.props) for (const q of S.psel) drawLine(ringAt(q.x / CELL, S.m.H - q.y / CELL, 0.9), [1, 0.83, 0.42, 1]);
    if (drag && drag.box) { const [ax, ay] = cellToWorld(...drag.c0), [bx, by] = cellToWorld(...drag.c1); drawLine(rectLine({ l: ax, r: bx, t: ay, b: by }), [1, 0.83, 0.42, 1]); }
    if (mouse3 && mouse3.cx != null && brushTools.has(S.tool)) drawLine(ringAt(mouse3.cx, mouse3.cy, S.brush), [1, 1, 1, 0.9]);
    gl.bindVertexArray(null);
  }
  function clampTarget() {
    const m = S.m; cam.tx = Math.max(0, Math.min(m.W * CELL, cam.tx)); cam.tz = Math.max(0, Math.min(m.H * CELL, cam.tz));
    cam.ty += (groundHeight(m, cam.tx, m.H * CELL - cam.tz) - cam.ty) * 0.25;
  }

  /* ---------- input ---------- */
  const pt = e => { const r = cv.getBoundingClientRect(); return { sx: e.clientX - r.left, sy: e.clientY - r.top }; };
  function toP(e) { const q = pt(e), g = pick(q.sx, q.sy); return g ? { sx: q.sx, sy: q.sy, cx: g.cx, cy: g.cy } : { sx: q.sx, sy: q.sy, cx: -1e6, cy: -1e6 }; }
  cv.addEventListener('contextmenu', e => e.preventDefault());
  cv.addEventListener('pointerdown', e => {
    if (!S.m || !ok) return;
    cv.setPointerCapture(e.pointerId); cv.focus();
    const q = pt(e);
    if (e.button === 2 || (e.button === 0 && e.altKey)) { camDrag = { rot: true, sx: q.sx, sy: q.sy, yaw: cam.yaw, pitch: cam.pitch }; cv.style.cursor = 'grabbing'; return; }
    if (e.button === 1 || S.tool === 'pan') { const g = pick(q.sx, q.sy); camDrag = { pan: true, g }; cv.style.cursor = 'grabbing'; return; }
    const p = toP(e); if (p.cx < -1e5) return;
    toolDown(p, e, hit3);
  });
  cv.addEventListener('pointermove', e => {
    if (!S.m || !ok) return;
    const q = pt(e);
    if (camDrag && camDrag.rot) { cam.yaw = camDrag.yaw - (q.sx - camDrag.sx) * 0.006; cam.pitch = Math.max(0.08, Math.min(1.5, camDrag.pitch + (q.sy - camDrag.sy) * 0.005)); needDraw = true; return; }
    if (camDrag && camDrag.pan) {
      if (camDrag.g) { const g = pick(q.sx, q.sy); if (g) { cam.tx += camDrag.g.x - g.x; cam.tz += camDrag.g.z - g.z; clampTarget(); } }
      needDraw = true; return;
    }
    const p = toP(e); mouse3 = p.cx < -1e5 ? null : p;
    if (mouse3) showPos(p); else $('hudPos').textContent = 'outside the map';
    if (p.cx < -1e5) return;
    toolMove(p);
  });
  const up = () => { if (camDrag) { camDrag = null; cv.style.cursor = 'crosshair'; return; } endPropDrag(); if (drag && drag.sel) { buildToolOpts(); buildTroopList(); } drag = null; endStroke(); };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('pointerleave', () => { mouse3 = null; });
  cv.addEventListener('wheel', e => {
    if (!S.m) return; e.preventDefault();
    const q = pt(e), g = pick(q.sx, q.sy), f = Math.exp(e.deltaY * 0.0015), nd = Math.max(600, Math.min(Math.max(S.m.W, S.m.H) * CELL * 2.5, cam.dist * f));
    if (g && f < 1) { const k = 1 - nd / cam.dist; cam.tx += (g.x - cam.tx) * k; cam.tz += (g.z - cam.tz) * k; clampTarget(); }
    cam.dist = nd; needDraw = true;
  }, { passive: false });
  window.addEventListener('keydown', e => {
    if (!on || e.target.matches('input, select, textarea') || e.ctrlKey || e.metaKey) return;
    const k = e.key.toLowerCase();
    if ((k === 'q' || k === 'e') && S.sel && S.sel.type === 'troop') return;   /* Q / E turn the selected troop */
    if ((k === 'q' || k === 'e') && S.tool === 'selprop' && S.psel.size) return;   /* Q / E turn the selected props */
    if ((k === 'q' || k === 'e') && S.tool === 'prop') { S.facing = (S.facing + (k === 'q' ? 345 : 15)) % 360; buildToolOpts(); e.preventDefault(); return; }   /* Q / E turn the prop to place */
    if (['w', 'a', 's', 'd', 'q', 'e', 'r', 'f', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) { keys.add(k); e.preventDefault(); }
  });
  window.addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
  window.addEventListener('blur', () => keys.clear());

  function set(v) {
    if (v && !init()) return false;
    on = v; S.v3 = v;
    cv.hidden = !v; view.hidden = v;
    if (v) { if (!S.v3fitted || S.v3map !== S.m) { fit(); S.v3fitted = true; S.v3map = S.m; } texW = 0; needOver = true; $('hudZoom').textContent = '3D'; }
    else { redrawAll(); $('hudZoom').textContent = Math.round(S.zoom * 100 / 3) + '%'; }
    return true;
  }
  function focus(x, y, dist, pitch) {
    if (!S.m) return;
    cam.tx = x; cam.tz = Z(y); cam.ty = groundHeight(S.m, x, y);
    if (dist) cam.dist = dist; if (pitch) cam.pitch = pitch; needDraw = true;
  }
  return { set, draw, get on() { return on; }, fit, resetGame, focus, _t: { project: (x, y, z) => project(x, y, z), Z: y => Z(y) } };   /* _t: for the e2e tests */
})();
