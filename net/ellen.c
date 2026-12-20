/* v1.5.1 test 50d (USER 2026-12-14 with a screenshot: "ellen is still losing her weapon model for some reason" - Ellen with
   nothing in her hands mid-battle).
   Cause (Heroes' Data\Units\C_ELLEN.K2A, uploads a0226352-Units.zip): her bow moves - action 0x10 (special attack, used by the
   AI), 0x2C (100 SP) and 0x33 (250 SP) - hide the sword (HIDE_EQUIPMENT slot 0 at frame 10/16), show the bow (slot 1), and only
   swap back at frame 49-51. A move cut short in between leaves her with no sword (and no bow before frame 17 - as in the
   screenshot) until a bow move is played to its end. The game repairs this in one place only: K2PlayerEllenView's action
   switch (0x84E2C0) detaches everything and re-attaches her spawn equipment (0x828FC0 + 0x828DB0) when an unfinished 0x2C /
   0x33 is replaced. Not for 0x10, not at all for K2EllenView (AI / officer Ellen, slot 7 = the plain 0x867A20), and not for
   any switch that does not go through the view's vfunction8.
   Fix: after each view update (vtable slot 3 of both views) - when she is not in a bow move and a spawn-attached equipment
   mesh (the sword) is missing, or a non-spawn one (the bow) is still attached, run the game's own repair. Only the attached
   meshes of her view change (drawing): no game logic, nothing that online play compares. */
#define ELL_PVT 0x9A6B04   /* K2PlayerEllenView */
#define ELL_OVT 0x9A6344   /* K2EllenView */
typedef struct { i32 x0; i32 mesh; short bone; unsigned char flag, bow; } ell_eq;   /* 12 bytes, view message 0x49 */
KTEXT static int ell_bow_act(int a) { return a == 0x10 || a == 0x2C || a == 0x33; }
KTEXT static int ell_attached(char *pl, int mesh, int bone)
{
    for (int i = 0; i < 3; i++)
        if (*(u32 *)(pl + 0xB0 + i * 8) && *(unsigned short *)(pl + 0xAC + i * 8) == (unsigned short)mesh
            && *(unsigned short *)(pl + 0xAE + i * 8) == (unsigned short)bone) return 1;
    return 0;
}
KTEXT void ell_fix(char *view)
{
    char *pl = view ? *(char **)(view + 8) : 0;
    if (!pl || ell_bow_act(*(i32 *)(pl + 0x58))) return;
    char *obj = *(char **)(pl + 0x3C);
    if (!obj || !*(void ***)obj) return;
    ell_eq *eq = ((ell_eq *(TC *)(void *, i32, i32, i32, i32, i32))(*(void ***)obj)[2])(obj, 4, 0x49, *(i32 *)(pl + 0x50), 0, 0);
    if (!eq) return;
    int bad = 0;
    for (int s = 0; s < 3; s++) {
        if (eq[s].mesh < 0) continue;
        int on = ell_attached(pl, eq[s].mesh, eq[s].bone);
        if (eq[s].flag ? !on : on) bad = 1;
    }
    if (!bad) return;
    ((void (TC *)(void *))0x828FC0)(pl);
    ((void (TC *)(void *))0x828DB0)(pl);
}
KTEXT __attribute__((thiscall, noinline)) void ell_upd_p(char *view)   /* vtable 0x9A6B04 slot 3 (was 0x84E290) */
{
    ((void (TC *)(void *))0x84E290)(view);
    ell_fix(view);
}
KTEXT __attribute__((thiscall, noinline)) void ell_upd_o(char *view)   /* vtable 0x9A6344 slot 3 (was 0x83EA70) */
{
    ((void (TC *)(void *))0x83EA70)(view);
    ell_fix(view);
}
