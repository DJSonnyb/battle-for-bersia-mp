/* Scorpion Catapult (USER 2026-12-19 20:52 - 2026-12-20 09:18): an orc catapult with a winch orc on the Scorpion's back - a
   melee Scorpion that also throws boulders. Job 74 (jobs_gen SCJOBS: base 29 the Scorpion - orc race, its voices / troop sounds /
   job-change type - with troop type 9 K2MortarTroop), soldiers = character 79 (eq.c nchars: the Scorpion's CharInfo row 30 with
   the mortar man's class 12 K2MortarUnit + K2MortarUnitView, model K2UnitJob 78 = Scorpion body 9 + C_SCORPION_CATAPULT.K2A,
   look 1 = C_DU_SC0 - scripts/tools/scorpcat).

   It runs on the Dwarf Battle Tank's proven set-up (tank.c / mortardiag.c, whose shared hooks also take character 79 / job 74):
   always "in mortar mode" and never switches model (the nine tests, tk_sw), no hit reactions (tk_react), planted by the hide /
   show events of its set-up / pack (md_vmsg), set up facing the target (md_dir: it throws straight ahead), the diagnostics.
   Its own numbers:
   * the boulder: projectile pool type 3 = K2CatapultProjectile, the human Catapult's (tk_bomb; it reports its hits through the
     same base 0x693470 as the mortar shell, so the blast below applies); blast radius SC_RAD (tk_blast).
   * the throw: the boulder leaves the cup where it is at the release (frame 9 of the throw: 373 up, 84 behind the unit's centre
     - the catapult stands on the Scorpion's back), launched LOW: sc_ang - random(10) / 50 = 9 - 19 degrees. The Scorpion's tail
     curls forward over its back; a steeper throw goes into it (the release point is ~140 below and ~180 behind the stinger: at
     19 degrees the boulder passes ~65 under it, at 35 it would touch).
   * Shock Wave (USER 06:59 "keeps Shock Wave"; ability 15, the Scorpion's): the game's Scorpion troop (K2ScorpionTroop
     0x48DBF0) turns its scorpion to the target and, once it faces it, has it play the stomp (unit vfn +0x58 -> action 0x10);
     the stomp's K2A event 0x4B p0 = 0 makes the Scorpion unit (0x52C2A0) create the ability with itself as the caster. Our
     troop is a K2MortarTroop (its +0x9C is the generic 0x564700, which would create ability 15 with no caster) and our unit a
     K2MortarUnit (its view takes 0x4B as "fire"). So:
     - sc_ab1 / sc_ab2 (UseAbility 0x560470's two calls of the troop's +0x9C, 0x5605CA / 0x5606EA): ability 15 on a job 74
       troop calls sc_use instead: each of its scorpions stops and turns to the target (unit vfn +0x64 / +0x48 FaceDirection),
       and scc_tick (sc_upd: every troop's update 0x55FC40, job 74 only - as the Scorpion troop's own update) starts each one's stomp (vfn +0x58(0) -> action 0x10,
       the Scorpion's own slot in our K2A) once it faces the target (or after SC_WAIT ticks) - as 0x48DAA0 does. Returns -1 as
       0x48DBF0. Every other troop / ability as before.
     - the view's 0x4B (mortardiag.c md_shot): for character 79, p0 = 0 (the stomp's event) creates ability 15 exactly as the
       Scorpion unit does (sc_wave_c: request {15, troop, unit, ... 0} -> the ability factory 0x48BC70); p0 = 1 (the stomp's end)
       is consumed; only p0 = -1 (our throw's event, action 0x27) fires a boulder. The Scorpion's own "busy" flag (+0x138, the
       mortar unit's "moving" flag) is NOT set - it would unplant / plant the catapult.
   Same code, same order on every machine (no randomness; the pending table is driven by the troop update). */
