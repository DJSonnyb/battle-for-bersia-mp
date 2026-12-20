/* Thane (USER 2026-12-16 12:55: "a brand new hero (you have experience of doing this with E.Regnier) on the human side ... based on
   the battle harness dwarf look ... His name could be Thane ... using ruperts moveset ... He would be given Ruperts full player
   moveset and overall stats. Voice lines would have to use iddys for now"; 12:57 "you already gave hammers to the dwarves").

   Thane = a NEW character, CharInfo row TH_CH 74 (eq.c nchars): a copy of Rupert's row 36 (his stats) with its own model,
   K2UnitJob 73 = the dwarf body 34 + C_THANE.K2A (scripts/tools/dwarf_mauler_gen.py: all of Rupert's slots, his motions retargeted
   onto the dwarf skeleton - C_DWARF.SAF motions 31-50 after the Maulers' 17-30), and Rupert's class (factory case 36 by
   nch_case: K2PlayerRupert when a player leads him, K2Rupert otherwise). His look is the dwarf body's look 5 = C_HL_DH2
   (scripts/tools/thane_gen.py; eq.c ea_variants slot 1098), set on his army record (th_look). In the MP hero picker after Rupert
   (make_kuf.py HEROES); his descriptor (FindHeroProfileRecord) = Rupert's. Everything here is in section .kt2. */
#define TH_LOOK 5
/* Rupert's two class constructors pass character 0x24 to the unit base (`mov eax,[ebp+0x10]; push eax; push 0x24`): a new character
   that took Rupert's factory case (oa_fac set oa_char) keeps its own number - so its model (CharInfo row 74 -> K2UnitJob 73) is used */
KT2 __attribute__((naked)) void th_ctorP(void)   /* 0x4EEA76 K2PlayerRupert */
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $0x24, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x4EEA7C\n\tret");
}
KT2 __attribute__((naked)) void th_ctorR(void)   /* 0x4CC8D7 K2Rupert */
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $0x24, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x4CC8DD\n\tret");
}
/* his army record's leader look (+0x30) = TH_LOOK: every record of the army set led by character 74 (the hero record itself) */
KT2 void th_look(int set)
{
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2) return;
    void *vec = prof + 0x1dc + set * 0x3c + 0x30;
    int n = ((int (TC *)(void *))0x6B1D30)(vec);
    for (int i = 0; i < n; i++) {
        char *t = *((char **(TC *)(void *, int))0x554050)(vec, i);
        if (t && *(i32 *)(t + 0x28) == TH_CH) *(i32 *)(t + 0x30) = TH_LOOK;
    }
}
/* new army (as_create / Hero Battle hb_prep in make_kuf.py): the game's own army builder for hero 74 (= Rupert's descriptor), then the look */
KT2 void th_build(int set, int exp)
{
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof) return;
    ((void (TC *)(void *, int, int, int))0x71A7C0)(prof, set, TH_CH, exp);
    ea_variants();
    th_look(set);
    ls_log("Thane: army %d built (hero character %d, look %d)", set, TH_CH, TH_LOOK, 0);
}
/* his weapon (mauler.c hm_mesh -> here before eqr_fix): Rupert's hammers -> their dwarf-sized copies (E_DW_MAULER*, ids since the move: 42 -> 360,
   198 -> 361, 199 -> 362, 211 -> 363, 212 -> 364; the long axes 365-367 kept) in his left-hand slot 1, as Rupert holds them */
static volatile short th_ham[5][2] KT2_D = { { 42, 372 }, { 198, 361 }, { 199, 362 }, { 211, 363 }, { 212, 364 } };   /* 42: Rupert's first hammer
   -> Thane's War Hammer 372 (USER 15:19; was its dwarf copy) */
