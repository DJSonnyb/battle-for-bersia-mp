/* v1.5.1 test 46 - MAP COLOUR LAYERS (USER 2026-12-10, Nokinsu: "a color painter ... overlay color above existing textures",
   "in the game and map editor", "tinting the ground textures but also tinting props and such ... checkboxes ... props,
   vegetation or ground textures", "soft brushes sure, but dont do it if you have to break the tiling system").
   Map Forge's Colour tool paints up to three colour layers into an extra .map chunk ('TINT'); the tiles are untouched.
   The original game skips chunk ids it does not know (Terrain_LoadMap 0x4BCC60, switch default), so such a map still
   loads there, without colours.

   Chunk 'TINT' (id 0x544E4954): u32 version 1, u32 W, u32 H (= the map's cells), u32 flags (bit 0 ground, bit 1 props,
   bit 2 vegetation), then per set bit in that order: u32 n + n bytes RLE of W*H RGB pixels, rows south -> north (the same
   order as chunk 2), pixel = the colour at the cell centre. RLE: control c < 0x80: c+1 literal pixels follow; c >= 0x80:
   one pixel repeated c-0x80+2 times. Value 128 = no change; a channel is multiplied by value/128 (0 .. 1.99).

   How each layer reaches the screen (engine study 2026-12-10, register "Map colour layers"):
   - ground: CStrHFWorld (terrain) is drawn with the vertex shader text at *(0xA52084) (assembled at every terrain load) and
     texture stages 0 (tile) and 1 (unit shadows). For a map with a ground layer the shader text is ours (+ oT2 = world
     x / z scaled to 0..1, from c96 / c97 written per terrain patch next to the game's own c70 / c75) and stage 2 multiplies by
     a colour texture (MODULATE2X; built from the layer, power-of-two, mip-mapped by D3DX). Maps without the layer keep the
     game's own shader text - nothing changes for them.
   - props (K2Prop views: misc, ruins, walls, gates, dam, ...): engine objects (CStrObject) lit by light 0 (fixed function).
     Each frame the prop views place their object (0x87E290); we note object -> colour at its position, and while that
     object draws (CStrObject::ApplyRenderState ... RestoreRenderState) light 0 and the ambient colour are multiplied by it.
     One colour per prop (at its centre).
   - vegetation: grass / thickets are CStrTrembleObjects (same per-object light, the tremble shader takes c94 from light 0);
     trees are instanced (CStrTreeMgr, shader text at *(0xA525E4)): our text multiplies each instance's colour by c100 + i,
     written before each batch: the instance matrices are world x view by then (CStrKernel::TransformAndSortRenderItems),
     so each tree's world position = its matrix translation taken back through the device's view transform. (Nothing may be
     stored in the matrices themselves: a non-zero _14 / _24 / _34 would change the tree's shape in that multiply.)
     One colour per tree / grass clump.
   Nothing here touches game state - pure drawing, so no effect on network sync. */

#define TN_ID 0x544E4954u
#define TN_HN 16384                   /* object -> colour table (props + grass objects) */
#define KD __attribute__((section(".ktext_d")))
static unsigned char *tn_l[3] KD;     /* ground, props, vegetation: W*H*3 or 0 */
static i32 tn_w KD, tn_h KD;
static void *tn_tex KD;               /* IDirect3DTexture9 of the ground layer */
static i32 tn_dirty KD;               /* ground texture to (re)build in the drawing code */
static i32 tn_on KD;                  /* stage 2 set for this terrain draw */
static u32 tn_s3 KD;                  /* stage 3 colour op saved while ours is on */
static u32 tn_sm[5] KD;               /* sampler 2 states saved: address U, V, mag, min, mip */
static void **tn_hk KD;               /* hash keys (engine objects) */
static u32 *tn_hv KD, *tn_hs KD;      /* colour, kernel frame it was noted in */
static i32 tn_act KD;                 /* light 0 / ambient changed for the object being drawn */
static u32 tn_amb KD;
static u32 tn_lsv[26] KD;             /* D3DLIGHT9 saved */
static char *tn_hf_orig KD, *tn_tr_orig KD;
static i32 tn_vs[2] KD;               /* our shader texts: 0 not tried, 1 assembled, 2 refused (then never used) */

