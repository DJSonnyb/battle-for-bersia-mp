/* USER 2026-12-19 16:08 (Iddy's stream, Test 64b): "neither of them were firing their projectiles" - the Dwarf Battle Tank "turns
   to its side to try and shoot ... still doesn't fire at all", the Dwarven Cannoneers "replay their animations very quickly ...
   they don't aim, they don't shoot".

   1. md_dir (0x4FDFF5, K2MortarTroop "deploy all" 0x4FDF20): the troop's deploy direction (+0x1AB8) is the direction to the target
      turned by ~93 degrees (cos -0.052 / sin 0.998 at 0x990918 / 0x99090C) - the mortar man stands side-on to his target and the
      mortar he sets down beside him fires past his shoulder. Every soldier of the troop then faces that way (K2MortarUnit 0x501270
      -> vfunction18 0x501220 -> FaceDirection). The tank and the Cannoneers fire straight ahead, so for a troop of job 72 / 73 the
      deploy direction is the target direction itself. Every other troop is untouched.
   2. Diagnostics (KUF_netlog.txt, at most MDG_MAX lines a game): for characters 76 / 77 every mortar-unit request (deploy 0x501270,
      reload 0x501350, fire 0x501390, pack 0x5013D0), every action change (K2MortarUnit::vfunction14 0x501940), the view's shot
      event (0x855E52, a shell only when the unit is in action 0x27), and the troop state machine of job 72 / 73 troops (0x4FDA00,
      state +0x1AB0: 0 idle, 1 wait, 2 deploy ordered / waiting for every soldier to aim, 3 wait, 4 reload ordered, 5 wait, 6 fire
      ordered, 7 cool-down). Unit fields: +0x0C action, +0x10 state, +0x138 moving, +0x139 at its deploy spot, +0x13C spot. */
