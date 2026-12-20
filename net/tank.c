/* Dwarf Battle Tank (USER 2026-12-18 14:06: "a Single Unit troop designed to be the human side alliances ultimate siege weapon -
   it would take Melee, Gunpowder, and Ranged as its requirements ... fire the battaloons straight fireing cannon shot which would
   slowly arc down eventually hitting the ground causing explosive splash damage ... impervious to ranged and melee (... spikes which
   slowly damage the enemy troop) but extremely weak to Lightning, and take extra damage from Explosive"; AskUserQuestion 14:1x:
   fully sealed, upgrades from the Mortar, normal troop slot, everywhere like the other new troops; 14:23 "fired straight out of
   the cannons").

   Job 72 (jobs_gen TKJOBS: the Mortar's row 13 - troop type 9 K2MortarTroop - with the tank's numbers), soldier = new character
   TK_CH 76 (eq.c nchars: the catapult engine's CharInfo row 16 for its size / speeds, the mortar man's class 12 K2MortarUnit +
   K2MortarUnitView, model K2UnitJob 75 = the catapult body type 8 + C_DWARF_TANK.K2A, look 1 = C_HU_DT0 - scripts/tools/tank).

   K2MortarUnit asks "am I drawn as the mortar man?" with `cmp [unit+0x18], 0xc` in nine places, switches to the sword character 2
   when a melee blow lands (0x5016BF -> vfunction31(2)) or the troop orders it (K2RangedTroop::vfunction55 0x4FB640), and back to
   12. The tank: the nine tests also accept TK_CH (it is always "in mortar mode") and it never changes model - K2Unit::vfunction31
   (0x5860F0) treats any requested character as its own (returns 1 at once, as for "already that set"). Its melee damage is the
   troop melee formula (TroopInfo direct attack = the spikes). Every other unit behaves exactly as before.

   The shot (K2MortarUnitView::vfunction3 0x855CC0, action 0x27 unit event): the shell starts at the muzzles (205 up, 620 ahead
   of the unit; the mortar man's 70 up kept for everyone else) and is launched at 0.24 rad - random(10) / 50 (4 - 14 degrees:
   straight out of the barrels, dropping onto the target) instead of 45 degrees. The blast (K2MortarTroop::vfunction50 0x4FD710,
   ground hit): radius TK_RAD for a tank troop (job 72, troop +0x1890), the mortar's 250 for everyone else. */
__attribute__((used)) float tk_rad KT2_D = 420.0f;
__attribute__((used)) float tk_ang KT2_D = 0.24f;
#define TK_CMP(reg, eq, ne) \
    __asm__("cmpl $12, 0x18(%" reg ")\n\tje 1f\n\tcmpl $76, 0x18(%" reg ")\n\tje 1f\n\tcmpl $77, 0x18(%" reg ")\n\tje 1f\n\tcmpl $79, 0x18(%" reg ")\n\tje 1f\n" \
            "\tpushl $" ne "\n\tret\n1:\n\tpushl $" eq "\n\tret")