#define TN_KERN (*(char **)0xA85E38)
#define TN_DEV (*(char **)(TN_KERN + 0x44D0))          /* C3DDevice (cached state wrappers) */
#define TN_NEW(n) (((void *(*)(u32))0x8D664F)(n))
#define TN_FREE(p) (((void (*)(void *))0x8D6658)(p))

/* the shader texts: the game's own with one addition each (same instruction forms as the originals) */
static char tn_hfvs[] KD =
    "\tvs_2_0\n\n\tdcl_position v0\n\tdcl_normal v1\n\tdcl_texcoord v2\n\n"
    "\tm4x4 r1, v0, c88\n\tmov oPos, r1\n\tmov oT0, v2\n\tdp4 oT1.x, v0, c75\n\tdp4 oT1.y, v0, c76\n"
    "\tdp4 oT2.x, v0, c96\n\tdp4 oT2.y, v0, c97\n"
    "\tadd r2.x, -r1.z, c87.x\n\tmul oFog, r2.x, c87.y\n\tm3x3 r4.xyz, v1, c70\n\tdp3 r10.x, r4, c95\n"
    "\tmax r10.x, r10.x, c92.y\n\tmov r3, c93\n\tmad oD0, r10.x, c94, r3\n";
static char tn_trvs[] KD =
    "\n    vs_2_0\n\n\tdcl_position v0\n\tdcl_normal v1\n\tdcl_texcoord v2\n\tdcl_blendindices v3\n\n"
    "    mova a0.x, v3.x\n    m4x3 r5.xyz, v0, c0[a0.x]\n    mov r5.w, c92.x\n    m4x4 oPos, r5, c88\n"
    "    m3x3 r4.xyz, v1, c0[a0.x]\n    dp3 r10.x, r4, c95\n    max r10.x, r10.x, c92.y\n    mov r3, c93\n"
    "    mad r7, r10.x, c94, r3\n    mova a0.x, v3.y\n    mov oFog, c60[a0.x].x\n    mul oD0, r7, c100[a0.x]\n"
    "    mov oT0.xy, v2\n";

static inline u32 tn_rd(const unsigned char *p) { return p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24; }

/* RLE -> W*H*3 bytes; 0 if anything is off */
KTEXT static unsigned char *tn_unrle(const unsigned char *s, u32 n, u32 px)
{
    unsigned char *d = TN_NEW(px * 3);
    if (!d) return 0;
    u32 i = 0, o = 0;
    while (o < px) {
        if (i >= n) break;
        u32 c = s[i++];
        if (c < 0x80) {
            u32 k = c + 1;
            if (o + k > px || i + 3 * k > n) break;
            for (u32 j = 0; j < 3 * k; j++) d[3 * o + j] = s[i + j];
            i += 3 * k; o += k;
        } else {
            u32 k = c - 0x80 + 2;
            if (o + k > px || i + 3 > n) break;
            for (u32 j = 0; j < k; j++) { d[3 * (o + j)] = s[i]; d[3 * (o + j) + 1] = s[i + 1]; d[3 * (o + j) + 2] = s[i + 2]; }
            i += 3; o += k;
        }
    }
    if (o != px || i != n) { TN_FREE(d); return 0; }
    return d;
}

static void ls_log(const char *fmt, int a, int b, int c, int d);