#define MDG_MAX 600
__attribute__((used, section(".ktext_d"))) int md_n;
__attribute__((used, section(".ktext_d"))) char *md_tp[8];
__attribute__((used, section(".ktext_d"))) int md_ts[8];
__attribute__((used, section(".ktext_d"))) u32 md_last[64];
__attribute__((used, section(".ktext_d"))) u32 md_ra;   /* who called SetAction (md_act) */
KT2 __attribute__((used, noinline)) void md_unit(int what, char *u, int arg)
{
    if (!u || md_n >= MDG_MAX) return;
    int ch = *(i32 *)(u + 0x14);
    if (ch != TK_CH && ch != CN_CH && ch != SC_CH) return;
    /* the unit update asks again every tick while nothing changes (pack while idle at its spot, deploy while walking back):
       one line per change of (unit, request, action, state, flags) */
    u32 sig = (u32)u ^ ((u32)what << 24) ^ ((u32)*(i32 *)(u + 0x0C) << 16) ^ ((u32)*(i32 *)(u + 0x10) << 8) ^ (*(unsigned char *)(u + 0x138) << 4)
              ^ (*(unsigned char *)(u + 0x139) << 5) ^ ((u32)arg << 12);
    int slot = ((((u32)u >> 4) & 7) << 3) | (what & 7);
    if (what != 5 && what != 6 && md_last[slot] == sig) return;
    if (what == 5 && arg == *(i32 *)(u + 0x0C)) return;   /* Test 64f: a repeat of the action it is in (the pack asked every tick) - no line */
    md_last[slot] = sig;
    md_n++;
    float dx = *(float *)(u + 0x44) - *(float *)(u + 0x13C), dz = *(float *)(u + 0x48) - *(float *)(u + 0x140);
    char *t = *(char **)(u + 0x30);
    char s[200];
    SPRINTF(s, "mortar diag: unit %04x char %d/%d %s %d | action 0x%x state %d moving %d at-spot %d spot-dist %d troop-state %d from %x",
            (int)((u32)u & 0xFFFF), ch, *(i32 *)(u + 0x18), what == 1 ? "deploy request" : what == 2 ? "reload request" : what == 3 ? "fire request" : what == 4 ? "pack request" : what == 5 ? "action ->" : what == 7 ? "free to move (0x47)" : what == 8 ? "planted (0x48)" : "shot event", arg, *(i32 *)(u + 0x0C), *(i32 *)(u + 0x10),
            *(unsigned char *)(u + 0x138), *(unsigned char *)(u + 0x139), (int)(dx * dx + dz * dz), t ? *(i32 *)(t + 0x1AB0) : -1, what == 5 ? (int)md_ra : 0);
    ls_log("%s", (int)s, 0, 0, 0);
}
KT2 __attribute__((used, noinline)) void md_troop(char *t)
{
    if (!t || md_n >= MDG_MAX) return;
    int job = *(i32 *)(t + 0x1890);
    if (job != 72 && job != 73 && job != 74) return;
    int st = *(i32 *)(t + 0x1AB0), k, fr = -1;
    for (k = 0; k < 8; k++) { if (md_tp[k] == t) break; if (!md_tp[k] && fr < 0) fr = k; }
    if (k == 8) { if (fr < 0) fr = 0; k = fr; md_tp[k] = t; md_ts[k] = -99; }
    if (md_ts[k] == st) return;
    md_ts[k] = st; md_n++;
    ls_log("mortar diag: troop %04x job %d state -> %d (timer %d)", (int)((u32)t & 0xFFFF), job, st, *(i32 *)(t + 0x1AA0));
}
KT2 __attribute__((used, noinline)) void md_view(char *v) { if (v) md_unit(6, *(char **)(v + 0x10), 0); }
#define MD_ENTRY(name, what, frame, back) \
    KT2 __attribute__((naked, used)) void name(void) { \
        __asm__("pushal\n\tpushl 36(%esp)\n\tpushl %ecx\n\tpushl $" #what "\n\tcall md_unit\n\taddl $12, %esp\n\tpopal\n" \
                "\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $" #frame ", %esp\n\tpushl $" #back "\n\tret"); }
MD_ENTRY(md_dep, 1, 0x14, 0x501276)
MD_ENTRY(md_rel, 2, 0x08, 0x501356)
MD_ENTRY(md_fir, 3, 0x08, 0x501396)
MD_ENTRY(md_pak, 4, 0x08, 0x5013D6)
/* Test 64d: SetAction also notes its caller (the return address) - "from" in the log */
KT2 __attribute__((naked, used)) void md_act(void)
{
    __asm__("pushal\n\tmovl 32(%esp), %eax\n\tmovl %eax, md_ra\n\tpushl 36(%esp)\n\tpushl %ecx\n\tpushl $5\n\tcall md_unit\n\taddl $12, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x18, %esp\n\tpushl $0x501946\n\tret");
}
/* 3. Test 64d - FIRING. ArchNeo's 64c netlog: every soldier finished his deploy (0x24 -> 0x25) and was knocked straight back to
   idle; every reload / fire order arrived with the soldier still "moving" (+0x138 = 1) and was refused, since K2MortarUnit takes
   reload / fire (0x501A20) only once planted (+0x138 = 0, set with his spot by unit message 0x48 in 0x501750; 0x47 frees him).
   The game plants the mortar man from his deploy motion: K2A op 0x0B (hide mesh) -> K2 event dispatcher 0x82B332 -> view message
   0x48 -> K2MortarUnitView 0x855CC0, which on the SECOND hide of a deploy sets down the ground mortar object and only then
   forwards 0x48 to the unit (0x48D160 -> unit vfunction 0x10); op 0x0A (show mesh) in the pack -> 0x47 -> the ground mortar is
   lifted and 0x47 forwarded. The tank and the Cannoneers had no such events, so they were never planted.
   Now their K2As carry one hide in the deploy and one show in the pack (tank_gen / cannoneer_gen), and for characters 76 / 77
   this hook at 0x855CD9 (`cmp [ebp-0x24],0x47; je 0x855DDC`) forwards 0x47 / 0x48 straight to the unit as the game does
   (same arguments) and skips the view's own handling - no ground mortar, no mesh change. Everyone else is untouched. */
KT2 __attribute__((naked, used)) void md_vmsg(void)
{
    __asm__("movl -0x20(%ebp), %eax\n\tmovl 0x10(%eax), %eax\n\ttestl %eax, %eax\n\tjz 2f\n"
            "\tcmpl $76, 0x14(%eax)\n\tje 1f\n\tcmpl $79, 0x14(%eax)\n\tje 1f\n\tcmpl $77, 0x14(%eax)\n\tjne 2f\n"   /* + 79 Scorpion Catapult */
            "1:\n\tmovl -0x24(%ebp), %ecx\n\tcmpl $0x47, %ecx\n\tje 3f\n\tcmpl $0x48, %ecx\n\tjne 2f\n"
            "3:\n\tpushal\n\tpushl $0\n\tpushl %eax\n\tsubl $0x40, %ecx\n\tpushl %ecx\n\tcall md_unit\n\taddl $12, %esp\n\tpopal\n"
            "\tpushl $0\n\tpushl $0\n\tpushl $0\n\tpushl %ecx\n\tpushl 8(%ebp)\n\tpushl %eax\n\tmovl -0x20(%ebp), %ecx\n"
            "\tmovl $0x48D160, %edx\n\tcall *%edx\n\tpushl $0x855F80\n\tret\n"
            "2:\n\tcmpl $0x47, -0x24(%ebp)\n\tjne 4f\n\tpushl $0x855DDC\n\tret\n"
            "4:\n\tpushl $0x855CE3\n\tret");
}
KT2 __attribute__((naked, used)) void md_tsm(void)   /* 0x4FDA00 troop state machine entry, ecx = troop */
{
    __asm__("pushal\n\tpushl %ecx\n\tcall md_troop\n\taddl $4, %esp\n\tpopal\n"
            "\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x28, %esp\n\tpushl $0x4FDA06\n\tret");
}
KT2 __attribute__((naked, used)) void md_shot(void)   /* 0x855E52 `mov edx,[ebp-0x20]; mov ecx,[edx+0x10]` (message 0x4B) */
{
    /* USER 2026-12-20: Scorpion Catapult (79) - p0 0 = the stomp's Shock Wave (scorpcat.c sc_wave_c), p0 1 = its end (consumed);
       only p0 -1 (the throw) goes on to the shot */
    __asm__("pushal\n\tpushl -0x20(%ebp)\n\tcall md_view\n\taddl $4, %esp\n\tpopal\n"
            "\tmovl -0x20(%ebp), %edx\n\tmovl 0x10(%edx), %ecx\n\ttestl %ecx, %ecx\n\tjz 9f\n\tcmpl $79, 0x14(%ecx)\n\tjne 9f\n"
            "\tcmpl $0, 0x10(%ebp)\n\tjl 9f\n\tjne 8f\n\tpushal\n\tpushl %ecx\n\tcall sc_wave_c\n\taddl $4, %esp\n\tpopal\n"
            "8:\n\tpushl $0x855F5D\n\tret\n"
            "9:\n\tpushl $0x855E58\n\tret");
}
/* 1. 0x4FDFF5 `mov eax,[ebp-4]; add eax,0x1AB8` (then the normalise call): troop = [ebp-4], target direction = [ebp-0x20] / [ebp-0x1C] */
KT2 __attribute__((naked, used)) void md_dir(void)
{
    __asm__("movl -4(%ebp), %eax\n\tcmpl $72, 0x1890(%eax)\n\tje 1f\n\tcmpl $74, 0x1890(%eax)\n\tje 1f\n\tcmpl $73, 0x1890(%eax)\n\tjne 2f\n"   /* + 74 Scorpion Catapult (it throws straight ahead) */
            "1:\n\tmovl -0x20(%ebp), %ecx\n\tmovl %ecx, 0x1AB8(%eax)\n\tmovl -0x1C(%ebp), %ecx\n\tmovl %ecx, 0x1ABC(%eax)\n"
            "2:\n\taddl $0x1AB8, %eax\n\tpushl $0x4FDFFD\n\tret");
}

/* Test 64g (USER 2026-12-19 21:32: the Spellswords "had an element" yet Elemental Assault shows an X): K2Troop::UseAbility (0x560470,
   request {ability id, ...}) refuses at three places - (1) 0x5604AD: the troop class says no or the ability is not in the battle
   troop's list (+0x19F8, 8 ids, 0x55EAB0); (2) 0x5604E6: status 6 is on and the ability is of the blocked kind (0x48C690);
   (3) 0x560699: the player would not pay for it (SP). The code shows no reason for Elemental Assault (AbilityInfo row 20 = Elemental
   Boost's with id 20, requirement "any elemental 1" checked as the game's 0x6AC8D0) - so each refusal is now written to the netlog:
   which check, the troop's job, the ability, the troop's list. At most AB_MAX lines a game. Behaviour unchanged. */
#define AB_MAX 60
__attribute__((used, section(".ktext_d"))) int ab_n;
KT2 __attribute__((used, noinline)) void ab_diag(int why, char *t, i32 *req)
{
    if (ab_n >= AB_MAX || !t || !req) return;
    ab_n++;
    i32 *l = (i32 *)(t + 0x19F8);
    char s[200];
    SPRINTF(s, "ability refused (%s): troop job %d ability %d | troop's list %d %d %d %d %d %d %d %d", why == 1 ? "not in list / class" : why == 2 ? "status 6" : why == 4 ? "SP, instant" : "SP",
            *(i32 *)(t + 0x1890), req[0], l[0], l[1], l[2], l[3], l[4], l[5], l[6], l[7]);
    ls_log("%s", (int)s, 0, 0, 0);
}
#define AB_SITE(name, why) \
    KT2 __attribute__((naked, used)) void name(void) { \
        __asm__("pushal\n\tpushl 8(%ebp)\n\tpushl -4(%ebp)\n\tpushl $" #why "\n\tcall ab_diag\n\taddl $12, %esp\n\tpopal\n" \
                "\txorb %al, %al\n\tpushl $0x56079F\n\tret"); }
AB_SITE(ab_f1, 1)
AB_SITE(ab_f2, 2)
AB_SITE(ab_f3, 3)
AB_SITE(ab_f4, 4)   /* Test 64g (07:09): the instant abilities' SP refusal 0x560579 (Elemental Boost / Assault are instant) */
/* the troop command check (mauler.c ai_ea) turning down ability 20 */
KT2 __attribute__((used, noinline)) void ab_cmd(char *t)
{
    if (ab_n >= AB_MAX) return;
    ab_n++;
    ls_log("ability 20 refused by the troop command check: troop job %d", t ? *(i32 *)(t + 0x1890) : -1, 0, 0, 0);
}
