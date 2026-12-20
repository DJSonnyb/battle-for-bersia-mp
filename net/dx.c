/* v1.5.1 test 39 (USER 2026-12-07: "start as you recommended" - netcode reliability sweep; Beedle co-op Lucretia 2 and 3 desyncs,
   P2 = Ogre hero). Included at the end of net.c.

   1. Skeleton reads in online battles. The renderer works out a unit's skeleton (bone matrices) only when it DRAWS that unit -
      units outside the camera, or past the detail limit, are skipped - and the bone matrices live in the model's SHARED skeleton,
      so they hold whatever unit of that model was drawn last on this PC. Battle code reads them anyway: the Ogre hero puts a
      grabbed unit at his hand bone and throws it from there (K2PlayerOgreView::OnMessage 0x84D830 -> K2Unit::SetPosition3D),
      Bone Dragons / leaders / Lucretia / Morene take shot and effect positions from bones, siege crews their seats. So the same
      grab gave a different spot on the PC that saw it and the PC that did not (Lucretia 2: the catapult crew the Ogre held).
      Now, in online battles, UnitAnim_GetBoneLocalMatrix (0x828B90) and UnitAnim_GetBoneWorldPosition (0x828BF0) first work out
      THIS unit's skeleton from the battle's own animation state (anim, frame and blend kept by the unit, the values the game
      sends to the renderer every turn) - the same on every PC, whatever each one draws. Single player: unchanged.
   2. Same maths on every processor in online battles. d3dx9_43 picks its code by processor (TEST46 found Vec3Normalize gave
      Intel and AMD a different last digit). The skeleton, turning, grabbing and launch-point maths it does for battle code -
      MatrixMultiply, MatrixTransformation (rotation + translation form), QuaternionSlerp, Vec3TransformCoord,
      Vec3TransformNormal, MatrixRotationY - now run here in online battles: plain x87 double arithmetic (exactly rounded
      + - * / and square root), sine / cosine / arc-tangent from series. Outside online battles the DLL is called as before.
   3. Netlog: processor maker / model and whether the game runs under Wine / Proton, at battle load.
   4. Diagnostic (records only): the test 38 per-call-site position hashes now also cover K2Unit::SetPosition3D (0x5862F0)
      and K2Unit::SetDirection2D (0x586570). */

#define DXS __attribute__((stdcall))
/* Drawing (CGame::RenderStageFrame 0x69C570) only draws - it moves nothing in the battle - so while it runs the DLL's own
   (faster) maths is used and no skeleton is re-worked; rd_in is set around it. */
i32 rd_in __attribute__((section(".ktext_d")));   /* global: used from asm */
static int dxd(void) { return !rd_in && (ls_on || (net_nplayers >= 2 && ls_is_net())); }
KTEXT __attribute__((naked)) void rd_hook(void)                 /* entry of 0x69C570 (55 8b ec 83 ec 08), thiscall, no stack args, plain ret */
{
    __asm__("incl rd_in\n\tcall 1f\n\tdecl rd_in\n\tret\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $8, %esp\n\tpushl $0x69C576\n\tret");
}

/* ---------- deterministic elementary functions (x87, double precision, + - * / and fsqrt only) ---------- */
KTEXT static double dsqrt(double x) { double r; __asm__("fsqrt" : "=t"(r) : "0"(x)); return r; }
KTEXT static void dsincos(double x, double *s, double *c)
{
    double q = x * 0.63661977236758134308;                       /* 2/pi */
    int n = (int)(q >= 0 ? q + 0.5 : q - 0.5);
    double r = (x - n * 1.57079632673412561417e+00) - n * 6.07710050650619224932e-11;   /* Cody-Waite pi/2 */
    double r2 = r * r;
    double sn = r * (1.0 + r2 * (-1.0 / 6 + r2 * (1.0 / 120 + r2 * (-1.0 / 5040 + r2 * (1.0 / 362880 + r2 * (-1.0 / 39916800
              + r2 * (1.0 / 6227020800.0 + r2 * (-1.0 / 1307674368000.0 + r2 * (1.0 / 355687428096000.0)))))))));
    double cs = 1.0 + r2 * (-0.5 + r2 * (1.0 / 24 + r2 * (-1.0 / 720 + r2 * (1.0 / 40320 + r2 * (-1.0 / 3628800
              + r2 * (1.0 / 479001600 + r2 * (-1.0 / 87178291200.0 + r2 * (1.0 / 20922789888000.0 + r2 * (-1.0 / 6402373705728000.0)))))))));
    switch (n & 3) {
    case 0: *s = sn; *c = cs; break;
    case 1: *s = cs; *c = -sn; break;
    case 2: *s = -sn; *c = -cs; break;
    default: *s = -cs; *c = sn; break;
    }
}
KTEXT static double datan(double z)                              /* z >= 0 */
{
    int inv = 0;
    if (z > 1.0) { z = 1.0 / z; inv = 1; }
    z = z / (1.0 + dsqrt(1.0 + z * z));                           /* atan(z) = 2 atan(z / (1 + sqrt(1 + z^2))) */
    z = z / (1.0 + dsqrt(1.0 + z * z));                           /* twice: |z| <= tan(pi/16) */
    double z2 = z * z, t = 0, k;
    for (int i = 27; i >= 1; i -= 2) { k = (double)i; t = 1.0 / k - z2 * t; }   /* z - z^3/3 + z^5/5 ... (to z^27) */
    double a = 4.0 * z * t;
    return inv ? 1.57079632679489661923 - a : a;
}
KTEXT static double dacos(double x)
{
    if (x >= 1.0) return 0.0;
    if (x <= -1.0) return 3.14159265358979323846;
    return 2.0 * datan(dsqrt((1.0 - x) / (1.0 + x)));
}