KT2 __attribute__((used)) void eqr_fix2(int ch, char *sl)
{
    /* 2026-12-16: our WeaponList ids moved from 314-337 (the game's K2CorpseList slots 314-348: corpse / distance meshes of the
       infantry, archers, orcs, dark elves, paladins, ogres, Encablossa - whichever loaded first took the slot) to 350-373; an item
       saved with an old id is translated here, for every character, before the per-character fixes */
    for (int k = 0; k < 3; k++) { i32 *mp = (i32 *)(sl + 4 + 12 * k); if (*mp >= 314 && *mp <= 337) *mp += 36; }
    if (ch != TH_CH) { eqr_fix(ch, sl); return; }
    int w = -1;
    for (int k = 0; k < 3 && w < 0; k++) {
        int m = *(i32 *)(sl + 4 + k * 12);
        for (int i = 0; i < 5; i++) if (m == th_ham[i][0] || m == th_ham[i][1]) w = th_ham[i][1];
        if ((m >= 365 && m <= 367) || m == 372 || m == 373) w = m;   /* the long axes; Thane's War Hammer (and its black copy) */
    }
    *(i32 *)(sl + 0x10) = w >= 0 ? w : 372; *(i32 *)(sl + 4) = -1;
}
/* a new army for hero `hero` in army set `set` (make_kuf.py as_create / hb_prep): the Encablossa (39) and Thane (74) have their own
   builders, every other hero the game's (0x71A7C0) */
KT2 void army_new(int set, int hero, int exp)
{
    if (hero == 39) { enca_build(set); return; }
    if (hero == TH_CH) { th_build(set, exp); return; }
    char *prof = ((char *(*)(void))0x4372D0)();
    if (prof) ((void (TC *)(void *, int, int, int))0x71A7C0)(prof, set, hero, exp);
}
/* his voice (USER 12:55 "use iddys for now"): K2TroopViewBase 0x862960 names the hero's cue list S_PLR_<hero> by a switch on
   character - 26..68 only, any other character none (0x862A17 `mov [ebp-0x118],0`). Character 74 -> S_PLR_THANE (Rupert's 32 cues
   over Iddy's dwarf takes in W_DWF_Report; scripts/tools/thane_voice.py), loaded from Data\SysVoice\<lang>\ as the others. */
__attribute__((used)) char th_sv[] KT2_D = "S_PLR_THANE";
KT2 __attribute__((naked, used)) void th_svoice(void)
{
    __asm__("cmpl $48, -0x11c(%ebp)\n\tjne 1f\n\tmovl $th_sv, -0x118(%ebp)\n\tjmp 2f\n"
            "1:\n\tmovl $0, -0x118(%ebp)\n2:\n\tpushl $0x862A21\n\tret");
}
/* his name where the game takes a hero's name from the hero descriptor's text id (FindHeroProfileRecord 0x58F890 rows: the
   "Select a Troop" / hero picker name, FUN_0071f600 -> 0x808AA0): Rupert's text 705 would say "Rupert" -> text id TH_TXT 59998,
   answered by eq.c tx_get (make_kuf.py herotab13 row 74, 59998, Rupert's bars 131589) */
__attribute__((used)) char th_nm[] KT2_D = "Thane";
__attribute__((used)) KT2 void th_name(char *out, char *cue)
{
    if (out) { int i = 0; for (; th_nm[i]; i++) out[i] = th_nm[i]; out[i] = 0; }
    if (cue) cue[0] = 0;
}
/* Test 58 (USER 2026-12-17 10:17: "in battle however thane still shows up as infantry rather than his name"; Iddy's video: his row in
   the Barracks troop list "Text Not Found"; "check your work for E.Regnier"): the hero name of a unit type, 0x6AACE0 (thiscall
   G 0xA75198, args type, variation; ret 8), is a jump table over the heroes 26..68 -> CharInfo name; any other type -> 0. Its
   callers then fall back: the battle / stage troop name 0x6AABD0 to the troop's JOB name ("Infantry" - Thane leads Infantry), the
   army record rebuild 0x6B33B4 (Barracks list, after rn_nm2) / the solo army fill 0x6B497E to nothing. Type 74 -> "Thane" here. */
