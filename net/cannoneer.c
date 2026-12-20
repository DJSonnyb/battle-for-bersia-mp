/* Dwarven Cannoneers (USER 2026-12-19 13:57 - 14:31; job 73 jobs_gen CNJOBS, character 77 eq.c nchars, scripts/tools/cannoneer).
   The dwarf officer's hand cannon on the Mortar's classes, like the Dwarf Battle Tank (tank.c, whose shared hooks also take
   character 77: the nine "drawn as the mortar man" tests, the model-switch request, the launch angle and the shell start).

   * Melee: K2MortarUnit asks to become the human sword soldier (character 2) when a blow lands / the troop orders it, and the mortar
     man (12) again after - a Cannoneer (unit +0x14 == 77) becomes its axe set 78 instead of 2 and 77 instead of 12 (tank.c tk_sw),
     so a dwarf skeleton only ever gets the dwarf's action files (CharInfo 77 model3 = K2UnitJob 77, preloaded).
   * The shot: launch 0.20 rad - random(10) / 50 (about 6 - 11 degrees: "fired straight at the enemy in front"), shell start 85 up
     and 30 ahead (the hand cannon's muzzle in the braced aim), the mortar's blast (250) and damage path (TroopInfo indirect 62 =
     2 x a mortar shell).
   * Teamwork = reload speed (USER 14:23 "teamwork is there for reload times"): the reload action 0x26 of C_DWARF_CANNONEER.K2A starts
     with SET_SPEED p0 = CN_SPD_MARK; cn_spd (0x82AC89, the K2A player's SET_SPEED decode: `cvtsi2ss xmm0,[edx+ecx+4]; divss xmm0,
     [100.0]`) turns that mark into 100 + 2 % per Teamwork level above 1 (troop skill table +0x1998: 12 x {id, level}), at most 200 %
     (Teamwork 51) - read from the troop on every machine, so the same everywhere. Every other SET_SPEED value is untouched. */
#define CN_SPD_MARK 7300
__attribute__((used)) float cn_ang KT2_D = 0.20f;
KT2 __attribute__((used, noinline)) int cn_speed_c(char *player)
{
    char *view = *(char **)(player + 0x3c), *u = view ? *(char **)(view + 0x10) : 0;
    if (!u || *(i32 *)(u + 0x14) != CN_CH) return 100;
    char *t = ((char *(TC *)(void *))0x488C50)(u);
    if (!t) return 100;
    int lv = 0;
    for (int i = 0; i < 12; i++) if (*(i32 *)(t + 0x1998 + 8 * i) == 4) { lv = *(i32 *)(t + 0x199C + 8 * i); break; }
    int s = 100 + 2 * (lv > 1 ? lv - 1 : 0);
    return s > 200 ? 200 : s;
}
KT2 __attribute__((naked, used)) void cn_spd(void)
{
    __asm__("movl 4(%edx,%ecx), %eax\n\tcmpl $7300, %eax\n\tjne 1f\n"
            "\tpushl %ecx\n\tpushl %edx\n\tpushl -0xb8(%ebp)\n\tcall cn_speed_c\n\taddl $4, %esp\n\tpopl %edx\n\tpopl %ecx\n"
            "1:\n\tcvtsi2ss %eax, %xmm0\n\tdivss 0x9887DC, %xmm0\n\tpushl $0x82AC97\n\tret");
}
