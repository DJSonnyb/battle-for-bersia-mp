/* Test 53 (USER 2026-12-15): Heavy Maulers (job 67, soldier character 70 = eq.c nchars, K2UnitJob 69 = C_HUMAN_MAULER.K2A).

   hm_mesh (0x6BB788, ResolveUnitEquipmentSlots 0x6BB730(character, job, slots), the one place every unit model of a battle gets
   its equipment meshes - PrepareMissionTroopResources 0x6B9260 -> 0x6BB010 -> here, the slots filled in place): a slot's mesh
   comes from the troop's ITEM first and from the K2A's default equipment word only when the item gives none (codex k2a 2).
   Items reach the slots by their item type's hand column (ApplyUnitEquipmentAndModifiers 0x6B5250: 0 right, 1 left, -1 back;
   bows / magic swap 0 and 1). Before slot 0 is resolved, eqr_fix rearranges the meshes of two characters:
   - 70 Heavy Mauler: Rupert's hammer (item type 54, hand 1) is in slot 1; its look goes to slot 0 as the scaled copy
     (hm_map, WeaponList 303-307), slot 1 is emptied. Test 53 (published) swapped slot 0 only, so the Barracks look was ignored
     (always the K2A's 303) - fixed in Test 54.
   - 9 Javelineer (Test 54): the spear item (type 5, hand 0) is in slot 0; its look goes to slot 1 as the javelin (12 -> 308,
     169 -> 309; anything else -> 308), slot 0 is emptied so the K2A word gives the sword (as the archer's sword).
   Replaces `mov edx,[ebp+0x10]; cmp [edx+4],0; jne`.

   jv_pool (0x691460, K2ProjectilePool ctor case 0 `push 0x13` = the arrow mesh E_HU_AR_R for every K2Arrow): a Javelineer
   troop's arrow pool (pool +0 = the troop, troop +0x1890 = its job) flies the javelin 310 instead.

   wc_act (0x4842DF, KufAbility_Enrage::Activate `push 7; mov ecx,[ebp-0x20]; call 0x4887C0`): Enrage takes its heal % from
   AbilityInfo row 7, hard-coded; it now reads the row it was cast with ([request] = ability id; Enrage itself is row 7 = same
   value), so War Cry (row 14, which the ability factory sends to Enrage's case - jump table 0x48C57C entry 14, patch script)
   heals 15 %. A War Cry cast also starts the troop's damage cry (net.c wc_start, troop = [request + 4]).

   wc_upd (call 0x49A790 at 0x55FCC7, K2Troop update -> TroopBuffTracker::Update, ecx = status object, [ecx] = troop): after the
   update recomputed the attack factor, net.c wc_tick adds the cry's +10 %. */