KT2 __attribute__((naked, used)) void th_hname(void)   /* 0x6AACE0, bytes 558bec83ec0c */
{
    __asm__("cmpl $74, 4(%esp)\n\tjne 1f\n\tmovl $th_nm, %eax\n\tret $8\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $12, %esp\n\tpushl $0x6AACE6\n\tret");
}
/* Test 58b (USER 2026-12-17 17:21: "Thane still has text not found in barracks" - the troop list "Walter Lv.50" rows): the list
   (0x6FC1BA) takes the hero's name TEXT id from 0x706C70 (cdecl, unit type -> 700-710 by a switch over 26..68, else -1 ->
   "Text Not Found: -1"); 0x6DD970 (thiscall, same switch, default 617) is its twin. Type 74 -> TH_TXT 59998 (tx_get answers it
   "Thane" through 0x808AA0). */
KT2 __attribute__((naked, used)) void th_htxt(void)    /* 0x706C70, bytes 558bec83ec08 */
{
    __asm__("cmpl $74, 4(%esp)\n\tjne 1f\n\tmovl $59998, %eax\n\tret\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $8, %esp\n\tpushl $0x706C76\n\tret");
}
KT2 __attribute__((naked, used)) void th_htxt2(void)   /* 0x6DD970, bytes 558bec83ec0c (thiscall, ret 4) */
{
    __asm__("cmpl $74, 4(%esp)\n\tjne 1f\n\tmovl $59998, %eax\n\tret $4\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $12, %esp\n\tpushl $0x6DD976\n\tret");
}
/* USER 2026-12-16 14:52 ("he needs to be able to access the dwarf troop (normally heroes are stuck using infantry-knights although
   we unlocked paladins) so he can have an all dwarf troop behind him"): K2MenuTrpInfoAndBrck::ValidateJobChange 0x704640 keeps a
   hero's own troop (entry +0x5d 0) in its troop type (0x583F60(job) == entry +0x44: Infantry .. Knight) and checks the new job's
   three skill requirements. v57's job_pal (0x7047AC, make_kuf.py) lets job 6 (Paladin) through the type check; now it comes here:
   Thane's own troop (role +0x4c 0, character +0x28 74) may become Dwarves (job 56) - type check waived (skill requirements: Test 58 below)
   (Dwarf asks Melee 10 / skill 2 level 5 of a soldier troop; a hero troop's skills are the hero's) -> 0x7049BE "allowed".
   Every other troop / job: as before (Paladin -> the requirement loop 0x70480C; the rest -> the type check 0x7047B2).
   Test 58 (USER 2026-12-17 10:49: Holy or Frontal is the player's choice for Thane - Paladins or Dwarves): only the TYPE check is
   waived now; the Dwarves' skill requirements (Melee 10, Frontal 5) are checked like the Paladin's (-> 0x70480C, was 0x7049BE). */
/* USER 2026-12-19 20:06 (ArchNeo: "when you swap your leader troop job to paladins you cannot swap it back without resetting the
   troop's level"; USER: "Leader troop to paladins was only made possible in the mod ... currently once paladins are selected they
   cannot be reverted"): the job change sets the entry's troop type (+0x44) to the new job's (Paladin 14), so the type check then
   refuses Infantry / Heavy Infantry / Knights (type 0). A leader troop that is now Paladins (type 14) may go back to a type-0 job:
   the type check is waived, the job's own skill requirements still apply (0x70480C). (Thane's Dwarves map to type 0 already.)
   (Walter's own troop starts as Paladins: it may now take Knights / Infantry too.) */
