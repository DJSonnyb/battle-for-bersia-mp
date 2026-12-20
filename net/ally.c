/* Solo-Invasion ally AI - first a separate test exe (USER 2026-12-16 22:10 "a SEPARATE exe for Iddy only", 2026-12-17 22:45 "go for
   it"); Iddy 2026-12-18: "all melee units worked", "the AI test went great no issues" -> in the main build from Test 59
   (USER 2026-12-18 07:2x "Add it, then publish").

   In an Invasion played alone (a battle from the multiplayer menu with no network game: MP battle flag 0xAE1BFE, ls_on 0,
   want_mode 1), armyfix copies the player's army into the map's other human slots (PLAYERTYPE 1 / 2 in the stage file - Ruin 1, 1, 3, 3;
   IceStorm 1, 1, 1, 3, 3: every human slot is on the players' side, every AI slot a wave enemy). Those copies are player troops
   with no AI (troop +0x51 = 0), so they stand still all battle.

   ally_tick (from skill_fix, every battle update; works every 30th): for each such slot - a player object of the human classes
   K2LocalPlayer (vtable 0x98E37C, type 1) or K2RemotePlayer (0x996B00, type 2), not K2AIPlayer (0x996B2C) - other than the local
   player's own (0x4A0500), every troop that is alive and has no AI gets an Invasion
   wave behaviour from the battle's AI file, the way the waves get theirs: 0x570E50(id) = the behaviour body (cdecl, 0 = none),
   0x54E930 = copy it into the troop (thiscall, troop +0x54, 0x1304 bytes), 0x55EDD0(1) = AI on (thiscall, troop +0x51).
   Behaviour 9 of AI2_Ruin.txt (also 1 / 2 if 9 is missing): engage enemies within 5 000, the worst ranged enemy within 9 999, then
   within 8 000, scouts within 4 000, then any enemy on the map. Its filters are relative (ENEMY = the troop's enemies), so on an
   ally troop it fights the waves. A troop the game resets (respawn: 0x56B370 clears the AI) is given it again on the next pass.
   Nothing here runs online (ls_on) or outside Invasion; the local player's own troops are never touched. */
static u32 aa_fr __attribute__((section(".ktext_d")));
static int aa_logn __attribute__((section(".ktext_d")));
static int aa_noai __attribute__((section(".ktext_d")));
static const int aa_ids[3] = { 9, 1, 2 };
KTEXT void ally_tick(void)
{
    if (ls_on || want_mode != 1 || !*(unsigned char *)0xAE1BFE) return;   /* stg_buf is only filled in network games: not used */
    char *app = *(char **)0xA75180;
    if (!app || *(i32 *)(app + 0x7c) != 0x17) { aa_logn = 0; aa_noai = 0; return; }   /* not in battle: logs counted per battle */
    if (++aa_fr % 30) return;
    char *bm = *(char **)0xA62334;
    if (!bm) return;
    int np = ((int (TC *)(void *))0x466B10)(bm);
    int me = ((int (TC *)(void *))0x4A0500)((void *)0xA75198);
    if (me < 0 || me >= 8 || np > 8) return;
    char *body = 0; int id = -1;
    for (int q = 0; q < 3 && !body; q++) { body = ((char *(*)(int))0x570E50)(aa_ids[q]); if (body) id = aa_ids[q]; }
    if (!body) { if (!aa_noai) { aa_noai = 1; ls_log("ally AI: no behaviour 9 / 1 / 2 in this map's AI file - allies left as they are", 0, 0, 0, 0); } return; }
    for (int k = 0; k < np; k++) {
        if (k == me) continue;
        void *pl = ((void *(TC *)(void *, int))0x466AD0)(bm, k);
        if (!pl || (*(u32 *)pl != 0x98E37C && *(u32 *)pl != 0x996B00)) continue;   /* a human slot (the duplicates); AI slots = waves */
        int nt = ((int (TC *)(void *))0x4DE970)(pl), given = 0;
        for (int j = 0; j < nt && j < 32; j++) {
            char *t = ((char *(TC *)(void *, int))0x4DE990)(pl, j);
            if (!t || *(u32 *)t == 0x9914E8) continue;            /* K2Scout */
            if (((char (TC *)(void *))0x4237D0)(t)) continue;    /* dead */
            if (t[0x51]) continue;                                /* already has its AI */
            ((void (TC *)(void *, void *))0x54E930)(t, body);
            ((void (TC *)(void *, int))0x55EDD0)(t, 1);
            given++;
        }
        if (given && aa_logn < 12) { aa_logn++; ls_log("ally AI: slot %d - %d troops given behaviour %d (turn %d)", k, given, id, (int)*(u32 *)0xA62390); }
    }
}