/* ---------- D3DX replacements (thunks 0x871EF0 / 0x871F38 / 0x9560A7 / 0x871EEA / 0x871F32 / 0x871F08) ---------- */
typedef float *(DXS *dx_f3)(float *, const float *, const float *);
typedef float *(DXS *dx_fry)(float *, float);
typedef float *(DXS *dx_fsl)(float *, const float *, const float *, float);
typedef union { float f; u32 u; } dx_fu;
KTEXT static u32 fbits_(float f) { dx_fu x; x.f = f; return x.u; }
KTEXT DXS float *dx_mm(float *o, const float *a, const float *b)                 /* D3DXMatrixMultiply: o = a * b */
{
    if (!dxd()) return (*(dx_f3 *)0x988524)(o, a, b);
    float t[16];
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++)
            t[i * 4 + j] = (float)((double)a[i * 4] * b[j] + (double)a[i * 4 + 1] * b[4 + j] + (double)a[i * 4 + 2] * b[8 + j] + (double)a[i * 4 + 3] * b[12 + j]);
    for (int i = 0; i < 16; i++) o[i] = t[i];
    return o;
}
KTEXT DXS float *dx_tc(float *o, const float *v, const float *m)                 /* D3DXVec3TransformCoord */
{
    if (!dxd()) return (*(dx_f3 *)0x988528)(o, v, m);
    double x = v[0], y = v[1], z = v[2];
    double w = x * m[3] + y * m[7] + z * m[11] + m[15];
    double ox = (x * m[0] + y * m[4] + z * m[8] + m[12]) / w;
    double oy = (x * m[1] + y * m[5] + z * m[9] + m[13]) / w;
    double oz = (x * m[2] + y * m[6] + z * m[10] + m[14]) / w;
    o[0] = (float)ox; o[1] = (float)oy; o[2] = (float)oz;
    return o;
}
KTEXT DXS float *dx_tn(float *o, const float *v, const float *m)                 /* D3DXVec3TransformNormal */
{
    if (!dxd()) return (*(dx_f3 *)0x9884F8)(o, v, m);
    double x = v[0], y = v[1], z = v[2];
    double ox = x * m[0] + y * m[4] + z * m[8];
    double oy = x * m[1] + y * m[5] + z * m[9];
    double oz = x * m[2] + y * m[6] + z * m[10];
    o[0] = (float)ox; o[1] = (float)oy; o[2] = (float)oz;
    return o;
}
KTEXT static void dx_ident(float *o) { for (int i = 0; i < 16; i++) o[i] = (i % 5) == 0 ? 1.0f : 0.0f; }
KTEXT DXS float *dx_ry(float *o, float a)                                         /* D3DXMatrixRotationY */
{
    if (!dxd()) return (*(dx_fry *)0x988514)(o, a);
    double s, c; dsincos(a, &s, &c);
    dx_ident(o);
    o[0] = (float)c; o[2] = (float)-s; o[8] = (float)s; o[10] = (float)c;
    return o;
}
typedef float *(DXS *dx_tf_t)(float *, const float *, const float *, const float *, const float *, const float *, const float *);
KTEXT DXS float *dx_tf(float *o, const float *scen, const float *srot, const float *sc, const float *rcen, const float *q, const float *tr)
{                                                                                  /* D3DXMatrixTransformation */
    if (!dxd() || scen || srot || sc || rcen) return (*(dx_tf_t *)0x9884F4)(o, scen, srot, sc, rcen, q, tr);
    dx_ident(o);
    if (q) {                                                                       /* = D3DXMatrixRotationQuaternion(q) */
        double x = q[0], y = q[1], z = q[2], w = q[3];
        o[0] = (float)(1.0 - 2.0 * (y * y + z * z)); o[1] = (float)(2.0 * (x * y + z * w)); o[2] = (float)(2.0 * (x * z - y * w));
        o[4] = (float)(2.0 * (x * y - z * w)); o[5] = (float)(1.0 - 2.0 * (x * x + z * z)); o[6] = (float)(2.0 * (y * z + x * w));
        o[8] = (float)(2.0 * (x * z + y * w)); o[9] = (float)(2.0 * (y * z - x * w)); o[10] = (float)(1.0 - 2.0 * (x * x + y * y));
    }
    if (tr) { o[12] = tr[0]; o[13] = tr[1]; o[14] = tr[2]; }
    return o;
}
KTEXT DXS float *dx_sl(float *o, const float *q1, const float *q2, float tf)     /* D3DXQuaternionSlerp */
{
    if (!dxd()) return (*(dx_fsl *)0x9884AC)(o, q1, q2, tf);
    double t = tf, u = 1.0 - t;
    double d = (double)q1[0] * q2[0] + (double)q1[1] * q2[1] + (double)q1[2] * q2[2] + (double)q1[3] * q2[3];
    if (d < 0) { t = -t; d = -d; }                                                  /* the shorter way round */
    if (1.0 - d > 0.001) {
        double th = dacos(d), s0, c0, s1, s2;
        dsincos(th, &s0, &c0); dsincos(th * u, &s1, &c0); dsincos(th * t, &s2, &c0);
        u = s1 / s0; t = s2 / s0;
    }
    double r0 = u * q1[0] + t * q2[0], r1 = u * q1[1] + t * q2[1], r2 = u * q1[2] + t * q2[2], r3 = u * q1[3] + t * q2[3];
    o[0] = (float)r0; o[1] = (float)r1; o[2] = (float)r2; o[3] = (float)r3;
    return o;
}