KT2 __attribute__((used, noinline)) int th_jobok(char *menu, int job)
{
    char **e = ((char **(TC *)(void *, int))0x554050)(*(void **)(menu + 0x4c0), *(i32 *)(menu + 0x4e0));
    if (!e || !*e) return 0;
    if (job == DW_JOB) return *(i32 *)(*e + 0x4c) == 0 && *(i32 *)(*e + 0x28) == TH_CH;
    int (*ty)(int) = (int (*)(int))0x583F60, cur = *(i32 *)(*e + 0x44);
    return ty(job) == 0 && cur == ty(6);   /* Infantry, Heavy Infantry, Knights (type 0; Dwarves map to it too) from Paladins (14) */
}
KT2 __attribute__((naked, used)) void th_jobpal(void)   /* 0x7047AC (via job_pal) - edx free */
{
    __asm__("cmpl $6, -0x158(%ebp)\n\tje 1f\n"
            "\tpushal\n\tpushl -0x158(%ebp)\n\tpushl -0x150(%ebp)\n\tcall th_jobok\n\taddl $8, %esp\n\tmovl %eax, 28(%esp)\n\tpopal\n"
            "\ttestl %eax, %eax\n\tjnz 1f\n"
            "\tmovl -0x158(%ebp), %edx\n\tpushl $0x7047B2\n\tret\n"
            "1:\n\tpushl $0x70480C\n\tret");
}
/* the game's new-army builder 0x71A7C0 (thiscall: army set, hero, exp) picks the army by a switch on the hero (26..68); Thane (74)
   fell to the default = no troops but his own. Its switch copy ([ebp-0xf8], set at 0x71A8A6) takes Rupert's 36 for him -> the
   human army (8 troops, human leaders); the case still builds the hero troop from [ebp+0xc] = 74. */
KT2 __attribute__((naked, used)) void th_bswitch(void)
{
    __asm__("movl 0xc(%ebp), %edx\n\tcmpl $74, %edx\n\tjne 1f\n\tmovl $36, %edx\n1:\n\tmovl %edx, -0xf8(%ebp)\n\tpushl $0x71A8AF\n\tret");
}
/* ---- USER 2026-12-16 14:52: Thane's Y = a CHARGED jump smash ("the jump smash animation which is a part of his combos ...
   duplicate it onto Y but as charged jump smash ... the longer you charge the jump attack the more AOE damage it does and the
   wider the impact - a good reference ... the ogre jump attack either by an officer assist or urukubarrs jump attack smash").
   Y still runs Rupert's own code (K2PlayerRupert vfunction81 -> 0x4EFAD0: 50 SP, action 0x31); C_THANE.K2A action 0x31 is the
   combo finisher 0x27's jump smash (Rupert motion 24) rebuilt by scripts/tools/dwarf_mauler_gen.py thane_y():
     f1  unit event 0x40          charge reset
     f5-6 crouch: dust, rumble, a holy glow on the hammer hand
     f7  JUMP_TO_FRAME 5, conditional -> the unit is asked message 0x43: here YES while Y is held (pad bit 2) and the charge
         has not reached TH_LOOPS; each yes = one loop of 2 frames (the charge); release (or full) -> the jump goes on
     f24 landing: a centre blow (type 11) + the SPLASH (type 1, as the ogre officer's ground blow), unit event 0x41 -> the
         impact effects sized by the charge
   No combo window (no unit event 0) -> Rupert's 80-SP follow-up 0x32 never chains from it.
   K2PlayerRupert's vtable (0x98F7C4, Rupert and Thane only): OnMessage (slot 4, 0x4EF830) -> th_onmsg, unit events (slot 82,
   0x4EF660) -> th_uev; both do Rupert's as before for every other unit / action. Deterministic: the pad bits come through the
   command queue on every PC; the charge is per unit. */