KT2 __attribute__((naked, used)) void tk_c1(void) { TK_CMP("edx", "0x5012FB", "0x501340"); }   /* 0x5012F5 deploy */
KT2 __attribute__((naked, used)) void tk_c2(void) { TK_CMP("eax", "0x501362", "0x501380"); }   /* 0x50135C action 0x26 */
KT2 __attribute__((naked, used)) void tk_c3(void) { TK_CMP("eax", "0x5013A2", "0x5013C0"); }   /* 0x50139C action 0x27 */
KT2 __attribute__((naked, used)) void tk_c4(void) { TK_CMP("ecx", "0x5013F2", "0x501427"); }   /* 0x5013EC action 0x28 */
KT2 __attribute__((naked, used)) void tk_c5(void) { TK_CMP("eax", "0x501518", "0x5015BC"); }   /* 0x50150E update: mortar branch */
KT2 __attribute__((naked, used)) void tk_c6(void) { TK_CMP("eax", "0x50163C", "0x501645"); }   /* 0x501636 */
KT2 __attribute__((naked, used)) void tk_c7(void) { TK_CMP("edx", "0x5016C5", "0x50173B"); }   /* 0x5016BF vfunction39 (melee hit) */
KT2 __attribute__((naked, used)) void tk_c8(void) { TK_CMP("eax", "0x501839", "0x501826"); }   /* 0x501820 (je) after a model switch */
KT2 __attribute__((naked, used)) void tk_c9(void) { TK_CMP("edx", "0x5019B7", "0x5019A7"); }   /* 0x5019A1 (je) */
/* 0x501126 `mov eax,[ebp+0x10]; push eax; push 0xc` in the K2MortarUnit constructor: the remembered character (oa_fac) */
KT2 __attribute__((naked, used)) void tk_ctor(void)
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $0xc, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x50112C\n\tret");
}
/* 0x5860F9 `mov eax,[ebp-4]; mov ecx,[ebp+8]; cmp ecx,[eax+0x18]` in K2Unit::vfunction31 (model switch request) - every model
   switch of every unit goes through here, whoever asks.
   Tank (76): never switches (asks for the character it is drawn as).
   Test 61d (USER 2026-12-19: "it would have been the Sand-Stalkers ... human knockback animations on a big hit tied to their orc
   skeleton"): the Test 61c crash was a human K2A's big-hit motions (121-124) on a skeleton without them, and the Sand-Stalkers (69)
   are the only orc body on a human unit class (the archer class, which hard-codes switches to the human sword soldier 2 and the
   human archer 4). orcarch.c redirects the two switch sites known (oa_sw / oa_back); here ANY request to turn a Sand-Stalker into
   character 2 becomes the orc infantry 0x19 (C_ORC_INFANTRY.K2A, orc body) and 4 becomes its own 69 - so no path can give an orc
   skeleton a human animation file. Each redirect is logged (first 16) to show which it was. */
__attribute__((used, section(".ktext_d"))) int ss_swn;
KT2 __attribute__((used, noinline)) void ss_swlog(int from, int to)
{
    if (++ss_swn > 16) return;
    ls_log("Sand-Stalker model switch: asked for human character %d, given %d (orc) instead", from, to, 0, 0);
}
KT2 __attribute__((naked, used)) void tk_sw(void)
{
    __asm__("movl -4(%ebp), %eax\n\tmovl 8(%ebp), %ecx\n\tcmpl $76, 0x14(%eax)\n\tje 7f\n\tcmpl $79, 0x14(%eax)\n\tjne 2f\n"
            /* 64i: Scorpion Catapult (79): the sword soldier 2 -> its melee set 80, the mortar man 12 -> back to 79 (as the Cannoneers) */
            "\tcmpl $2, %ecx\n\tjne 8f\n\tmovl $80, %ecx\n\tmovl %ecx, 8(%ebp)\n\tjmp 1f\n"
            "8:\n\tcmpl $12, %ecx\n\tjne 1f\n\tmovl $79, %ecx\n\tmovl %ecx, 8(%ebp)\n\tjmp 1f\n"
            "7:\n\tmovl 0x18(%eax), %ecx\n\tjmp 1f\n"   /* + 79 Scorpion Catapult (scorpcat.c) */
            /* USER 2026-12-19: Dwarven Cannoneer (77): the sword soldier 2 -> its axe set 78, the mortar man 12 -> back to 77 */
            "2:\n\tcmpl $77, 0x14(%eax)\n\tjne 5f\n\tcmpl $2, %ecx\n\tjne 6f\n\tmovl $78, %ecx\n\tmovl %ecx, 8(%ebp)\n\tjmp 1f\n"
            "6:\n\tcmpl $12, %ecx\n\tjne 1f\n\tmovl $77, %ecx\n\tmovl %ecx, 8(%ebp)\n\tjmp 1f\n"
            "5:\n\tcmpl $69, 0x14(%eax)\n\tjne 1f\n"
            "\tcmpl $2, %ecx\n\tjne 3f\n\tmovl $0x19, %edx\n\tjmp 4f\n"
            "3:\n\tcmpl $4, %ecx\n\tjne 1f\n\tmovl $69, %edx\n"
            "4:\n\tmovl %edx, 8(%ebp)\n\tpushl %eax\n\tpushl %edx\n\tpushl %edx\n\tpushl %ecx\n\tcall ss_swlog\n\taddl $8, %esp\n"
            "\tpopl %ecx\n\tpopl %eax\n"
            "1:\n\tcmpl 0x18(%eax), %ecx\n\tpushl $0x586102\n\tret");
}
/* 0x4FD7B9 `movss xmm0,[0x989D4C]; movss [esp],xmm0` (blast radius argument), troop = [ebp-4] */
KT2 __attribute__((naked, used)) void tk_blast(void)
{
    __asm__("movl -4(%ebp), %eax\n\tcmpl $72, 0x1890(%eax)\n\tjne 3f\n\tmovss tk_rad, %xmm0\n\tjmp 2f\n"
            "3:\n\tcmpl $74, 0x1890(%eax)\n\tjne 1f\n\tmovss sc_rad, %xmm0\n\tjmp 2f\n"   /* Scorpion Catapult (scorpcat.c) */
            "1:\n\tmovss 0x989D4C, %xmm0\n2:\n\tmovss %xmm0, (%esp)\n\tpushl $0x4FD7C6\n\tret");
}
/* 0x855EDB `movss xmm0,[0x989194]; movss [ebp-0x28],xmm0` (launch angle), view = [ebp-0x20], unit = view +0x10 */
/* Test 64f (USER 2026-12-19 20:27: "the Tanks shells go in two directions perhaps change it to the bomber wing projectile instead"):
   each shell got its own random launch angle (0.24 - random(0..0.18) rad), so the two shells of one volley flew visibly different
   arcs. A tank shell now always leaves at tk_ang (both barrels the same arc); others keep the game's random part (0x855EE8). */