/* ---------- 1. skeleton of THIS unit from the battle's animation state, before battle code reads a bone ---------- */
static struct { char *u, *sk; i32 anim, bsrc, turn; u32 tb, btb, wb, rgen; } bn_c __attribute__((section(".ktext_d")));
static u32 bn_n __attribute__((section(".ktext_d"))), bn_hit __attribute__((section(".ktext_d")));
KTEXT void bone_eval(char *u)                                     /* u = the unit's animation controller (ECX of 0x828B90 / 0x828BF0) */
{
    if (!u || !dxd() || *(char *)(u + 0x46)) return;              /* +0x46: replaced by a still model - the game uses no bones */
    i32 h = *(i32 *)(u + 0x54);
    char *kern = *(char **)0xA85E38;
    if (!kern || h < 0 || h >= *(i32 *)(kern + 0x13264)) return;
    char *obj = (*(char ***)(kern + 0x13268))[h];
    if (!obj) return;
    u32 vt = *(u32 *)obj;
    if (vt != 0x9B46F4 && vt != 0x9B4794) return;                 /* CStrAniObject / CStrCustomFogAniObject only */
    char *sk = *(char **)(obj + 0x7C);
    if (!sk || !*(i32 **)(sk + 0x14)) return;
    i32 anim = *(i32 *)(u + 0x68), bsrc = *(i32 *)(u + 0x80);
    if (anim < 0 || (*(i32 **)(sk + 0x14))[anim] <= 0) return;
    float tm = *(float *)(u + 0x74), bt = 0, w = 0;
    if (bsrc != -1) {
        float den = *(float *)(u + 0x88);
        if (bsrc < 0 || (*(i32 **)(sk + 0x14))[bsrc] <= 0 || !(den != 0)) bsrc = -1;
        else { bt = *(float *)(u + 0x84); w = *(float *)(u + 0x8C) / den; }   /* what UnitAnim_Update sends the renderer (0x44F) */
    }
    i32 turn = (i32)*(u32 *)0xA62390; u32 rg = *(u32 *)(kern + 4);
    if (bn_c.u == u && bn_c.sk == sk && bn_c.anim == anim && bn_c.bsrc == bsrc && bn_c.turn == turn && bn_c.rgen == rg &&
        bn_c.tb == fbits_(tm) && bn_c.btb == fbits_(bt) && bn_c.wb == fbits_(w)) { bn_hit++; return; }
    float id[16]; dx_ident(id);
    if (bsrc == -1) ((void (TC *)(void *, float *, i32, float))0x894A30)(sk, id, anim, tm);                     /* UpdateAnimation */
    else ((void (TC *)(void *, float *, i32, float, i32, float, float))0x892C30)(sk, id, anim, tm, bsrc, bt, w); /* ...Blended */
    bn_c.u = u; bn_c.sk = sk; bn_c.anim = anim; bn_c.bsrc = bsrc; bn_c.turn = turn; bn_c.rgen = rg;
    bn_c.tb = fbits_(tm); bn_c.btb = fbits_(bt); bn_c.wb = fbits_(w);
    bn_n++;
}
KTEXT __attribute__((naked)) void bone_lm_hook(void)            /* entry of 0x828B90 (55 8b ec 51 56) */
{
    __asm__("pushal\n\tpushl %ecx\n\tcall bone_eval\n\taddl $4, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tpushl %ecx\n\tpushl %esi\n\tmovl $0x828B95, %eax\n\tjmp *%eax");
}
KTEXT __attribute__((naked)) void bone_wp_hook(void)            /* entry of 0x828BF0 (55 8b ec 83 ec 48) */
{
    __asm__("pushal\n\tpushl %ecx\n\tcall bone_eval\n\taddl $4, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x48, %esp\n\tmovl $0x828BF6, %eax\n\tjmp *%eax");
}

