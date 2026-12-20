/* v1.5.1 test 40 - SELF-HEALING (USER 2026-12-07: "build but hold it back until we can get some verified results from test 39").
   Most desyncs start as one soldier or hero a hair out of place (Lucretia 2 / 3, Morene, Ellen) and only grow later. Online,
   every 30 turns (with the checksum) the PCs compare each troop and the host puts a drifted soldier back - on every PC at the
   same turn, to the same exact values, so the copies are identical again. Single player: nothing runs.

   Round r (a checksum turn, state after turn r):
     1. every player's PC keeps each soldier's hash (its position / movement fields) and orders 0xFFF7 = one 16-bit hash per
        troop. Orders are applied on every PC at the same turn, so every PC ends up with every list.
     2. on that turn every PC works out the same set of troops whose hash differs from the host's (at most HL_T, tries
        limited) and orders 0xFFF6 = its soldier hashes of those troops (from round r).
     3. when those arrive, every PC knows the same set of drifted soldiers; the host orders 0xFFF5 = its current values of
        those soldiers (HL_F per order, the rest on the next turns) and every PC - host included - writes them when it
        arrives: K2Unit position / secondary position through the game's own setters (they keep the map grid right), the
        other movement fields (+0x50..+0x80, +0x98, +0x9C) as they are, and for the usual unit view (vtable slot 14 =
        0x8682A0) the view's facing / position (UnitAnim at view+8, +0x00..+0x2C) and turn state (view +0x14 / +0x18) -
        during special moves the view's position drives the battle position. The host's own soldier goes back a few turns
        too, the same on every PC.
   What it cannot mend (health, a unit dead on one PC only, a trigger that ran on one PC, a different AI choice) still
   desyncs as before; a troop is tried at most HL_TRY rounds in a row. Every heal is in the netlog.
   Unit fields (K2Unit): +0x3C active, +0x44 x, +0x48 z, +0x4C height, +0x50 ground, +0x54 facing, +0x64 move direction,
   +0x6C velocity, +0x74 secondary position, +0x98 / +0x9C vertical.
   (2026-12-08, Beedle's Lucretia 2 logs on test 39) Urukubarr (K2PlayerOgre, vtable 0x98FC20) also: momentum vector +0x198 /
   +0x19C and flag +0x1A0 are in his hash and in the fix - they went different between the PCs long before he moved (ogre.c). */

#define HL_P 6
#define HL_TR 48
#define HL_S 64
#define HL_T 4                    /* troops per round (keeps the orders small: players' own orders come first) */
#define HL_F 3                    /* soldiers per fix order (400 bytes) */
#define HL_KEEP 600               /* bundle room always left for the players' orders */
#define HL_TRY 3
#define HL_LG 16                  /* +0x44 .. +0x80 */
typedef struct { unsigned char p, j, k, f; u32 lg[HL_LG], vv[2], vb[12], vt[2], og[3]; } hl_fix;   /* 144 bytes; og: ogre.c */

static unsigned short *hl_sh __attribute__((section(".ktext_d")));       /* [2][HL_P][HL_TR][HL_S] my soldier hashes at round */
static unsigned char *hl_sn __attribute__((section(".ktext_d")));        /* [2][HL_P][HL_TR] my soldier counts */
static i32 hl_snr[2] __attribute__((section(".ktext_d")));               /* round held in each half */
static unsigned short *hl_tl __attribute__((section(".ktext_d")));       /* [2][6 slots][HL_P*HL_TR] troop hashes received */
static unsigned char *hl_tn __attribute__((section(".ktext_d")));        /* [2][6 slots][HL_P] troop counts received */
static i32 hl_tlr[2][6] __attribute__((section(".ktext_d")));
static unsigned short *hl_ss __attribute__((section(".ktext_d")));       /* [2][6 slots][HL_T][HL_S] soldier hashes received */
static unsigned char *hl_ssn __attribute__((section(".ktext_d")));       /* [2][6 slots][HL_T] their counts */
static i32 hl_ssr[2][6] __attribute__((section(".ktext_d")));
static unsigned char hl_dt[2][HL_T][2] __attribute__((section(".ktext_d")));   /* troops chosen in stage 2 */
static i32 hl_dtn[2] __attribute__((section(".ktext_d")));
static i32 hl_ev1[2] __attribute__((section(".ktext_d")));
static i32 hl_ev2[2] __attribute__((section(".ktext_d")));
static unsigned char hl_try[HL_P][HL_TR] __attribute__((section(".ktext_d")));
static unsigned char hl_q[96][3] __attribute__((section(".ktext_d")));         /* host: soldiers still to send */
static i32 hl_qn __attribute__((section(".ktext_d")));
static i32 hl_fixed __attribute__((section(".ktext_d")));
static i32 hl_rounds __attribute__((section(".ktext_d")));
static i32 hl_logs __attribute__((section(".ktext_d")));
i32 hl_busy_until __attribute__((section(".ktext_d")));                        /* the desync message waits while a heal runs */