#define SC_WAIT 45
__attribute__((used)) float sc_rad KT2_D = 450.0f;
__attribute__((used)) float sc_ang KT2_D = 0.34f;
KT2 __attribute__((used, noinline)) void sc_spawn_c(char *u, float *p)
{
    float dx = *(float *)(u + 0x54), dz = *(float *)(u + 0x58), l = dx * dx + dz * dz;
    p[1] += 373.0f;
    if (l > 1e-6f) {
        union { float f; u32 i; } c; c.f = l; c.i = 0x5F3759DFu - (c.i >> 1);
        float r = c.f; for (int k = 0; k < 3; k++) r = r * (1.5f - 0.5f * l * r * r);
        p[0] -= dx * r * 84.0f; p[2] -= dz * r * 84.0f;
    }
}
/* Shock Wave: the ability for a unit, as the Scorpion unit's 0x52C2CB */
KT2 __attribute__((used, noinline)) void sc_wave_c(char *u)
{
    i32 req[16];
    for (int i = 0; i < 16; i++) req[i] = 0;
    req[0] = 15; req[1] = *(i32 *)(u + 0x30); req[2] = (i32)u;
    ((void *(TC *)(void *, void *))0x48BC70)(*(void **)0xA61ED4, req);
}
static struct sc_pend { char *t; int mask, timer; float d[8][2]; } sc_p[16] KT2_D;
KT2 __attribute__((used, noinline)) static float sc_isq(float l)
{
    union { float f; u32 i; } c; c.f = l; c.i = 0x5F3759DFu - (c.i >> 1);
    float r = c.f; for (int k = 0; k < 3; k++) r = r * (1.5f - 0.5f * l * r * r);
    return r;
}
KT2 __attribute__((used, noinline, thiscall)) int sc_use(char *t, i32 *req)
{
    float tx = *(float *)((char *)req + 0x18), tz = *(float *)((char *)req + 0x1C);
    int n = *(i32 *)(t + 0x18F4), k, s = -1;
    if (n > 8) n = 8;
    for (k = 0; k < 16; k++) if (sc_p[k].t == t) { s = k; break; }
    if (s < 0) for (k = 0; k < 16; k++) if (!sc_p[k].t) { s = k; break; }
    if (s < 0) s = 0;
    sc_p[s].t = t; sc_p[s].mask = 0; sc_p[s].timer = SC_WAIT;
    for (k = 0; k < n; k++) {
        char *u = ((char *(TC *)(void *, int))0x488C00)(t, k);
        if (!u || *(i32 *)(u + 0x10) == 0xA) continue;
        float dx = tx - *(float *)(u + 0x44), dz = tz - *(float *)(u + 0x48), l = dx * dx + dz * dz;
        if (l > 1e-6f) { float r = sc_isq(l); dx *= r; dz *= r; } else { dx = *(float *)(u + 0x54); dz = *(float *)(u + 0x58); }
        sc_p[s].d[k][0] = dx; sc_p[s].d[k][1] = dz; sc_p[s].mask |= 1 << k;
        void **vt = *(void ***)u;
        ((void (TC *)(void *, int))vt[0x64 / 4])(u, 0);
        ((char (TC *)(void *, float *, float))vt[0x48 / 4])(u, sc_p[s].d[k], 0.0f);
    }
    if (!sc_p[s].mask) sc_p[s].t = 0;
    return -1;
}
KT2 __attribute__((used, noinline)) void scc_tick(char *t)
{
    if (!t || *(i32 *)(t + 0x1890) != 74) return;
    for (int s = 0; s < 16; s++) {
        if (sc_p[s].t != t) continue;
        if (sc_p[s].timer > 0) sc_p[s].timer--;
        for (int k = 0; k < 8; k++) {
            if (!(sc_p[s].mask & (1 << k))) continue;
            char *u = ((char *(TC *)(void *, int))0x488C00)(t, k);
            if (!u || *(i32 *)(u + 0x10) == 0xA) { sc_p[s].mask &= ~(1 << k); continue; }
            float fx = *(float *)(u + 0x54), fz = *(float *)(u + 0x58), l = fx * fx + fz * fz;
            float dot = l > 1e-6f ? (fx * sc_p[s].d[k][0] + fz * sc_p[s].d[k][1]) * sc_isq(l) : 1.0f;
            if (dot > 0.97f || sc_p[s].timer <= 0) {
                sc_p[s].mask &= ~(1 << k);
                ((char (TC *)(void *, int))(*(void ***)u)[0x58 / 4])(u, 0);   /* the stomp: action 0x10 */
            }
        }
        if (!sc_p[s].mask) sc_p[s].t = 0;
    }
}
/* 0x5605CA `mov eax,[edx+0x9C]` (ecx = troop, edx = its vtable) / 0x5606EA `mov ecx,[eax+0x9C]` (edx = troop, eax = vtable) */
KT2 __attribute__((naked, used)) void sc_ab1(void)
{
    __asm__("movl 0x9c(%edx), %eax\n\tcmpl $74, 0x1890(%ecx)\n\tjne 1f\n\tpushl %edx\n\tmovl 8(%ebp), %edx\n\tcmpl $15, (%edx)\n\tpopl %edx\n"
            "\tjne 1f\n\tmovl $sc_use, %eax\n1:\n\tpushl $0x5605D0\n\tret");
}
KT2 __attribute__((naked, used)) void sc_ab2(void)
{
    __asm__("movl 0x9c(%eax), %ecx\n\tcmpl $74, 0x1890(%edx)\n\tjne 1f\n\tpushl %eax\n\tmovl 8(%ebp), %eax\n\tcmpl $15, (%eax)\n\tpopl %eax\n"
            "\tjne 1f\n\tmovl $sc_use, %ecx\n1:\n\tpushl $0x5606F0\n\tret");
}
/* 0x55FC40 K2Troop's update (every troop, every tick; the Scorpion troop's 0x48DAA0 runs its stomp first and then this) */
KT2 __attribute__((naked, used)) void sc_upd(void)   /* bytes 558bec83ec30 */
{
    __asm__("cmpl $74, 0x1890(%ecx)\n\tjne 1f\n\tpushal\n\tpushl %ecx\n\tcall scc_tick\n\taddl $4, %esp\n\tpopal\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x30, %esp\n\tpushl $0x55FC46\n\tret");
}