KTEXT int hm_map(int m)
{
    /* Test 55 (USER 2026-12-15 14:11, Iddy): + the Knight's two-handed axe look 163 (E_HU_2S2_R) -> its turned, x1.2 copy 311
       (E_HS_MAULER_AX), offered to the Maulers by eq.c eq_fill as a sixth look of their hammer item */
    static volatile short tb[8][2] __attribute__((section(".ktext_d")))   /* volatile: no jump tables in the full .rodata */ = { { 42, 303 }, { 198, 304 }, { 199, 305 }, { 211, 306 }, { 212, 307 }, { 163, 311 }, { 151, 312 }, { 171, 313 } };   /* + USER 14:22 the dwarf axes long-handled */
    for (int i = 0; i < 8; i++) if (m == tb[i][0] || m == tb[i][1]) return tb[i][1];
    return -1;
}
KTEXT void eqr_fix(int ch, char *sl)
{
    i32 *m0 = (i32 *)(sl + 4), *m1 = (i32 *)(sl + 0x10);
    if (ch == 70) {
        int m = hm_map(*m1);
        if (m < 0) m = hm_map(*m0);
        *m0 = m; *m1 = -1;
    } else if (ch == 72) {   /* Test 55: Sergeant Spearmen - spear look -> its short copy, shield look -> its big copy (else the K2A's) */
        int a = *m0, b = *m1;
        /* WeaponList ids of our meshes moved +36 (2026-12-16: 314-337 were the K2CorpseList slots 314-348) - eqr_fix2 translates old ones */
        *m0 = a == 12 || a == 350 ? 350 : a == 169 || a == 351 ? 351 : -1;
        *m1 = b == 10 || b == 352 ? 352 : b == 172 || b == 353 ? 353 : b == 173 || b == 354 ? 354 : -1;
        /* USER 15:12 "any other shield looks": the hero shields E_HS_TM2-6_L (130, 247-250; eq.c SH_MARK items) -> 355-359 */
        if (b == 130 || b == 355) *m1 = 355; else if (b >= 247 && b <= 250) *m1 = 356 + b - 247; else if (b >= 356 && b <= 359) *m1 = b;
        /* USER 15:47: Walter's shields 287 / 297 / 299 / 301 -> 368-371 */
        else if (b == 287 || b == 368) *m1 = 368; else if (b == 297 || b == 369) *m1 = 369; else if (b == 299 || b == 370) *m1 = 370;
        else if (b == 301 || b == 371) *m1 = 371;
    } else if (ch == 73) {   /* Test 55 (USER 15:12): Dwarf with Rupert's moves - the hammer / long axe (360-367) to slot 0 (the K2A's
                                left-hand slot, as Rupert holds it), the other hand emptied; the back slot kept */
        i32 *m2 = (i32 *)(sl + 0x1C); int w = -1;
        if (*m0 >= 360 && *m0 <= 367) w = *m0; else if (*m1 >= 360 && *m1 <= 367) w = *m1; else if (*m2 >= 360 && *m2 <= 367) { w = *m2; *m2 = -1; }   /* (were 324-331) */
        *m0 = w; *m1 = -1;
    } else if (ch == 75) {   /* Arein High Knights (USER 2026-12-16): Gerald's sword item (type 51) - his blades 27 / 197 / 201 / 202 sit
                                on his BoxBone20, which the male elf does not have -> their copies re-seated on the hand 375-378; the
                                Arein greatsword 374 (eq.c HS_MARK) and the copies kept; anything else (an army made before) -> 374.
                                Into slot 0 (the K2A's word: Bip01 R Hand), the slot it came from emptied */
        int w = -1;
        for (int k = 0; k < 3 && w < 0; k++) {
            i32 *mp = (i32 *)(sl + 4 + 12 * k); int m = *mp;
            w = m == 27 ? 375 : m == 197 ? 376 : m == 201 ? 377 : m == 202 ? 378 : m >= 374 && m <= 378 ? m : -1;
            if (w >= 0) *mp = -1;
        }
        *m0 = w >= 0 ? w : 374;
    } else if (ch == 77 || ch == 78) {   /* Dwarven Cannoneers (cannon / axe sets): the Dwarven Cannon item (type 45 -> slot 2) picks the
                                            cannon look - eq.c CN_MARK items 382-387 (hand) / 388-393 (back), the game's 174 / our 381.
                                            The cannon set shows the hand mesh in slot 0 (its K2A: R Hand, shown while deployed), both
                                            sets the back copy in slot 2; no cannon item = the game's cannon. The axe set's axes stay. */
        i32 *m2 = (i32 *)(sl + 0x1C); int h = 174;
        for (int k = 0; k < 3; k++) {
            int m = *(i32 *)(sl + 4 + 12 * k);
            if (m >= 382 && m <= 387) h = m; else if (m >= 388 && m <= 393) h = m - 6;
        }
        *m2 = h == 174 ? 381 : h + 6;
        if (ch == 77) { *m0 = h; *m1 = -1; }
    } else if (ch == 9) {
        int m = *m0;
        if (m <= 0 || m == 9) m = *m1;
        *m1 = m == 169 || m == 309 ? 309 : 308;
        *m0 = -1;
    }
}
KTEXT __attribute__((naked)) void hm_mesh(void)
{
    __asm__("movl 0x10(%ebp), %edx\n\tcmpl $0, -8(%ebp)\n\tjne 1f\n"
            "\tpushl %edx\n\tpushl %edx\n\tpushl 8(%ebp)\n\tcall eqr_fix2\n\taddl $8, %esp\n\tpopl %edx\n"
            "1:\n\tcmpl $0, 4(%edx)\n\tjne 2f\n\tpushl $0x6BB791\n\tret\n2:\n\tpushl $0x6BB79B\n\tret");
}
KTEXT __attribute__((naked)) void jv_pool(void)
{
    __asm__("movl -0x14(%ebp), %eax\n\tmovl (%eax), %eax\n\tmovl $0x13, %ecx\n\ttestl %eax, %eax\n\tjz 1f\n"
            "\tcmpl $68, 0x1890(%eax)\n\tjne 1f\n\tmovl $310, %ecx\n1:\n\tpushl %ecx\n\tmovl -0x10(%ebp), %ecx\n"
            "\tpushl $0x691465\n\tret");
}
KTEXT __attribute__((naked)) void wc_act(void)
{
    __asm__("movl 8(%ebp), %ecx\n\tmovl (%ecx), %eax\n\tpushl %eax\n\tcmpl $14, %eax\n\tjne 1f\n"
            "\tpushal\n\tpushl 4(%ecx)\n\tcall wc_start\n\taddl $4, %esp\n\tpopal\n"
            "1:\n\tmovl -0x20(%ebp), %ecx\n\tpushl $0x4842E9\n\tpushl $0x4887C0\n\tret");
}
KTEXT __attribute__((naked)) void wc_upd(void)
{
    __asm__("pushl %ecx\n\tpushl $1f\n\tpushl $0x49A790\n\tret\n1:\n\tpopl %ecx\n"
            "\tpushal\n\tpushl %ecx\n\tcall wc_tick\n\taddl $4, %esp\n\tpopal\n\tret");
}