#define HL_SH(q, p, j, k) hl_sh[(((q) * HL_P + (p)) * HL_TR + (j)) * HL_S + (k)]
#define HL_SN(q, p, j) hl_sn[((q) * HL_P + (p)) * HL_TR + (j)]
#define HL_TL(q, s, t) hl_tl[((q) * 6 + (s)) * (HL_P * HL_TR) + (t)]
#define HL_TN(q, s, p) hl_tn[((q) * 6 + (s)) * HL_P + (p)]
#define HL_SS(q, s, t, k) hl_ss[(((q) * 6 + (s)) * HL_T + (t)) * HL_S + (k)]
#define HL_SSN(q, s, t) hl_ssn[((q) * 6 + (s)) * HL_T + (t)]

KTEXT static void hl_reset(void)
{
    hl_snr[0] = hl_snr[1] = -1; hl_dtn[0] = hl_dtn[1] = 0; hl_ev1[0] = hl_ev1[1] = hl_ev2[0] = hl_ev2[1] = -1;
    for (int q = 0; q < 2; q++) for (int s = 0; s < 6; s++) hl_tlr[q][s] = hl_ssr[q][s] = -1;
    for (int p = 0; p < HL_P; p++) for (int j = 0; j < HL_TR; j++) hl_try[p][j] = 0;
    hl_qn = 0; hl_fixed = 0; hl_rounds = 0; hl_logs = 0; hl_busy_until = 0;
}
KTEXT static void hl_alloc(void)
{
    void *(*al)(u32) = (void *(*)(u32))0x8D5E88;
    if (!hl_sh) hl_sh = (unsigned short *)al(2 * HL_P * HL_TR * HL_S * 2);
    if (!hl_sn) hl_sn = (unsigned char *)al(2 * HL_P * HL_TR);
    if (!hl_tl) hl_tl = (unsigned short *)al(2 * 6 * HL_P * HL_TR * 2);
    if (!hl_tn) hl_tn = (unsigned char *)al(2 * 6 * HL_P);
    if (!hl_ss) hl_ss = (unsigned short *)al(2 * 6 * HL_T * HL_S * 2);
    if (!hl_ssn) hl_ssn = (unsigned char *)al(2 * 6 * HL_T);
}
KTEXT void hl_alloc_reset(int alloc) { if (alloc) hl_alloc(); hl_reset(); }
static int hl_ok(void) { return hl_sh && hl_sn && hl_tl && hl_tn && hl_ss && hl_ssn; }