/* map file in memory (the loader's stream) -> layers; called before the game parses it */
KTEXT static void tn_load(const unsigned char *b, u32 n)
{
    for (int k = 0; k < 3; k++) if (tn_l[k]) { TN_FREE(tn_l[k]); tn_l[k] = 0; }
    tn_w = tn_h = 0; tn_dirty = 1;
    if (tn_hk) for (int i = 0; i < TN_HN; i++) tn_hk[i] = 0;
    if (!b || n < 16 || tn_rd(b) != 0x6d) return;
    u32 N = tn_rd(b + 4);
    if (N < 1 || N > 16 || 8 + 8 * N > n) return;
    u32 o0 = 0, ot = 0, et = n; int h0 = 0, ht = 0;
    for (u32 i = 0; i < N; i++) {
        u32 id = tn_rd(b + 8 + 8 * i), off = tn_rd(b + 12 + 8 * i);
        if (id == 0) { o0 = off; h0 = 1; }
        if (id == TN_ID) { ot = off; ht = 1; }
    }
    if (!h0 || !ht || o0 + 264 > n || ot + 16 > n) return;
    for (u32 i = 0; i < N; i++) { u32 off = tn_rd(b + 12 + 8 * i); if (off > ot && off < et) et = off; }
    u32 W = tn_rd(b + o0 + 256), H = tn_rd(b + o0 + 260);
    const unsigned char *c = b + ot;
    u32 len = et - ot;
    if (tn_rd(c) != 1 || tn_rd(c + 4) != W || tn_rd(c + 8) != H || W < 8 || H < 8 || W > 1024 || H > 1024) {
        ls_log("map colours: chunk not used (version %d, %d x %d for a %d-cell map)", (int)tn_rd(c), (int)tn_rd(c + 4), (int)tn_rd(c + 8), (int)W);
        return;
    }
    u32 fl = tn_rd(c + 12), p = 16;
    for (int k = 0; k < 3; k++) {
        if (!(fl >> k & 1)) continue;
        if (p + 4 > len) break;
        u32 m = tn_rd(c + p); p += 4;
        if (m > len - p) break;
        tn_l[k] = tn_unrle(c + p, m, W * H);
        if (!tn_l[k]) break;
        p += m;
    }
    if ((tn_l[0] != 0) + (tn_l[1] != 0) + (tn_l[2] != 0) != (int)((fl & 1) + (fl >> 1 & 1) + (fl >> 2 & 1))) {
        for (int k = 0; k < 3; k++) if (tn_l[k]) { TN_FREE(tn_l[k]); tn_l[k] = 0; }
        ls_log("map colours: chunk damaged - not used", 0, 0, 0, 0);
        return;
    }
    tn_w = W; tn_h = H;
    ls_log("map colours: %d x %d cells, layers ground / props / vegetation = %03d", (int)W, (int)H,
           100 * (tn_l[0] != 0) + 10 * (tn_l[1] != 0) + (tn_l[2] != 0), 0);
}

/* colour at world (x, y) in layer k: bilinear between cell centres; 0x808080 = none */
KTEXT static u32 tn_at(int k, float x, float y)
{
    const unsigned char *L = tn_l[k];
    if (!L || tn_w <= 0) return 0x808080;
    float fx = x * (1.0f / 125.0f) - 0.5f, fy = y * (1.0f / 125.0f) - 0.5f;
    if (!(fx > 0.0f)) fx = 0.0f; if (!(fy > 0.0f)) fy = 0.0f;
    if (fx > (float)(tn_w - 1)) fx = (float)(tn_w - 1);
    if (fy > (float)(tn_h - 1)) fy = (float)(tn_h - 1);
    i32 c0 = (i32)fx, r0 = (i32)fy;
    i32 c1 = c0 + 1 < tn_w ? c0 + 1 : c0, r1 = r0 + 1 < tn_h ? r0 + 1 : r0;
    float u = fx - (float)c0, v = fy - (float)r0;
    u32 out = 0;
    for (int ch = 0; ch < 3; ch++) {
        float a = L[3 * (r0 * tn_w + c0) + ch], bq = L[3 * (r0 * tn_w + c1) + ch];
        float cq = L[3 * (r1 * tn_w + c0) + ch], d = L[3 * (r1 * tn_w + c1) + ch];
        float t = (a + (bq - a) * u) + ((cq + (d - cq) * u) - (a + (bq - a) * u)) * v + 0.5f;
        i32 q = (i32)t; if (q < 0) q = 0; if (q > 255) q = 255;
        out |= (u32)q << (16 - 8 * ch);
    }
    return out;
}

/* Self-check, once per game: the game's own D3DXAssembleShader (import 0x988540, the call the terrain / tree code makes
   with these texts) must accept our text, or it is never used - a map with colours then loads without them on that layer
   instead of failing to draw. The assembler's message goes to the netlog. */