KT2 __attribute__((naked, used)) void tk_angle(void)
{
    __asm__("movl -0x20(%ebp), %eax\n\tmovl 0x10(%eax), %eax\n\tcmpl $76, 0x14(%eax)\n\tjne 3f\n\tmovss tk_ang, %xmm0\n\tmovss %xmm0, -0x28(%ebp)\n\tmovl $1, tk_aim_on\n\tpushl $0x855F11\n\tret\n"
            "3:\n\tcmpl $77, 0x14(%eax)\n\tjne 4f\n\tmovss cn_ang, %xmm0\n\tjmp 2f\n"
            "4:\n\tcmpl $79, 0x14(%eax)\n\tjne 1f\n\tmovss sc_ang, %xmm0\n\tjmp 2f\n"   /* Scorpion Catapult (scorpcat.c): low, under the tail */   /* USER 2026-12-19: Dwarven Cannoneers (cannoneer.c) */
            "1:\n\tmovss 0x989194, %xmm0\n2:\n\tmovss %xmm0, -0x28(%ebp)\n\tpushl $0x855EE8\n\tret");
}
/* 64g (USER 2026-12-20 08:34: "double check the tanks bomber wing shot - when we played yesterday the projectiles are still going
   in different directions"): the shell's aim (0x690840) picks a RANDOM point inside the target troop's area (0x6908B2..0x6908F5:
   x / z += random(2r) - r, r = the troop's +0x1588 x +0x158C) - for every shell on its own, so the two shells of one volley flew to
   different spots. tk_aim at 0x6908FA (after the scatter, `push ecx; movss xmm0,[ebp-0x14]`): for a tank shot (tk_angle sets
   tk_aim_on) the first shell of a volley keeps its point and the second, fired the same game frame at the same target, takes it -
   both barrels fire together; each volley still lands somewhere in the troop's area. Same code / same random calls on every PC. */