/* Test 55 (USER 2026-12-15: the Elf Rangers get the Dark Elf archers' Elemental Boost + Tree of Healing, "if you're able to change
   the effect color to a blue hue then do so"): the tree is effect script 21 (data\fx\HealingTree.fxb). A blue copy
   (assets/fx HealingTreeB.fxb + its blue ramps, scripts/tools/bluetree_gen.py) is loaded as script id 31 (the script table is
   std::array<int, 40>, the game uses 0-30) right before the game loads 21 (mission loader 0x6BC750: only when a troop in the
   mission has Tree of Healing), and an Elf Ranger troop's (job 65) tree plays 31 (KufAbility_HealingTree::Init 0x483E40,
   ability +0x24 = the casting troop). Every other tree (Dark Elves, Arein's own) plays 21 as before.
   USER 2026-12-16 18:07: the Arein High Knights' (job 71) tree is blue too.
   ht_load replaces the call 0x5E2250 at 0x6BCBEA (stdcall 5 args, ecx = the effect manager); ht_cast replaces
   `push 0x15; mov ecx,[0xA75100]` at 0x483F1A. */
KTEXT __attribute__((naked)) void ht_load(void)
{
    __asm__("pushl %ecx\n\tpushl $0\n\tpushl $31\n\tpushl $1f\n\tpushl $0x4E5\n\tpushl $1\n\tmovl 0xA75100, %ecx\n"
            "\tpushl $2f\n\tpushl $0x5E2250\n\tret\n2:\n\tpopl %ecx\n\tpushl $0x5E2250\n\tret\n"
            "1:\n\t.asciz \"data\\\\fx\\\\HealingTreeB.fxb\"");
}
KTEXT __attribute__((naked)) void ht_cast(void)
{
    __asm__("movl -0x14(%ebp), %eax\n\tmovl 0x24(%eax), %eax\n\tmovl $0x15, %edx\n\ttestl %eax, %eax\n\tjz 1f\n"
            "\tcmpl $65, 0x1890(%eax)\n\tje 2f\n\tcmpl $71, 0x1890(%eax)\n\tjne 1f\n2:\n\tmovl $31, %edx\n1:\n\tpushl %edx\n\tmovl 0xA75100, %ecx\n\tpushl $0x483F22\n\tret");
}
/* Test 55 (USER 2026-12-15): Elemental Assault for the Spellswords (job 69) - "Elemental boost id suggest 75%". The troop status
   setter (0x49A530, status 7 = Elemental Boost, case 0x49A6FB) sets the attack bonus +0x5C to the constant 0.5 (0x989034) at
   0x49A711 `movss xmm0,[0x989034]`; the attack factor is 1 + curse + this (TroopBuffTracker::Update 0x49A790). ea_mod loads 0.75
   instead when the status object's troop ([status] = the troop, eax = status here) is a Spellsword troop; everyone else 0.5.
   ecx / edx are reloaded by the game after 0x49A719. */
KTEXT __attribute__((naked)) void ea_mod(void)
{
    __asm__("movss 0x989034, %xmm0\n\tmovl (%eax), %ecx\n\ttestl %ecx, %ecx\n\tjz 1f\n\tcmpl $69, 0x1890(%ecx)\n\tjne 1f\n"
            "\tmovl $0x3F400000, %edx\n\tmovd %edx, %xmm0\n1:\n\tpushl $0x49A719\n\tret");
}
/* Test 55 (USER 2026-12-15 13:45: "AI enemy d.elf archers use elemental boost so you could do the same check for the
   spellswords"): computer troops cast what their AI list names (AI_SET_ABILITY_PARAM -> AI body +0x2C, FUN_00573600 USE_ABILITY);
   the dark elves' custom / random battle lists name ELEMENTAL_BOOST (16) - which the Spellswords do not own (theirs is 20, and
   the game always refuses 20 there, check `cmp [body+0x2C],0x14`). ai_ea replaces that check (0x573632): a Spellsword troop's
   16 becomes 20 in its own AI body (each troop has a private copy at troop+0x54; the list sets 16 again every tick) and goes on
   to the cost / chance / owns-it checks; anything else as before (20 refused). */
/* Test 64g (USER 2026-12-20 07:09: "dig in to the spell swords rather than just waiting for a log"): this command check is the
   game's own refusal of ability 20 (the cut Null row) - and it refused a Spellsword troop's own Elemental Assault too: only an
   AI list's 16 turned into 20 got past it, an order for 20 itself was always turned down. Now a Spellsword troop (job 69) owning
   20 goes on to the cost / chance / owns-it checks with it; 20 for any other troop is refused as before (and logged). */