KTEXT static int tn_vsok(int i, const char *txt)
{
    if (!tn_vs[i]) {
        u32 n = 0; while (txt[n]) n++;
        void *sh = 0, *er = 0;
        u32 hr = ((u32 (__attribute__((stdcall)) *)(const char *, u32, void *, void *, u32, void **, void **))*(void **)0x988540)(txt, n, 0, 0, 1, &sh, &er);
        tn_vs[i] = hr == 0 && sh ? 1 : 2;
        if (tn_vs[i] == 2) {
            const char *msg = er ? ((const char *(__attribute__((stdcall)) *)(void *))VF(er, 3))(er) : 0;
            char m[160]; u32 k = 0;                 /* the netlog line is built in 256 bytes: keep the message short */
            if (msg) while (k < sizeof m - 1 && msg[k] && msg[k] != '\r' && msg[k] != '\n') { m[k] = msg[k]; k++; }
            m[k] = 0;
            ls_log("map colours: %s shader refused (%08x): %s", (int)(i ? "tree" : "ground"), (int)hr, (int)m, 0);
        }
        if (sh) ((u32 (__attribute__((stdcall)) *)(void *))VF(sh, 2))(sh);
        if (er) ((u32 (__attribute__((stdcall)) *)(void *))VF(er, 2))(er);
    }
    return tn_vs[i] == 1;
}

/* ---- map load: both loader call sites (0x5982C9 battle, 0x5A57EB) of Terrain_LoadMap 0x4BCC60 (thiscall, 2 args) ---- */
KTEXT TC unsigned char tn_loadmap(void *land, char *stream, int a2)
{
    if (!tn_hf_orig) { tn_hf_orig = *(char **)0xA52084; tn_tr_orig = *(char **)0xA525E4; }
    tn_load(stream ? *(const unsigned char **)(stream + 4) : 0, stream ? *(u32 *)(stream + 0xC) : 0);
    /* the terrain shader is assembled at this load: ours only when there is a ground layer; trees likewise */
    *(const char **)0xA52084 = tn_l[0] && tn_vsok(0, tn_hfvs) ? tn_hfvs : tn_hf_orig;
    *(const char **)0xA525E4 = tn_l[2] && tn_vsok(1, tn_trvs) ? tn_trvs : tn_tr_orig;
    return ((unsigned char (TC *)(void *, char *, int))0x4BCC60)(land, stream, a2);
}

/* ---- ground ---- */
KTEXT static void tn_mktex(void)
{
    tn_dirty = 0;
    if (tn_tex) { ((u32 (__attribute__((stdcall)) *)(void *))VF(tn_tex, 2))(tn_tex); tn_tex = 0; }
    if (!tn_l[0]) return;
    u32 tw = 8, th = 8;
    while (tw < (u32)tn_w) tw <<= 1;
    while (th < (u32)tn_h) th <<= 1;
    u32 sz = 128 + tw * th * 4;
    unsigned char *d = TN_NEW(sz);
    if (!d) return;
    u32 *h = (u32 *)d;
    for (int i = 0; i < 32; i++) h[i] = 0;
    h[0] = 0x20534444; h[1] = 124; h[2] = 0x100F; h[3] = th; h[4] = tw; h[5] = tw * 4;
    h[19] = 32; h[20] = 0x40; h[22] = 32; h[23] = 0xFF0000; h[24] = 0xFF00; h[25] = 0xFF; h[27] = 0x1000;
    u32 *px = (u32 *)(d + 128);
    /* texel centre -> world point -> the same bilinear colour the props use */
    for (u32 j = 0; j < th; j++)
        for (u32 i = 0; i < tw; i++)
            px[j * tw + i] = 0xFF000000u | tn_at(0, ((float)i + 0.5f) * (float)tn_w * 125.0f / (float)tw,
                                                  ((float)j + 0.5f) * (float)tn_h * 125.0f / (float)th);
    char *dev = TN_DEV;
    tn_tex = ((void *(TC *)(void *, void *, u32, u32, u32, u32))0x875460)(dev, d, sz, 0, 0, 1);
    TN_FREE(d);
    ls_log("map colours: ground texture %d x %d %s", (int)tw, (int)th, (int)(tn_tex ? "made" : "FAILED"), 0);
}