__attribute__((used)) int tk_aim_on;
static u32 tk_af; static void *tk_at; static float tk_ax, tk_az;
KT2 __attribute__((used)) void tk_aim_c(float *x, float *z, void *tgt)
{
    u32 f = *(u32 *)0xA62390;
    if (tgt && tk_at == tgt && tk_af == f) { *x = tk_ax; *z = tk_az; }
    else { tk_at = tgt; tk_af = f; tk_ax = *x; tk_az = *z; }
}
KT2 __attribute__((naked, used)) void tk_aim(void)   /* 0x6908FA, bytes 51f30f1045ec */
{
    __asm__("cmpl $0, tk_aim_on\n\tje 1f\n\tmovl $0, tk_aim_on\n\tpushal\n\tpushl 0x18(%ebp)\n\tleal -0x14(%ebp), %eax\n\tpushl %eax\n"
            "\tleal -0x1c(%ebp), %eax\n\tpushl %eax\n\tcall tk_aim_c\n\taddl $12, %esp\n\tpopal\n"
            "1:\n\tpushl %ecx\n\tmovss -0x14(%ebp), %xmm0\n\tpushl $0x690900\n\tret");
}
/* 0x855E97 `movss xmm0,[ebp-0xc]; addss xmm0,[0x98903C]; movss [ebp-0xc],xmm0` (shell start = model position + 70 up) */
__attribute__((used)) int tk_side;   /* .bss: which muzzle the next tank shell leaves from */
KT2 __attribute__((used)) void tk_spawn_c(char *view, float *p)
{
    char *u = *(char **)(view + 0x10);
    if (u && *(i32 *)(u + 0x14) == SC_CH) { sc_spawn_c(u, p); return; }   /* USER 2026-12-20: Scorpion Catapult - the cup (scorpcat.c) */
    int cn = u && *(i32 *)(u + 0x14) == CN_CH;   /* USER 2026-12-19: Dwarven Cannoneers - the hand cannon's muzzle, 85 up, 30 ahead */
    if (!u || (*(i32 *)(u + 0x14) != TK_CH && !cn)) { p[1] += *(float *)0x98903C; return; }
    float dx = *(float *)(u + 0x54), dz = *(float *)(u + 0x58), l = dx * dx + dz * dz;
    if (cn) {
        p[1] += 85.0f;
        if (l > 1e-6f) {
            union { float f; u32 i; } c; c.f = l; c.i = 0x5F3759DFu - (c.i >> 1);
            float r = c.f; for (int k = 0; k < 3; k++) r = r * (1.5f - 0.5f * l * r * r);
            p[0] += dx * r * 30.0f; p[2] += dz * r * 30.0f;
        }
        return;
    }
    p[1] += 205.0f;
    if (l > 1e-6f) {
        union { float f; u32 i; } c; c.f = l; c.i = 0x5F3759DFu - (c.i >> 1);   /* inverse square root, no library */
        float r = c.f; for (int k = 0; k < 3; k++) r = r * (1.5f - 0.5f * l * r * r);
        /* USER 2026-12-19 11:18 (two shells, "one per barrel"): the two unit events of one shot come in back to back, so the
           side alternates - one shell from each muzzle, 50 either side of the centre line */
        float sd = (tk_side ^= 1) ? 50.0f : -50.0f;
        p[0] += dx * r * 620.0f + dz * r * sd; p[2] += dz * r * 620.0f - dx * r * sd;
    }
}
KT2 __attribute__((naked, used)) void tk_spawn(void)
{
    __asm__("pushal\n\tleal -0x10(%ebp), %eax\n\tpushl %eax\n\tpushl -0x20(%ebp)\n\tcall tk_spawn_c\n\taddl $8, %esp\n\tpopal\n"
            "\tpushl $0x855EA9\n\tret");
}

/* USER 2026-12-19 11:18 ("two shells at half damage each ... it has two barrels"): the fire action 0x27 now carries two unit events
   (one shell per barrel, tk_spawn alternates the muzzle), each shell doing half the troop's indirect attack, so a volley does the
   same damage as before, spread over two blasts.
   tk_half: the three `call 0x55E900` (troop indirect attack, x87 result) in K2MortarTroop::vfunction50 (0x4FD710: ground blast
   0x4FD79C, object hit 0x4FD7F2, direct unit hit 0x4FD819) - x 0.5 for a tank troop (job 72), unchanged for everyone else.
   tk_pool: 0x690627 in the projectile-pool maker 0x6905E0 (count 0 = the troop's unit count +0x18F4, + 1): a one-unit tank troop got
   2 shells, and shells are handed out round-robin with no in-flight check (0x691DC0) - with two per shot both would be reused at
   once. A tank troop gets 6 (three volleys before one is reused). */
