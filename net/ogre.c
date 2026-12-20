/* v1.5.1 test 40 (USER 2026-12-08, Beedle co-op Lucretia 2 on test 39: "Urukubarr causes the desync"; host + client logs).
   Both logs agree on every hit, HP, state and RNG draw up to turn 3686. The position diagnostic shows K2PlayerOgre::Update
   (0x4F33F0) setting Urukubarr's position at 0x4F35A2 every turn on the HOST only, all 64 turns of the window: that is the
   "momentum" step - while byte +0x1A0 is set, Update adds the vector +0x198/+0x19C to his position. So the flag was set on one
   PC and not the other long before anything showed: with the vector at zero the step moves nothing, and the battle hash does
   not cover these fields. At turn 3687 Urukubarr grabs (troop state 0x0D), the vector is no longer zero, he moves on the host
   only, and the grabbed soldier (player 0 troop 0 #7) follows - desync at 3690. Lucretia 2 and 3 on test 38 had the same shape.
   The flag is written only by K2PlayerOgre::OnSpecialActionEnd (vtable 0x98FC20 slot 0x148, message 0x4B kind 13: set while
   its value is above 0 and the vector is not zero, else cleared); the vector by HandleHeroInput (slot 0x140: running ->
   velocity x 1.5, else zero) and ExecuteQueuedCombo. Which of those ran differently is not in the logs. Two parts:
   1. heal.c compares and repairs these three fields too (Ogre units only): the self-healing round finds the flag different
      while it still does nothing and puts the host's values on every PC, before a grab can show it.
   2. diagnostic: every OnSpecialActionEnd / HandleHeroInput call on an Ogre in a network battle goes into a ring (turn, unit,
      kind, value, flag / vector before and after, caller), written with the flight recorder as "FR tN og ...", so the next log
      names the call that differs. Records only. */
#define OG_VT 0x98FC20
#define OG_N 1024
typedef struct { i32 turn; short who, k; unsigned char op, fb, fa, pad; i32 a, b; u32 vb[2], va[2], ra; } og_rec;
static og_rec *og_buf __attribute__((section(".ktext_d")));
static u32 og_i __attribute__((section(".ktext_d")));
typedef i32 (__attribute__((thiscall)) *og_msg_t)(char *, i32, i32, i32);
typedef i32 (__attribute__((thiscall)) *og_inp_t)(char *, i32, float *);
KTEXT void og_reset(void) { og_i = 0; if (!og_buf) og_buf = (og_rec *)((void *(*)(u32))0x8D5E88)(sizeof(og_rec) * OG_N); }
KTEXT static void og_put(char *u, int op, i32 a, i32 b, unsigned char fb, const u32 *vb, u32 ra)
{
    if (!ls_on || !og_buf || !u) return;
    og_rec *r = &og_buf[og_i++ % OG_N];
    char *t = *(char **)(u + 0x30);
    r->turn = (i32)*(u32 *)0xA62390; r->who = (short)(t ? who_of(t) : -1); r->k = 0;
    if (t) { int nu = ((int (TC*)(void*))0x464630)(t); for (int z = 0; z < nu && z < 256; z++) if (((char *(TC*)(void*, int))0x464600)(t, z) == u) { r->k = (short)z; break; } }
    r->op = (unsigned char)op; r->a = a; r->b = b; r->fb = fb; r->fa = *(unsigned char *)(u + 0x1a0);
    r->vb[0] = vb[0]; r->vb[1] = vb[1]; r->va[0] = *(u32 *)(u + 0x198); r->va[1] = *(u32 *)(u + 0x19c); r->ra = ra;
}
KTEXT __attribute__((thiscall, noinline)) i32 og_msg(char *u, i32 kind, i32 v, i32 w)       /* vtable 0x98FD68 */
{
    u32 ra = (u32)__builtin_return_address(0), vb[2] = { *(u32 *)(u + 0x198), *(u32 *)(u + 0x19c) };
    unsigned char fb = *(unsigned char *)(u + 0x1a0);
    i32 r = ((og_msg_t)0x4F3A90)(u, kind, v, w);
    og_put(u, 0x40 | (kind & 0x3f), v, w, fb, vb, ra);
    return r;
}
KTEXT __attribute__((thiscall, noinline)) i32 og_inp(char *u, i32 act, float *dir)           /* vtable 0x98FD60 */
{
    u32 ra = (u32)__builtin_return_address(0), vb[2] = { *(u32 *)(u + 0x198), *(u32 *)(u + 0x19c) };
    unsigned char fb = *(unsigned char *)(u + 0x1a0);
    i32 st = *(i32 *)(u + 0xc), r = ((og_inp_t)0x4F3630)(u, act, dir);
    og_put(u, 0x80 | (act & 0x3f), st, *(i32 *)(u + 0x10), fb, vb, ra);
    return r;
}
KTEXT void og_dump(i32 first, i32 last)
{
    if (!og_buf) return;
    char b[160];
    u32 n0 = og_i > OG_N ? og_i - OG_N : 0;
    for (u32 q = n0; q < og_i; q++) {
        og_rec *r = &og_buf[q % OG_N];
        if (r->turn < first || r->turn > last) continue;
        SPRINTF(b, "FR t%d og %d.%d %s%d %d %d flag %d>%d vec %08x %08x>%08x %08x %06x", (int)r->turn, r->who, r->k,
                (int)((r->op & 0x80) ? "input" : "msg"), r->op & 0x3f, (int)r->a, (int)r->b, r->fb, r->fa,
                (int)r->vb[0], (int)r->vb[1], (int)r->va[0], (int)r->va[1], (int)r->ra);
        ls_log("%s", (int)b, 0, 0, 0);
    }
}