KTEXT __attribute__((naked)) void ai_ea(void)
{
    __asm__("movl 0x10(%ebp), %edx\n\tmovl 8(%ebp), %eax\n\tcmpl $16, 0x2C(%edx)\n\tjne 1f\n\ttestl %eax, %eax\n\tjz 1f\n"
            "\tcmpl $69, 0x1890(%eax)\n\tjne 1f\n\tmovl $20, 0x2C(%edx)\n\tjmp 2f\n"
            "1:\n\tcmpl $0x14, 0x2C(%edx)\n\tjne 2f\n\ttestl %eax, %eax\n\tjz 3f\n\tcmpl $69, 0x1890(%eax)\n\tje 2f\n"
            "3:\n\tpushal\n\tpushl %eax\n\tcall ab_cmd\n\taddl $4, %esp\n\tpopal\n\tpushl $0x57363B\n\tret\n2:\n\tpushl $0x573642\n\tret");
}
/* Test 55 (USER 13:45: "force learning an element too ... any of the elements dark elfs can normally learn ... at least 5 in an
   element plus the melee requirement"): JobInfo requirement skill -2 = any magic skill (8-13; the game's SkillInfo already has
   row -2 "Elemental - Any Elemental.", as AbilityInfo uses for Elemental Boost; dark elf leaders teach Fire, Lightning, Ice,
   Earth and Cirith Curse). The game compares the requirement's skill with each of the troop's skills in three places:
   rq_chg  0x704965 the job change itself (FUN_00704640),
   rq_tree 0x6DFF96 the promotion tree's "requirements met" (FUN_006DFEF0),
   rq_show 0x701F18 the requirement lines' colour (FUN_00701CF0);
   each now also matches -2 with a troop skill 8-13 (the level test after it is the game's). */
KTEXT __attribute__((naked)) void rq_chg(void)
{
    __asm__("movl -0x16C(%ebp), %ecx\n\tcmpl -0x170(%ebp), %ecx\n\tje 1f\n\tcmpl $-2, %ecx\n\tjne 2f\n"
            "\tmovl -0x170(%ebp), %ecx\n\tsubl $8, %ecx\n\tcmpl $5, %ecx\n\tja 2f\n"
            "1:\n\tpushl $0x704973\n\tret\n2:\n\tpushl $0x704991\n\tret");
}
KTEXT __attribute__((naked)) void rq_tree(void)
{
    __asm__("movl -0x18(%ebp), %ecx\n\tcmpl 0xFE8(%eax,%edx,4), %ecx\n\tje 1f\n\tcmpl $-2, %ecx\n\tjne 2f\n"
            "\tmovl 0xFE8(%eax,%edx,4), %ecx\n\tsubl $8, %ecx\n\tcmpl $5, %ecx\n\tja 2f\n"
            "1:\n\tpushl $0x6DFFA2\n\tret\n2:\n\tpushl $0x6DFFBE\n\tret");
}
KTEXT __attribute__((naked)) void rq_show(void)
{
    __asm__("movl -0x128(%ebp,%ecx,8), %edx\n\tcmpl -0x534(%ebp), %edx\n\tje 1f\n\tcmpl $-2, %edx\n\tjne 2f\n"
            "\tmovl -0x534(%ebp), %edx\n\tsubl $8, %edx\n\tcmpl $5, %edx\n\tja 2f\n"
            "1:\n\tpushl $0x701F27\n\tret\n2:\n\tpushl $0x701F8A\n\tret");
}
/* Removing a skill (barracks, 0x6FAA37 `call 0x703310` = "is this skill a requirement of the troop's job" -> warning 0xB "can't
   remove", else 0xA confirm): for a -2 requirement the skill is protected only when it is the troop's last magic skill at the
   required level (a second element can still be removed). sw_req: thiscall (ui; job, skill), ret 8, as 0x703310. */
KTEXT __attribute__((noinline)) int sw_req_c(char *ui, int job, int skill)
{
    if (((char (TC *)(void *, int, int))0x703310)(ui, job, skill)) return 1;
    if (skill < 8 || skill > 13 || !ui) return 0;
    void *jt = ((void *(TC *)(void *))0x6E1B20)((void *)0xA75198);
    int lv = -1;
    for (int i = 0; i < 3 && jt; i++)
        if (((short (TC *)(void *, int, int))0x6E1B60)(jt, job, i) == -2) lv = ((short (TC *)(void *, int, int))0x6E1B90)(jt, job, i);
    if (lv < 0) return 0;
    char **pe = ((char **(TC *)(void *, int))0x554050)(*(void **)(ui + 0x4C0), *(i32 *)(ui + 0x4EC));
    char *e = pe ? *pe : 0;
    if (!e) return 0;
    int mine = 0, other = 0;
    for (int k = 0; k < 4; k++) {
        short *s = ((short *(TC *)(void *, int))0x6AFD90)(e, k);
        if (!s || s[0] < 8 || s[0] > 13 || s[1] < lv) continue;
        if (s[0] == skill) mine = 1; else other = 1;
    }
    return mine && !other;
}
KTEXT __attribute__((naked)) void sw_req(void)
{
    __asm__("pushl 8(%esp)\n\tpushl 8(%esp)\n\tpushl %ecx\n\tcall sw_req_c\n\taddl $12, %esp\n\tret $8");
}
/* Test 55 (USER 2026-12-15 14:47, Iddy: "bonus vs large like scorpions and cavalry in melee"): Sergeant Spearmen (job 70) in the
   melee exchange (FUN_004A0E50(A, D, n), pct = D's damage-taken factor [ebp-4] after the game's modifiers): against cavalry
   (T_TYPE 3 rider, 10 cavalry archer), flyers (4), scorpions (15), Battaloon (32), Swamp Mammoth (35), the big Encablossa (38,
   39), elementals (40) and Ogres (job 60) the damage is x1.5, and the game's x0.1 for foot soldiers hitting cavalry that is
   running or charging (0x4A0EF5-0x4A0F4C, state 3 / 4) is undone - set spears stop riders. sg_bonus replaces the next
   `mov ecx,[ebp+8]; call 0x4A1DF0` at 0x4A0F51. */