__attribute__((used)) float tk_hf KT2_D = 0.5f;
KT2 __attribute__((naked, used)) void tk_half(void)
{
    __asm__("pushl %ecx\n\tmovl $0x55E900, %eax\n\tcall *%eax\n\tpopl %ecx\n"
            "\tcmpl $72, 0x1890(%ecx)\n\tjne 1f\n\tfmuls tk_hf\n1:\n\tret");
}
KT2 __attribute__((naked, used)) void tk_pool(void)
{
    __asm__("movl 8(%ebp), %ecx\n\tmovl 0x18F4(%ecx), %eax\n\tincl %eax\n\tcmpl $72, 0x1890(%ecx)\n\tjne 1f\n"
            "\tcmpl $6, %eax\n\tjge 1f\n\tmovl $6, %eax\n1:\n\tmovl %eax, 0x10(%ebp)\n\tpushl $0x690635\n\tret");
}

/* Test 64f (USER 2026-12-19 20:27): the Bomber Wing's shell for the tank. A troop's projectiles come from its pool, made by the troop
   view (0x863F10) with a pool type by troop type: Mortar troops (type 9) pool type 2 = the mortar shell (class ctor 0x695040); the
   Bomber Wing / Battaloon views make type 5 = K2CannonBomb (ctor 0x695650: cannonball model, smoke trail, FX_CANNON burst). Both
   are launched by the same call (0x692710 velocity / start / gravity) and report their hits through the same base (0x693470,
   0x691090, 0x691F10) to the owner troop - so the tank's blast (tk_rad) and half damage per shell (tk_half) stay. tk_bomb at
   0x863F81 (`push 0; push 2; mov edx,[ebp-4]`): a tank troop (job 72) gets pool type 5; every other troop type 2 as before. */
KT2 __attribute__((naked, used)) void tk_bomb(void)
{
    __asm__("movl -4(%ebp), %edx\n\tmovl 8(%edx), %eax\n\tpushl $0\n\tcmpl $72, 0x1890(%eax)\n\tjne 3f\n\tpushl $5\n\tjmp 2f\n"
            "3:\n\tcmpl $74, 0x1890(%eax)\n\tjne 1f\n\tpushl $3\n\tjmp 2f\n"   /* Scorpion Catapult: 3 = K2CatapultProjectile (the Catapult's boulder) */
            "1:\n\tpushl $2\n2:\n\tmovl -4(%ebp), %edx\n\tpushl $0x863F88\n\tret");
}
/* Test 64f (USER 2026-12-19 20:27: "the tank can be pushed around in melee by heroes"; ArchNeo: "close range it spins"): K2Unit's hit
   reaction 0x585A20 (thiscall: hit direction, reaction action, delay; ret 0xC) turns a delayed reaction's unit to face the blow
   (vfunction18 FaceDirection) and, for "knocked into the air" (0x18), sets its facing and movement to the blow's direction - so
   every hero blow turned the tank and heavy ones slid it. The tank (character 76) has no hit reactions: answers 0 ("did not react",
   as the game does for a unit with +0x42 set). Damage is separate (unaffected). Every other unit as before. */
KT2 __attribute__((naked, used)) void tk_react(void)   /* 0x585A20, bytes 558bec83ec34 */
{
    __asm__("cmpl $76, 0x14(%ecx)\n\tje 2f\n\tcmpl $79, 0x14(%ecx)\n\tjne 1f\n2:\n\txorb %al, %al\n\tret $0xc\n"   /* + 79 Scorpion Catapult */
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x34, %esp\n\tpushl $0x585A26\n\tret");
}