#define TH_Y 0x31
#define TH_LOOPS 48                 /* full charge: 48 loops x 2 frames = 96 updates at 30 a second, about 3.2 s (USER 15:17 "at least 3 seconds") */
#define TH_R0 110.0f                /* splash radius: uncharged ... */
#define TH_R1 300.0f                /* ... full (the ogre officer's ground blow, Urukubarr's special 230) */
static struct { char *u; int n; } th_cg[8] KT2_D;
static int th_cgi KT2_D;
KT2 __attribute__((noinline)) static int *th_charge(char *u)
{
    for (int i = 0; i < 8; i++) if (th_cg[i].u == u) return &th_cg[i].n;
    int i = th_cgi++ & 7; th_cg[i].u = u; th_cg[i].n = 0; return &th_cg[i].n;
}
KT2 __attribute__((noinline)) static int th_yheld(char *u)
{
    char *pl = *(char **)(u + 0x34);
    if (!pl) return 0;
    unsigned char *pad = ((unsigned char *(TC *)(void *))0x4EE6F0)(pl);
    return pad && (pad[0xc] & 4);
}
typedef int (TC *th_om_t)(char *, int, int, int, int, void *);
KT2 __attribute__((used)) TC int th_onmsg(char *u, int kind, int msg, int a, int b, void *p)
{
    if (*(i32 *)(u + 0x18) == TH_CH && *(i32 *)(u + 0xc) == TH_Y) {
        if (msg == 0x43) {
            int *n = th_charge(u);
            if (*n < TH_LOOPS && th_yheld(u)) { (*n)++; return 1; }
            return 0;
        }
        if (msg == 0x33 && p) {                               /* MELEE_HIT {type, damage, ahead, side, radius, push, flinch} */
            i32 h[7]; for (int i = 0; i < 7; i++) h[i] = ((i32 *)p)[i];
            float c = (float)*th_charge(u) / (float)TH_LOOPS, *f = (float *)h;
            if (h[0] == 1) { f[1] *= 1.0f + 1.5f * c; f[4] = TH_R0 + (TH_R1 - TH_R0) * c; }   /* the splash: x2.5 damage, 300 wide */
            else f[1] *= 1.0f + 1.0f * c;                                                   /* the centre blow: x2 */
            return ((th_om_t)0x4EF830)(u, kind, msg, a, b, h);
        }
    }
    return ((th_om_t)0x4EF830)(u, kind, msg, a, b, p);
}
/* one particle at `ahead` units in front of the unit's model, scaled (the same build as the K2A EFFECT spawn 0x82B8C0: scale x
   offset x model world matrix 0x880810(anim player = view +8), then the particle list [0xA75BC4] 0x87A470) */
KT2 __attribute__((noinline)) static void th_fx(char *u, int id, float scale, float ahead)
{
    char *view = *(char **)(u + 4), *pl = view ? *(char **)(view + 8) : 0;
    void *ptl = *(void **)0xA75BC4;
    if (!pl || !ptl) return;
    float *W = ((float *(TC *)(void *))0x880810)(pl), L[16], M[16];
    for (int i = 0; i < 16; i++) L[i] = 0;
    L[0] = L[5] = L[10] = scale; L[15] = 1; L[14] = ahead;            /* row-major (D3DX): translation in the last row */
    for (int r = 0; r < 4; r++) for (int c = 0; c < 4; c++) {
        float s = 0; for (int k = 0; k < 4; k++) s += L[r * 4 + k] * W[k * 4 + c]; M[r * 4 + c] = s;
    }
    ((void *(TC *)(void *, int, int, int, float *, int))0x87A470)(ptl, id, 0, 0, M, 0);
}
typedef int (TC *th_ue_t)(char *, int, int, int);
KT2 __attribute__((used)) TC int th_uev(char *u, int code, int p1, int p2)
{
    if (*(i32 *)(u + 0x18) == TH_CH) {
        if (code == 0x40) { *th_charge(u) = 0; return 1; }
        if (code == 0x41) {                                   /* landing: effects as wide as the splash */
            float c = (float)*th_charge(u) / (float)TH_LOOPS, r = TH_R0 + (TH_R1 - TH_R0) * c;
            th_fx(u, 144, r / 150.0f, 40.0f);                 /* KUF2_PTL_SHOCKWAVE (the ShockWave ability's ring) */
            th_fx(u, 17, 0.8f + 0.7f * c, 40.0f);             /* EXPLOSION_SOIL */
            if (c > 0.5f) th_fx(u, 61, 1.2f + 1.3f * c, 40.0f);   /* DUST_LARGE */
            return 1;
        }
    }
    return ((th_ue_t)0x4EF660)(u, code, p1, p2);
}