KTEXT __attribute__((noinline)) void sg_pct_c(char *A, char *D, float *pct)
{
    if (!A || !D || *(i32 *)(A + 0x1890) != 70) return;
    int t = *(i32 *)(D + 0x1894), j = *(i32 *)(D + 0x1890), mounted = t == 3 || t == 10;
    if (!(mounted || t == 4 || t == 15 || t == 32 || t == 35 || t == 38 || t == 39 || t == 40 || j == 60)) return;
    if (mounted) { int st = ((int (TC *)(void *))0x4260B0)(D); if (st == 3 || st == 4) *pct /= *(float *)0x9889A0; }
    *pct *= *(float *)0x9889B8 * 0.75f;   /* 2.0 x 0.75 = 1.5 */
}
KTEXT __attribute__((naked)) void sg_bonus(void)
{
    __asm__("pushal\n\tleal -4(%ebp), %eax\n\tpushl %eax\n\tpushl 0xC(%ebp)\n\tpushl 8(%ebp)\n\tcall sg_pct_c\n\taddl $12, %esp\n\tpopal\n"
            "\tmovl 8(%ebp), %ecx\n\tpushl $0x4A0F59\n\tpushl $0x4A1DF0\n\tret");
}

/* Test 55 (USER 2026-12-15 15:12): "add ruperts hammers/mauler axes to the dwarf custom job ... if you pick those weapons it loads
   ruperts moveset ... only when those specific weapons are equipped". A Dwarf troop's (job 56) soldiers are character 53 (C_DWARF.K2A);
   with one of the eight dwarf-sized hammers / axes (meshes 360-367, eq.c DM_MARK items) among the troop items (STG troop record
   +0x1A0, 3 x 12 bytes, mesh at +4) they are character 73 (K2UnitJob 72 = C_DWARF_MAULER.K2A, Rupert's moves on the dwarf; eq.c
   nchars). dm_fix_c sets the record's soldier character (+0x194) 53 <-> 73 by the items when the battle preloads the troop
   (PrepareMissionTroopResources 0x6B9260, the soldier part at 0x6B9684 - before its first read of +0x194), so the preload and the
   troop builder (0x55D1C0, reads +0x194 later) use the same character. Only 53 / 73 are changed (a named or other soldier stays).
   dm_pre replaces `mov eax,[ebp-4]; movsx ecx,word [eax+0x194]` at 0x6B9684. */
static char F55g_0[] __attribute__((section(".ktext_d"))) = "preload troop: job %d soldiers %d look %d";
static char F55g_1[] __attribute__((section(".ktext_d"))) = "   soldier items type|mesh %x %x %x";
static char F55g_2[] __attribute__((section(".ktext_d"))) = "   Dwarf troop: Rupert weapon %d -> soldiers %d";
static char F55g_3[] __attribute__((section(".ktext_d"))) = "game: %s";
static char F55g_4[] __attribute__((section(".ktext_d"))) = "MISSION LOAD FAILED at: %s (single player: %d)";
static char F55g_5[] __attribute__((section(".ktext_d"))) = "  last steps: %s";
static int dm_logn __attribute__((section(".ktext_d")));
static int dm_lg __attribute__((section(".ktext_d")));   /* this record is logged */
/* Test 58c (USER 2026-12-17 18:42 / 19:43, two solo-Invasion netlogs: "Does this help slayer look eas chosen"): the 60 lines were
   for the whole game session and an Invasion preload is mostly the enemy waves - the 1st battle used them up before the player's
   Dwarves, the 2nd logged no troop. Now: counted per battle (net.c flow_watch -> dm_newbattle on state 0x15), and only the
   player's troops (stage slot 0), the new jobs (56+) and troops with Barracks items are listed (40 a battle). */