#define TN_TSS(s, t, v) ((void (TC *)(void *, u32, u32, u32))0x8772D0)(dev, s, t, v)
#define TN_SS(s, t, v) ((void (TC *)(void *, u32, u32, u32))0x877130)(dev, s, t, v)
/* call site 0x8A12E6: CStrHFWorld::SetupShadowTextureStage 0x8A1900 (thiscall, the raw device) - then stage 2 = colour */
KTEXT TC void tn_stage_on(void *hf, void **d3d)
{
    ((void (TC *)(void *, void *))0x8A1900)(hf, d3d);
    tn_on = 0;
    if (tn_dirty) tn_mktex();
    if (!tn_tex || !tn_l[0] || *(const char **)0xA52084 != tn_hfvs) return;
    char *dev = TN_DEV;
    u32 (__attribute__((stdcall)) *gss)(void *, u32, u32, u32 *) = (u32 (__attribute__((stdcall)) *)(void *, u32, u32, u32 *))VF(d3d, 0x110 / 4);
    u32 (__attribute__((stdcall)) *gts)(void *, u32, u32, u32 *) = (u32 (__attribute__((stdcall)) *)(void *, u32, u32, u32 *))VF(d3d, 0x108 / 4);
    for (int i = 0; i < 5; i++) tn_sm[i] = 0;
    gss(d3d, 2, 1, &tn_sm[0]); gss(d3d, 2, 2, &tn_sm[1]); gss(d3d, 2, 5, &tn_sm[2]); gss(d3d, 2, 6, &tn_sm[3]); gss(d3d, 2, 7, &tn_sm[4]);
    tn_s3 = 1; gts(d3d, 3, 1, &tn_s3);
    ((u32 (TC *)(void *, u32, void *))0x877210)(dev, 2, tn_tex);
    TN_TSS(2, 1, 5);        /* COLOROP MODULATE2X */
    TN_TSS(2, 2, 2);        /* COLORARG1 TEXTURE */
    TN_TSS(2, 3, 1);        /* COLORARG2 CURRENT */
    TN_TSS(2, 4, 2);        /* ALPHAOP SELECTARG1 */
    TN_TSS(2, 5, 1);        /* ALPHAARG1 CURRENT */
    TN_TSS(2, 0xB, 2);      /* TEXCOORDINDEX 2 (oT2) */
    TN_TSS(3, 1, 1);        /* stage 3 off while ours is on */
    TN_SS(2, 1, 3); TN_SS(2, 2, 3); TN_SS(2, 5, 2); TN_SS(2, 6, 2); TN_SS(2, 7, 2);   /* clamp, linear, linear mips */
    tn_on = 1;
}
/* call site 0x8A13E4: CStrHFWorld::SetShaderTransformConstants 0x8A15E0 (thiscall, raw device, patch world matrix):
   c96 / c97 = world x / z of the vertex, scaled to the colour texture (0..1 across the map) */
KTEXT TC void tn_patch(void *hf, void **d3d, float *m)
{
    ((void (TC *)(void *, void *, float *))0x8A15E0)(hf, d3d, m);
    if (!tn_on) return;
    float sx = 1.0f / ((float)tn_w * 125.0f), sy = 1.0f / ((float)tn_h * 125.0f);
    float c[8] = { m[0] * sx, m[4] * sx, m[8] * sx, m[12] * sx, m[2] * sy, m[6] * sy, m[10] * sy, m[14] * sy };
    ((u32 (__attribute__((stdcall)) *)(void *, u32, const float *, u32))VF(d3d, 0x178 / 4))(d3d, 96, c, 2);
}
/* call site 0x8A1489: C3DDevice::SetTextureStageState(1, 1, 1) after the patches - then stage 2 back as it was */
KTEXT TC void tn_stage_off(char *dev, u32 s, u32 t, u32 v)
{
    ((void (TC *)(void *, u32, u32, u32))0x8772D0)(dev, s, t, v);
    if (!tn_on) return;
    tn_on = 0;
    TN_TSS(2, 1, 1); TN_TSS(2, 4, 1); TN_TSS(2, 0xB, 2);
    TN_TSS(3, 1, tn_s3);
    ((u32 (TC *)(void *, u32, void *))0x877210)(dev, 2, 0);
    TN_SS(2, 1, tn_sm[0]); TN_SS(2, 2, tn_sm[1]); TN_SS(2, 5, tn_sm[2]); TN_SS(2, 6, tn_sm[3]); TN_SS(2, 7, tn_sm[4]);
}