/* ---------- 3. processor / Wine line in the netlog ---------- */
KTEXT void cpu_log(void)
{
    u32 r[4]; char ven[13], br[49];
    __asm__ volatile ("cpuid" : "=a"(r[0]), "=b"(r[1]), "=c"(r[2]), "=d"(r[3]) : "a"(0));
    memcpy(ven, &r[1], 4); memcpy(ven + 4, &r[3], 4); memcpy(ven + 8, &r[2], 4); ven[12] = 0;
    br[0] = 0;
    __asm__ volatile ("cpuid" : "=a"(r[0]), "=b"(r[1]), "=c"(r[2]), "=d"(r[3]) : "a"(0x80000000u));
    if (r[0] >= 0x80000004u) {
        for (u32 k = 0; k < 3; k++) {
            __asm__ volatile ("cpuid" : "=a"(r[0]), "=b"(r[1]), "=c"(r[2]), "=d"(r[3]) : "a"(0x80000002u + k));
            memcpy(br + 16 * k, r, 16);
        }
        br[48] = 0;
    }
    char *b = br; while (*b == ' ') b++;
    void *nt = ((void *(DXS *)(const char *))*(void **)0x988170)("ntdll.dll");
    void *wv = nt ? ((void *(DXS *)(void *, const char *))*(void **)0x98829C)(nt, "wine_get_version") : 0;
    const char *wver = wv ? ((const char *(*)(void))wv)() : 0;
    ls_log("cpu: %s, %s, %s%s", (int)ven, (int)b, (int)(wver ? "Wine/Proton " : "Windows"), (int)(wver ? wver : ""));
    /* test 40: which Direct3D 9 runs the game - the normal one, Microsoft's on-12 layer (D3D9On12) or a Vulkan one (DXVK:
       its d3d9.dll exports DXVK_RegisterAnnotation / DXVK_D3D9_InitInterop) - for comparing desyncs / effects between renderers */
    typedef void *(DXS *gmh_t)(const char *); typedef void *(DXS *gpa_t)(void *, const char *);
    void *on12 = (*(gmh_t *)0x988170)("d3d9on12.dll"), *d12 = (*(gmh_t *)0x988170)("d3d12.dll"), *d9 = (*(gmh_t *)0x988170)("d3d9.dll");
    void *vk = (*(gmh_t *)0x988170)("vulkan-1.dll"), *dxvk = d9 ? (*(gpa_t *)0x98829C)(d9, "DXVK_RegisterAnnotation") : 0;
    if (d9 && !dxvk) dxvk = (*(gpa_t *)0x98829C)(d9, "DXVK_D3D9_InitInterop");
    ls_log("renderer: %s%s%s", (int)(dxvk ? "DXVK (Vulkan)" : on12 ? "Direct3D 9 on 12" : "Direct3D 9"), (int)(d12 && !on12 ? ", d3d12 loaded" : ""), (int)(vk && !dxvk ? ", vulkan-1 loaded" : ""), 0);
}