KTEXT void dm_newbattle(void) { dm_logn = 0; }
KTEXT __attribute__((noinline)) void dm_fix_c(unsigned char *rec)
{
    dm_lg = rec && dm_logn < 40 && (rec[0x24] == 0 || *(short *)(rec + 0x1c4) >= 56 || *(short *)(rec + 0x1A0) >= 0);
    if (dm_lg) {   /* Test 55g diagnostics: the troops the preload sees */
        dm_logn++;
        ls_log(F55g_0, *(short *)(rec + 0x1c4), *(short *)(rec + 0x194), *(short *)(rec + 0x196), 0);
        ls_log(F55g_1, (*(short *)(rec + 0x1A0) << 16) | (*(i32 *)(rec + 0x1A4) & 0xFFFF),
               (*(short *)(rec + 0x1AC) << 16) | (*(i32 *)(rec + 0x1B0) & 0xFFFF), (*(short *)(rec + 0x1B8) << 16) | (*(i32 *)(rec + 0x1BC) & 0xFFFF), 0);
    }
    if (!rec || *(short *)(rec + 0x1c4) != 56) return;
    short *ch = (short *)(rec + 0x194); int has = 0;
    for (int k = 0; k < 3; k++) {
        i32 *mp = (i32 *)(rec + 0x1A0 + 12 * k + 4);
        if (*mp >= 314 && *mp <= 337) *mp += 36;               /* an army saved before the id move (meshes 314-337 -> 350-373) */
        if (*mp >= 360 && *mp <= 367) has = 1;
    }
    if (*ch == 53 && has) *ch = 73;
    else if (*ch == 73 && !has) *ch = 53;
    if (dm_lg) ls_log(F55g_2, has, *ch, 0, 0);
}
KTEXT __attribute__((naked)) void dm_pre(void)
{
    __asm__("pushal\n\tpushl -4(%ebp)\n\tcall dm_fix_c\n\taddl $4, %esp\n\tpopal\n"
            "\tmovl -4(%ebp), %eax\n\tmovswl 0x194(%eax), %ecx\n\tpushl $0x6B968E\n\tret");
}
/* The dwarf's unit class (factory case 53 -> 0x4CDDD0, its only caller) hard-codes character 53 (`push 0x35` at 0x4CDDDB): a
   character 73 built in that case (nch_case 73 = 53, orcarch.c oa_fac remembers it in oa_char, as for the archers' 0x4FFCFA)
   keeps its own number, so it gets its own model (K2UnitJob 72). dw_ctor replaces `mov eax,[ebp+0x10]; push eax; push 0x35`. */
extern int oa_char;
KTEXT __attribute__((naked)) void dw_ctor(void)
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $0x35, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x4CDDDD\n\tret");
}
/* Arein High Knights (USER 2026-12-16): the Dark Elf Guard constructor (0x4CD2A0, factory case 49) hard-codes character 0x31 like
   the dwarf's - character 75 (nch_case 75 = 49, oa_char) keeps its own number, so its model (CharInfo row 75 -> K2UnitJob 74,
   the male elf with Gerald's moves) is used. eg_ctor replaces `mov eax,[ebp+0x10]; push eax; push 0x31` at 0x4CD2A7. */
KTEXT __attribute__((naked)) void eg_ctor(void)
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $0x31, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x4CD2AD\n\tret");
}
/* Test 55c: the barracks formation's soldier layout (GetSpecialPreviewDataTable 0x713F10: count and places, by soldier type 1-67)
   - the Javelineer (9) and the new types 69+ had none, so their soldiers were not drawn. They take their class's (nch_case).
   bfb_lay replaces `mov eax,[ebp+8]; mov [ebp-4],eax` at 0x713F19. */
/* USER 2026-12-19 16:08 (Iddy's stream): the Dwarf Battle Tank's Barracks formation showed 12 tanks - 76 / 77 have the mortar man's
   class (12: twelve soldiers). The tank takes a one-soldier layout (type 11's place), the Cannoneers an eight-soldier one
   (bfb_cn8: the mortar men's two ranks, four of each, as they come on the field). */
__attribute__((used, section(".ktext_d"))) int bfb_cn8[32] = {
    0x43DC8000, 0x43790000, 75, 92,  0x43EC8000, 0x43838000, 80, 94,  0x43FC8000, 0x438A0000, 85, 96,  0x44070000, 0x43910000, 90, 98,
    0x43D38000, 0x43828000, 80, 94,  0x43E38000, 0x43890000, 85, 96,  0x43F48000, 0x43908000, 90, 98,  0x44034000, 0x43988000, 95, 100 };
/* USER 2026-12-20: the Scorpion Catapult (79, the mortar man's class: twelve) - two scorpions, the Scorpion's own place (type 30:
   503, 271) split either side as the game's two-soldier layouts are (0xA4C9F0 / 0xA4CA10: 85 apart, the rear one 90 % / 96) */