/* the battle's players / troops / soldiers, as the flight recorder walks them */
KTEXT static char *hl_troop(char *bm, int p, int j)
{
    if (p >= ((int (TC*)(void*))0x466B10)(bm)) return 0;
    void *pl = ((void *(TC*)(void*, int))0x466AD0)(bm, p);
    if (!pl || j >= ((int (TC*)(void*))0x4DE970)(pl)) return 0;
    return (char *)((void *(TC*)(void*, int))0x4DE990)(pl, j);
}
KTEXT static int hl_ntroops(char *bm, int p)
{
    if (p >= ((int (TC*)(void*))0x466B10)(bm)) return 0;
    void *pl = ((void *(TC*)(void*, int))0x466AD0)(bm, p);
    int nt = pl ? ((int (TC*)(void*))0x4DE970)(pl) : 0;
    return nt < 0 ? 0 : nt > HL_TR ? HL_TR : nt;
}
KTEXT static int hl_nunits(char *t) { int n = ((int (TC*)(void*))0x464630)(t); return n < 0 ? 0 : n > HL_S ? HL_S : n; }
KTEXT static char *hl_unit(char *t, int k) { return (char *)((void *(TC*)(void*, int))0x464600)(t, k); }
KTEXT static unsigned short hl_uhash(char *u)
{
    if (!u || !*(char *)(u + 0x3C)) return 0;                   /* not on the field: not compared, never written */
    u32 h = 2166136261u;
    for (int o = 0x44; o <= 0x80; o += 4) h = ls_mix(h, *(u32 *)(u + o));
    h = ls_mix(h, *(u32 *)(u + 0x98)); h = ls_mix(h, *(u32 *)(u + 0x9C));
    if (*(u32 *)u == 0x98FC20) {                                /* Urukubarr: momentum vector and flag (ogre.c) */
        h = ls_mix(h, *(u32 *)(u + 0x198)); h = ls_mix(h, *(u32 *)(u + 0x19c)); h = ls_mix(h, *(unsigned char *)(u + 0x1a0));
    }
    h ^= h >> 16; return (unsigned short)(h ? h : 1);
}
KTEXT static char *hl_anim(char *u)                              /* the usual unit view's UnitAnim, else 0 */
{
    char *v = *(char **)(u + 4);
    if (!v || (u32)v < 0x10000) return 0;
    u32 vt = *(u32 *)v;
    if (vt < 0x980000 || vt > 0xA40000 || *(u32 *)(vt + 0x38) != 0x8682A0) return 0;
    char *a = *(char **)(v + 8);
    return (a && (u32)a >= 0x10000) ? a : 0;
}