/* ---------- 4. diagnostic: SetPosition3D / SetDirection2D call sites into the test 38 per-turn hashes ---------- */
KTEXT void pos_rec3(char *unit, float *p, u32 ra, int n3)
{
    if (!ls_on || !pc_buf || !unit || !p) return;
    i32 turn = (i32)*(u32 *)0xA62390;
    pc_rec *c = &pc_buf[(u32)turn % 64];
    if (c->turn != turn) { c->turn = turn; c->nc = 0; }
    u32 x = *(u32 *)&p[0], y = *(u32 *)&p[1], z = n3 ? *(u32 *)&p[2] : 0, q = 0;
    while (q < c->nc && c->ra[q] != ra) q++;
    if (q == c->nc) { if (q >= PR_C) return; c->nc++; c->ra[q] = ra; c->h[q] = 0; c->n[q] = 0; }
    c->h[q] += (x * 0x9E3779B1u) ^ ((y ^ 0x5bd1e995u) * 0x85EBCA77u) ^ (z * 0xC2B2AE35u);
    if (c->n[q]++ >= PR_K) return;
    char *t = *(char **)(unit + 0x30);
    int who = t ? who_of(t) : -1, k = -1;
    if (who >= 0) {
        int nu = ((int (TC*)(void*))0x464630)(t);
        for (int zz = 0; zz < nu && zz < 256; zz++) if (((char *(TC*)(void*, int))0x464600)(t, zz) == unit) { k = zz; break; }
    }
    pr_rec *r = &pr_buf[pr_i++ % PR_N];
    r->turn = turn; r->who = who; r->k = k; r->x = x; r->y = n3 ? z : y; r->ra = ra;   /* 3D: x and z (ground plane) */
}
KTEXT __attribute__((naked)) void pos3_hook(void)                /* entry of 0x5862F0 SetPosition3D (55 8b ec 83 ec 1c) */
{
    __asm__("pushal\n\tpushl $1\n\tpushl 36(%esp)\n\tpushl 44(%esp)\n\tpushl %ecx\n\tcall pos_rec3\n\taddl $16, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x1c, %esp\n\tmovl $0x5862F6, %eax\n\tjmp *%eax");
}
KTEXT __attribute__((naked)) void dir2_hook(void)                /* entry of 0x586570 SetDirection2D (55 8b ec 51 89 4d fc) */
{
    __asm__("pushal\n\tpushl $0\n\tpushl 36(%esp)\n\tpushl 44(%esp)\n\tpushl %ecx\n\tcall pos_rec3\n\taddl $16, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tpushl %ecx\n\tmovl %ecx, -4(%ebp)\n\tmovl $0x586577, %eax\n\tjmp *%eax");
}

/* ---------- v1.5.1 test 40: frame limiter sleeps instead of spinning (USER 2026-12-07: "almost the moment I start the game
   my cpu usage goes quite high") ----------
   FrameTimer::WaitInterval (0x75C7F0, every state: menus, loading, battles) waited for the next frame by calling timeGetTime
   in a tight loop - one processor core flat out all the time. Now: once, timeBeginPeriod(1) (1 ms timer and clock, as games
   normally ask; the game only did it while a movie played), then Sleep through the wait and spin only the last 2 ms, so frames
   start at the same moments as before. Same fields and the same unsigned test as the original (+4 interval, +8 on, +0x10 start).
   Frame pacing only - nothing in the battle depends on it. */
typedef u32 (DXS *fw_tgt_t)(void);
typedef u32 (DXS *fw_tbp_t)(u32);
typedef void (DXS *fw_slp_t)(u32);
static i32 fw_res __attribute__((section(".ktext_d")));
KTEXT __attribute__((thiscall)) void fw_wait(char *t)            /* replaces 0x75C7F0 (thiscall, no stack args) */
{
    if (!*(char *)(t + 8)) return;
    if (!fw_res) { fw_res = 1; (*(fw_tbp_t *)0x988474)(1); }
    for (;;) {
        u32 el = (*(fw_tgt_t *)0x988470)() - *(u32 *)(t + 0x10), iv = *(u32 *)(t + 4);
        if (el >= iv) return;
        if (iv - el > 2) (*(fw_slp_t *)0x9881DC)(iv - el - 2);
    }
}