__attribute__((used, section(".ktext_d"))) int bfb_sc2[8] = { 0x43DC0000, 0x43740000, 90, 96,  0x440D0000, 0x43910000, 100, 100 };   /* (440, 244) (564, 290) */
KTEXT __attribute__((naked)) void bfb_lay(void)
{
    __asm__("movl 8(%ebp), %eax\n\tcmpl $76, %eax\n\tjne 7f\n\tmovl $11, %eax\n\tjmp 2f\n"
            "7:\n\tcmpl $77, %eax\n\tjne 9f\n\tmovl 0xc(%ebp), %ecx\n\tmovl $8, (%ecx)\n\tmovl $bfb_cn8, %eax\n\tpushl $0x714096\n\tret\n"
            "9:\n\tcmpl $79, %eax\n\tjne 8f\n\tmovl 0xc(%ebp), %ecx\n\tmovl $2, (%ecx)\n\tmovl $bfb_sc2, %eax\n\tpushl $0x714096\n\tret\n"
            "8:\n\tcmpl $9, %eax\n\tje 1f\n\tcmpl $69, %eax\n\tjl 2f\n"
            "1:\n\tpushl %ecx\n\tpushl %eax\n\tcall nch_case\n\taddl $4, %esp\n\tpopl %ecx\n\tcmpl $-1, %eax\n\tjne 2f\n\tmovl 8(%ebp), %eax\n"
            "2:\n\tmovl %eax, -4(%ebp)\n\tpushl $0x713F1F\n\tret");
}
/* USER 2026-12-19 21:04 (screenshot: the Cannoneers' Barracks screen has the gold platform in the top-left corner): the formation
   draw (0x7135E0) places the soldiers' platform at a fixed point chosen by the layout's soldier count (switch at 0x71369F: counts
   1/2/3/4/6/10/12/15/20 - the game's own layouts); any other count gets (0, 0). The Cannoneers' layout (bfb_cn8) has 8, so their
   platform sat in the corner. bfb_ring (0x71368D `mov edx,[ebx+0xc]; mov eax,[edx+0x20]`): a count of 8 takes the 12-soldier point -
   bfb_cn8 is eight of the mortar men's twelve places, so that point sits under them. No game layout has 8; others unchanged. */
KTEXT __attribute__((naked)) void bfb_ring(void)
{
    __asm__("movl 0xc(%ebx), %edx\n\tmovl 0x20(%edx), %eax\n\tcmpl $8, %eax\n\tjne 1f\n\tmovl $12, %eax\n1:\n\tpushl $0x713693\n\tret");
}
/* Test 55e (Iddy's crash on launch with 55d, 2026-12-15 16:43: K2CorpseList reader 0x6BF200 writing through a pointer that read
   "C_DW"): the unit-type manager keeps the K2UnitJob rows in a FIXED array of 72 entries (0x228 bytes at +0x3DE0, built by the
   vector constructor at 0x869703 with count 0x48), directly followed by the body types' corpse lists (+0xD920). Row 72
   (C_DWARF_MAULER.K2A, Test 55c/d) was written past its end - over the first corpse list - when K2UnitJob.txt loaded.
   uj_get (0x6C3017, in 0x6C3010 = the only accessor: 11 callers, the loader included) gives rows 72..75 entries of their own,
   made on first use with the game's operator new and the entry constructor 0x8697A0; rows 0-71 exactly as before.
   Replaces `imul eax,[ebp+8],0x228; mov ecx,[ebp-4]; lea eax,[ecx+eax+0x3DE0]`. */
#define UJ_MAX 72
#define UJ_EXTRA 7   /* USER 2026-12-19: + rows 76 / 77 (the Dwarven Cannoneers' cannon / axe sets); 2026-12-20: + 78 (the Scorpion Catapult) */
KTEXT __attribute__((noinline)) char *uj_extra(int id)
{
    static char *ext __attribute__((section(".ktext_d")));
    if (!ext) {
        char *m = ((char *(*)(unsigned))0x8D5E88)(UJ_EXTRA * 0x228);
        if (!m) return 0;
        for (int i = 0; i < UJ_EXTRA * 0x228; i++) m[i] = 0;
        for (int k = 0; k < UJ_EXTRA; k++) ((void *(TC *)(void *))0x8697A0)(m + k * 0x228);
        ext = m;
    }
    return ext + (id - UJ_MAX) * 0x228;
}
KTEXT __attribute__((naked)) void uj_get(void)
{
    __asm__("movl 8(%ebp), %eax\n\tcmpl $72, %eax\n\tjl 1f\n\tcmpl $79, %eax\n\tjge 1f\n"
            "\tpushl %eax\n\tcall uj_extra\n\taddl $4, %esp\n\tjmp 2f\n"
            "1:\n\timull $0x228, %eax, %eax\n\tmovl -4(%ebp), %ecx\n\tleal 0x3DE0(%ecx,%eax), %eax\n"
            "2:\n\tpushl $0x6C3028\n\tret");
}
/* Test 55g (USER 2026-12-16, Iddy's screenshot: the Spellswords' second requirement reads "e a 5"): the requirement list
   (K2MenuTrpInfoAndBrck::UpdateJobReqSkillList 0x701CF0) names each required skill with the skill table's name (0x7072A0) and
   icon token (0x7073F0) - both index the table by skill id (0x168-byte entries), so the "any elemental magic" requirement -2
   (rq_* above) read memory before the table. sk_nm / sk_ic (the calls at 0x70219E / 0x7021EF): id -2 -> "Any Element" with
   the Fire icon (SkillInfo's own row -2 uses IL_SKL_Fire); every other id as before. thiscall (table; id), ret 4. */