/* ---- props and grass: object -> colour, while it draws light 0 and the ambient colour are scaled ---- */
KTEXT static u32 tn_hash(void *o) { return (((u32)o >> 3) * 2654435761u) >> 18; }   /* 14 bits */
KTEXT static void tn_note(char *obj, int k)
{
    if (!obj || !tn_l[k]) return;
    if (!tn_hk) {
        tn_hk = TN_NEW(TN_HN * 12);
        if (!tn_hk) return;
        tn_hv = (u32 *)(tn_hk + TN_HN); tn_hs = tn_hv + TN_HN;
        for (int i = 0; i < TN_HN; i++) tn_hk[i] = 0;
    }
    u32 f = *(u32 *)(TN_KERN + 4), h = tn_hash(obj), best = h, bage = 0;
    for (u32 i = 0; i < 32; i++) {
        u32 s = (h + i) & (TN_HN - 1);
        if (tn_hk[s] == obj || !tn_hk[s]) { best = s; break; }
        if (f - tn_hs[s] > bage) { bage = f - tn_hs[s]; best = s; }
    }
    tn_hk[best] = obj;
    tn_hv[best] = tn_at(k, *(float *)(obj + 0x34), *(float *)(obj + 0x3C));   /* object matrix translation x / z */
    tn_hs[best] = f;
}
KTEXT static u32 tn_find(char *obj)
{
    if (!tn_hk) return 0;
    u32 f = *(u32 *)(TN_KERN + 4), h = tn_hash(obj);
    for (u32 i = 0; i < 32; i++) {
        u32 s = (h + i) & (TN_HN - 1);
        if (tn_hk[s] == obj) return f - tn_hs[s] <= 2 ? tn_hv[s] : 0;
        if (!tn_hk[s]) return 0;
    }
    return 0;
}
/* prop views: 0x84EC37 0x84EEF2 0x84EFB7 0x84F13E 0x84F8AE 0x84F8E1 0x85258E 0x8528DD 0x86A067 0x86A0A0 0x86A0DE;
   grass view: 0x8612E9 - all SceneRenderer_SetObjectTransformAndEnable 0x87E290 (thiscall kernel, handle, matrix) */
KTEXT TC void tn_xf_p(char *k, i32 h, float *m)
{
    ((void (TC *)(void *, i32, float *))0x87E290)(k, h, m);
    if (tn_l[1] && h >= 0) tn_note((*(char ***)(k + 0x13268))[h], 1);
}
KTEXT TC void tn_xf_v(char *k, i32 h, float *m)
{
    ((void (TC *)(void *, i32, float *))0x87E290)(k, h, m);
    if (tn_l[2] && h >= 0) tn_note((*(char ***)(k + 0x13268))[h], 2);
}
KTEXT static void tn_unlight(char *dev)
{
    tn_act = 0;
    ((void (TC *)(void *, u32, void *))0x876D10)(dev, 0, tn_lsv);
    ((void (TC *)(void *, u32, u32))0x876F30)(dev, 0x8B, tn_amb);
}
/* CStrObject::ApplyRenderState 0x898260 (thiscall object, C3DDevice): 0x897B51 0x897DC4 0x89ABF3 0x89AD24 0x8A20DC */
KTEXT TC void tn_ars(char *obj, char *dev)
{
    if (tn_act) tn_unlight(dev);
    ((void (TC *)(void *, void *))0x898260)(obj, dev);
    u32 t = tn_find(obj);
    if (!t || t == 0x808080) return;
    float f[3] = { (float)(t >> 16 & 255) * (1.0f / 128.0f), (float)(t >> 8 & 255) * (1.0f / 128.0f), (float)(t & 255) * (1.0f / 128.0f) };
    float L[26];
    ((void (TC *)(void *, u32, void *))0x875F90)(dev, 0, tn_lsv);
    for (int i = 0; i < 26; i++) ((u32 *)L)[i] = tn_lsv[i];
    for (int c = 0; c < 3; c++) { L[1 + c] *= f[c]; L[5 + c] *= f[c]; L[9 + c] *= f[c]; }   /* diffuse, specular, ambient */
    tn_amb = 0;
    ((void (TC *)(void *, u32, u32 *))0x875FB0)(dev, 0x8B, &tn_amb);
    u32 a = tn_amb & 0xFF000000u;
    for (int c = 0; c < 3; c++) {
        float v = (float)(tn_amb >> (16 - 8 * c) & 255) * f[c] + 0.5f;
        a |= (u32)(v > 255.0f ? 255 : (i32)v) << (16 - 8 * c);
    }
    ((void (TC *)(void *, u32, void *))0x876D10)(dev, 0, L);
    ((void (TC *)(void *, u32, u32))0x876F30)(dev, 0x8B, a);
    tn_act = 1;
}
/* CStrObject::RestoreRenderState 0x897A80: 0x897C93 0x897FBC 0x89AC92 0x89AE03 - ours first (the game's own puts back
   the light it saved before an object light preset, if any) */