/* 1. checksum turn r: keep my soldier hashes, order my troop hashes */
KTEXT void hl_round(char *bm, i32 r)
{
    if (!ls_on || !hl_ok() || !bm || r <= 0) return;
    int q = (r / 30) & 1;
    unsigned char m[8 + HL_P + HL_P * HL_TR * 2]; int L = 4;
    *(i32 *)m = r; m[L++] = HL_P;
    for (int p = 0; p < HL_P; p++) {
        int nt = hl_ntroops(bm, p);
        m[L++] = (unsigned char)nt;
        for (int j = 0; j < nt; j++) {
            char *t = hl_troop(bm, p, j); int n = t ? hl_nunits(t) : 0;
            u32 th = ls_mix(2166136261u, (u32)n);
            for (int k = 0; k < n; k++) { unsigned short h = hl_uhash(hl_unit(t, k)); HL_SH(q, p, j, k) = h; th = ls_mix(th, h); }
            HL_SN(q, p, j) = (unsigned char)n;
            th ^= th >> 16; *(unsigned short *)(m + L) = (unsigned short)th; L += 2;
        }
        for (int j = nt; j < HL_TR; j++) HL_SN(q, p, j) = 0;
    }
    hl_snr[q] = r;
    if (ls_room(L)) ls_add(0xFFF7, m, L);      /* added just before the bundle is sealed: it can push nothing out */
}
KTEXT static void hl_got_tl(int s, const unsigned char *d, int len)
{
    if (!hl_ok() || s < 0 || s >= 6 || len < 5) return;
    i32 r = *(i32 *)d; if (r <= 0 || r % 30) return;
    int q = (r / 30) & 1, L = 4, np = d[L++];
    for (int p = 0; p < HL_P; p++) HL_TN(q, s, p) = 0;
    for (int p = 0; p < np && p < HL_P; p++) {
        if (L >= len) return;
        int nt = d[L++]; if (nt > HL_TR || L + nt * 2 > len) return;
        HL_TN(q, s, p) = (unsigned char)nt;
        for (int j = 0; j < nt; j++) { HL_TL(q, s, p * HL_TR + j) = *(const unsigned short *)(d + L); L += 2; }
    }
    hl_tlr[q][s] = r;
}
KTEXT static void hl_got_ss(int s, const unsigned char *d, int len)
{
    if (!hl_ok() || s < 0 || s >= 6 || len < 5) return;
    i32 r = *(i32 *)d; if (r <= 0 || r % 30) return;
    int q = (r / 30) & 1, L = 4, nt = d[L++];
    if (hl_ev1[q] != r || nt != hl_dtn[q]) return;
    for (int t = 0; t < nt; t++) {
        if (L >= len) return;
        int n = d[L++]; if (n > HL_S || L + n * 2 > len) return;
        HL_SSN(q, s, t) = (unsigned char)n;
        for (int k = 0; k < n; k++) { HL_SS(q, s, t, k) = *(const unsigned short *)(d + L); L += 2; }
    }
    hl_ssr[q][s] = r;
}
/* 3. every PC writes the host's values */
KTEXT static void hl_got_fix(int s, const unsigned char *d, int len)
{
    char *bm = *(char **)0xA62334;
    if (s != 0 || !bm || len < 1) return;
    int n = d[0];
    if (1 + n * (int)sizeof(hl_fix) != len) return;
    for (int i = 0; i < n; i++) {
        const hl_fix *f = (const hl_fix *)(d + 1 + i * sizeof(hl_fix));
        char *t = hl_troop(bm, f->p, f->j);
        if (!t || f->k >= hl_nunits(t)) continue;
        char *u = hl_unit(t, f->k);
        if (!u || !*(char *)(u + 0x3C)) continue;
        float p3[3]; memcpy(p3, f->lg, 12);
        ((void (TC*)(void*, float*))0x5862F0)(u, p3);                              /* SetPosition3D (+0x44/48/4C, grid) */
        float p2[2]; memcpy(p2, &f->lg[(0x74 - 0x44) / 4], 8);
        ((void (TC*)(void*, float*))0x586500)(u, p2);                              /* SetSecondaryPosition2D (+0x74/78) */
        for (int o = 0x50; o <= 0x80; o += 4) if (o != 0x74 && o != 0x78) *(u32 *)(u + o) = f->lg[(o - 0x44) / 4];
        *(u32 *)(u + 0x98) = f->vv[0]; *(u32 *)(u + 0x9C) = f->vv[1];
        char *a = (f->f & 1) ? hl_anim(u) : 0;
        if (a) { memcpy(a, f->vb, 48); char *v = *(char **)(u + 4); *(u32 *)(v + 0x14) = f->vt[0]; *(u32 *)(v + 0x18) = f->vt[1]; }
        if ((f->f & 2) && *(u32 *)u == 0x98FC20) { *(u32 *)(u + 0x198) = f->og[0]; *(u32 *)(u + 0x19c) = f->og[1]; *(unsigned char *)(u + 0x1a0) = (unsigned char)f->og[2]; }
        hl_fixed++;
        if (hl_logs < 200) { hl_logs++; ls_log("heal: player %d troop %d soldier %d set to the host's values (turn %d)", f->p, f->j, f->k, (int)*(u32 *)0xA62390); }
    }
    hl_busy_until = (i32)*(u32 *)0xA62390 + 40;
}
/* after every turn's orders: stage 2 / 3 decisions - the same on every PC (made only from orders every PC has) */
KTEXT void hl_after(void)
{
    char *bm = *(char **)0xA62334;
    if (!ls_on || !hl_ok() || !bm) return;
    i32 now = (i32)*(u32 *)0xA62390;
    for (int q = 0; q < 2; q++) {
        i32 r = hl_tlr[q][0];
        if (r > 0 && hl_ev1[q] != r) {                                             /* 2: which troops differ from the host's */
            hl_ev1[q] = r; hl_dtn[q] = 0; hl_rounds++;
            for (int p = 0; p < HL_P; p++)
                for (int j = 0; j < HL_TN(q, 0, p); j++) {
                    int diff = 0;
                    for (int s = 1; s < 6; s++) if (hl_tlr[q][s] == r && j < HL_TN(q, s, p) && HL_TL(q, s, p * HL_TR + j) != HL_TL(q, 0, p * HL_TR + j)) diff = 1;
                    if (!diff) { hl_try[p][j] = 0; continue; }
                    if (hl_try[p][j] >= HL_TRY) { if (hl_try[p][j] == HL_TRY && hl_logs < 200) { hl_logs++; ls_log("heal: player %d troop %d still differs after %d tries - left as it is", p, j, HL_TRY, 0); } hl_try[p][j] = HL_TRY + 1; continue; }
                    if (hl_dtn[q] < HL_T) { hl_dt[q][hl_dtn[q]][0] = (unsigned char)p; hl_dt[q][hl_dtn[q]][1] = (unsigned char)j; hl_dtn[q]++; hl_try[p][j]++; }   /* a try counts only when it is made */
                }
            if (hl_dtn[q]) {
                if (hl_logs < 200) { hl_logs++; ls_log("heal: round %d - %d troop(s) differ from the host's (turn %d)", r, hl_dtn[q], now, 0); }
                hl_busy_until = now + 90;
                if (hl_snr[q] == r) {
                    unsigned char m[8 + HL_T * (1 + HL_S * 2)]; int L = 4;
                    *(i32 *)m = r; m[L++] = (unsigned char)hl_dtn[q];
                    for (int t = 0; t < hl_dtn[q]; t++) {
                        int p = hl_dt[q][t][0], j = hl_dt[q][t][1], n = HL_SN(q, p, j);
                        m[L++] = (unsigned char)n;
                        for (int k = 0; k < n; k++) { *(unsigned short *)(m + L) = HL_SH(q, p, j, k); L += 2; }
                    }
                    if (ls_room(L + HL_KEEP)) ls_add(0xFFF6, m, L);
                }
            }
        }
        r = hl_ssr[q][0];
        if (r > 0 && r == hl_ev1[q] && hl_ev2[q] != r) {                          /* 3: which soldiers differ */
            hl_ev2[q] = r;
            for (int t = 0; t < hl_dtn[q]; t++) {
                int p = hl_dt[q][t][0], j = hl_dt[q][t][1], n0 = HL_SSN(q, 0, t);
                for (int k = 0; k < n0; k++) {
                    int diff = 0;
                    for (int s = 1; s < 6; s++) if (hl_ssr[q][s] == r && HL_SSN(q, s, t) == n0 && HL_SS(q, s, t, k) != HL_SS(q, 0, t, k)) diff = 1;
                    if (diff && ls_my == 0 && !net_spec && hl_qn < 96) { hl_q[hl_qn][0] = (unsigned char)p; hl_q[hl_qn][1] = (unsigned char)j; hl_q[hl_qn][2] = (unsigned char)k; hl_qn++; }
                }
            }
        }
    }
    if (ls_my == 0 && !net_spec && hl_qn > 0) {                                    /* host: send the current values */
        unsigned char m[1 + HL_F * sizeof(hl_fix)]; int n = 0, used = 0;
        while (used < hl_qn && n < HL_F) {
            int p = hl_q[used][0], j = hl_q[used][1], k = hl_q[used][2]; used++;
            char *t = hl_troop(bm, p, j);
            if (!t || k >= hl_nunits(t)) continue;
            char *u = hl_unit(t, k);
            if (!u || !*(char *)(u + 0x3C)) continue;
            hl_fix *f = (hl_fix *)(m + 1 + n * sizeof(hl_fix));
            memset(f, 0, sizeof(hl_fix));
            f->p = (unsigned char)p; f->j = (unsigned char)j; f->k = (unsigned char)k;
            memcpy(f->lg, u + 0x44, HL_LG * 4);
            f->vv[0] = *(u32 *)(u + 0x98); f->vv[1] = *(u32 *)(u + 0x9C);
            char *a = hl_anim(u);
            if (a) { f->f = 1; memcpy(f->vb, a, 48); char *v = *(char **)(u + 4); f->vt[0] = *(u32 *)(v + 0x14); f->vt[1] = *(u32 *)(v + 0x18); }
            if (*(u32 *)u == 0x98FC20) { f->f |= 2; f->og[0] = *(u32 *)(u + 0x198); f->og[1] = *(u32 *)(u + 0x19c); f->og[2] = *(unsigned char *)(u + 0x1a0); }
            n++;
        }
        int L = 1 + n * (int)sizeof(hl_fix);
        if (n == 0) { for (int i = used; i < hl_qn; i++) { hl_q[i - used][0] = hl_q[i][0]; hl_q[i - used][1] = hl_q[i][1]; hl_q[i - used][2] = hl_q[i][2]; } hl_qn -= used; }
        else if (ls_room(L + HL_KEEP)) {
            m[0] = (unsigned char)n; ls_add(0xFFF5, m, L);
            for (int i = used; i < hl_qn; i++) { hl_q[i - used][0] = hl_q[i][0]; hl_q[i - used][1] = hl_q[i][1]; hl_q[i - used][2] = hl_q[i][2]; }
            hl_qn -= used;
        }                                                                          /* no room: the same soldiers next turn */
    }
}
/* orders 0xFFF5..0xFFF7 from slot s, applied on every PC at the same turn */
KTEXT int hl_order(int s, int pid, const unsigned char *d, int len)
{
    if (pid == 0xFFF7) { hl_got_tl(s, d, len); return 1; }
    if (pid == 0xFFF6) { hl_got_ss(s, d, len); return 1; }
    if (pid == 0xFFF5) { hl_got_fix(s, d, len); return 1; }
    return 0;
}