static char sk_any[] __attribute__((used, section(".ktext_d"))) = "Any Element";
static char sk_anyic[] __attribute__((used, section(".ktext_d"))) = "@(S_S_Fire)";
KTEXT __attribute__((naked)) void sk_nm(void)
{
    __asm__("cmpl $-2, 4(%esp)\n\tje 1f\n\tpushl $0x7072A0\n\tret\n1:\n\tmovl $sk_any, %eax\n\tret $4");
}
KTEXT __attribute__((naked)) void sk_ic(void)
{
    __asm__("cmpl $-2, 4(%esp)\n\tje 1f\n\tpushl $0x7073F0\n\tret\n1:\n\tmovl $sk_anyic, %eax\n\tret $4");
}
/* Test 55g diagnostics (USER 2026-12-16, Iddy: "his campaign got stuck on the loading screen when trying out some of the new
   units"; his netlog: campaign 2e -> 15 -> 44 in 0.6 s = GameMain::InitStage 0x69B390 returned 2 (failed) - no other line).
   - el_dbg (0x88EE56, the game's debug-text formatter 0x88EE10 -> OutputDebugStringA, used by its error reporter 0x87B290:
     "Unable to load K2Afile %s", "Can't load STG %s", "Cannot open SOX file %s" ...): the text also goes to KUF_netlog.txt
     (first 300 lines a game start, line breaks flattened, 190 characters).
   - mk_note (0x75AD60 / 0x75AD70, the game's empty progress markers "Load World", "TroopInit", "Load Char" ...): the last 8
     are kept; is_fail (the 12 `mov eax,2` failure exits of InitStage) writes which step failed and those markers.
   - dm_fix_c logs every troop the battle preload sees (job, soldier character, look, the three soldier items) - first 60. */
static const char *mk_ring[8] __attribute__((section(".ktext_d")));
static int mk_pos __attribute__((section(".ktext_d")));
static int el_n __attribute__((section(".ktext_d")));
KTEXT __attribute__((noinline)) static int el_ok(const char *s)   /* a pointer into the game image (static strings only) */
{
    return (u32)s >= 0x401000 && (u32)s < 0xB18000;
}
KTEXT __attribute__((used, noinline)) void mk_note_c(const char *s)
{
    if (!el_ok(s)) return;
    mk_ring[mk_pos & 7] = s; mk_pos++;
}
KTEXT __attribute__((naked)) void mk_note(void)
{
    __asm__("pushl 4(%esp)\n\tcall mk_note_c\n\taddl $4, %esp\n\tret");
}
KTEXT __attribute__((used, noinline)) void el_dbg_c(const char *s)
{
    if (!s || el_n >= 300) return;
    char b[196]; int i = 0;
    for (; i < 190 && s[i]; i++) { unsigned char c = (unsigned char)s[i]; b[i] = (c < 32 || c == 37) ? ' ' : (char)c; }   /* control characters and '%' -> ' ' (no switch: .rodata is full) */
    while (i > 0 && b[i - 1] == ' ') i--;
    b[i] = 0;
    if (!i) return;
    el_n++;
    ls_log(F55g_3, (int)b, 0, 0, 0);
}
KTEXT __attribute__((naked)) void el_dbg(void)   /* replaces `call [OutputDebugStringA]` (stdcall, 1 argument) */
{
    __asm__("pushl 4(%esp)\n\tcall el_dbg_c\n\taddl $4, %esp\n\tjmp *0x988190");
}
static u32 is_site[12] __attribute__((section(".ktext_d"))) = { 0x69B439, 0x69B457, 0x69B49D, 0x69B4C6, 0x69B4EF, 0x69B5C3, 0x69B5E7,
    0x69B829, 0x69B859, 0x69B889, 0x69B8B9, 0x69B98E };
static char is_name[12][28] __attribute__((section(".ktext_d"))) = { "particles", "mission data tables", "menu SOX data",
    "in-game menu manager", "combat managers", "mission result code", "stage script and stages", "troop AI script",
    "stage text tables", "voice and system banks", "world and stage (troops)", "game interfaces" };
KTEXT __attribute__((used, noinline)) void is_fail_c(u32 ret)
{
    static char unk[] __attribute__((section(".ktext_d"))) = "?";
    const char *nm = unk;
    for (int i = 0; i < 12; i++) if (is_site[i] + 5 == ret) nm = is_name[i];
    ls_log(F55g_4, (int)nm, !*(unsigned char *)0xAE1BFE, 0, 0);
    for (int k = 8; k > 0; k--) {
        const char *s = mk_ring[(mk_pos - k) & 7];
        if (mk_pos - k >= 0 && el_ok(s)) ls_log(F55g_5, (int)s, 0, 0, 0);
    }
}
KTEXT __attribute__((naked)) void is_fail(void)    /* replaces `mov eax, 2` (5 bytes) at each failure exit */
{
    __asm__("pushal\n\tpushl 32(%esp)\n\tcall is_fail_c\n\taddl $4, %esp\n\tpopal\n\tmovl $2, %eax\n\tret");
}