KTEXT TC void tn_rrs(char *obj, char *dev)
{
    if (tn_act) tn_unlight(dev);
    ((void (TC *)(void *, void *))0x897A80)(obj, dev);
}
/* 0x8A2088: CStrTrembleObject::Render -> StrMeshInstance_Render 0x8A20A0, which never restores */
KTEXT TC void tn_trem(char *obj, char *dev)
{
    ((void (TC *)(void *, void *))0x8A20A0)(obj, dev);
    if (tn_act) tn_unlight(dev);
}

/* ---- trees ---- */
KTEXT static void tn_tree_c(char *mg, i32 n)
{
    float c[4 * 40], V[16];
    if (n > 40) n = 40;
    if (n <= 0 || !*(char **)(mg + 0x28)) return;
    void **d3d = *(void ***)(TN_DEV + 8);
    u32 (__attribute__((stdcall)) *vsc)(void *, u32, const float *, u32) = (u32 (__attribute__((stdcall)) *)(void *, u32, const float *, u32))VF(d3d, 0x178 / 4);
    for (i32 i = 0; i < 4 * n; i++) c[i] = 1.0f;
    if (tn_l[2]) {
        /* view-space position -> world: p = (q - T) * inverse(R), R = the view's 3x3 part (general inverse, no assumption) */
        ((u32 (__attribute__((stdcall)) *)(void *, u32, float *))VF(d3d, 0xB4 / 4))(d3d, 2, V);
        float a = V[0], b = V[1], cc = V[2], d = V[4], e = V[5], f = V[6], g = V[8], h = V[9], k = V[10];
        float A = e * k - f * h, B = -(d * k - f * g), C = d * h - e * g, det = a * A + b * B + cc * C;
        if (det != 0.0f) {
            float id = 1.0f / det;
            float I[9] = { A * id, -(b * k - cc * h) * id, (b * f - cc * e) * id,
                           B * id, (a * k - cc * g) * id, -(a * f - cc * d) * id,
                           C * id, -(a * h - b * g) * id, (a * e - b * d) * id };
            for (i32 i = 0; i < n; i++) {
                float *m = (*(float ***)(mg + 0x28))[i];
                if (!m) continue;
                float qx = m[12] - V[12], qy = m[13] - V[13], qz = m[14] - V[14];
                float wx = qx * I[0] + qy * I[3] + qz * I[6], wz = qx * I[2] + qy * I[5] + qz * I[8];
                u32 t = tn_at(2, wx, wz);
                c[4 * i] = (float)(t >> 16 & 255) * (1.0f / 128.0f);
                c[4 * i + 1] = (float)(t >> 8 & 255) * (1.0f / 128.0f);
                c[4 * i + 2] = (float)(t & 255) * (1.0f / 128.0f);
            }
        }
    }
    vsc(d3d, 100, c, (u32)n);
}
/* BatchMesh_RenderInstances 0x8B3130: jmp 0x8B2810, calls 0x87E4F5 0x87FABD; ..Fast 0x8B35F0: calls 0x87E4EE 0x87FAB6 */
KTEXT TC void tn_tree_b(char *mg, i32 n)
{
    tn_tree_c(mg, n);
    ((void (TC *)(void *, i32))0x8B3130)(mg, n);
}
KTEXT TC void tn_tree_f(char *mg, i32 n)
{
    tn_tree_c(mg, n);
    ((void (TC *)(void *, i32))0x8B35F0)(mg, n);
}
