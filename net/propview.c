/* Hidden walls crash (USER 2026-12-20 10:25: "nokinsus map is still crashing with the trigger"; Nokinsu's 45_wall_maria, dump
   2026_12_19T21_37_44C0): trigger 65 hides props 67-74 (ACT_HIDE_PROP 37), all of them Ecclesia wall pieces (prop 434,
   K2CastleWall). The dump: DEP at 0x9F1408, called from 0x84F02A in K2WorldView's draw (0x84EFD0), which walks the list of
   always-drawn prop views (std::list at 0xA778AC: [+0] head node, [+4] size; node +0 next, +4 prev, +8 the view) and calls each
   view's vfn +0x14. Every K2AlwaysDrawPropView (walls, gates, the dam, ruin-like props, the enca eye - kinds 7 8 16 18 28 29 30)
   adds itself to that list in its constructor (0x84EF00 -> 0x854A90), but its destructor (0x853ED0) never takes itself out; the
   game only empties the whole list when a map ends (0x84EFC0 / 0x418E53). The original maps never hide a wall (they collapse it,
   which keeps the object), so it never mattered: ACT_HIDE_PROP (0x5413F0 -> 0x4BC4F0) deletes the prop and its view, the list
   keeps the freed pointer and the next frame calls through it.
   pv_dtor (0x853ED0, the whole ~K2AlwaysDrawPropView, bytes 558bec51894dfc): unlinks every node that holds this view (the game's
   own node free 0x854660, size - 1), then the base destructor 0x853FB0 as before. A view that isn't in the list (the list was
   already emptied at the end of a map) changes nothing. */
KT2 __attribute__((used, noinline)) void pv_unlist_c(char *v)
{
    char *h = *(char **)0xA778AC;
    if (!h || !v) return;
    char *n = *(char **)h;
    for (int g = 0; n && n != h && g < 200000; g++) {
        char *nx = *(char **)n;
        if (*(char **)(n + 8) == v) {
            char *pv = *(char **)(n + 4);
            *(char **)pv = nx;
            *(char **)(nx + 4) = pv;
            if (*(i32 *)0xA778B0 > 0) (*(i32 *)0xA778B0)--;
            ((void (TC *)(void *, char *))0x854660)((void *)0xA778AC, n);
        }
        n = nx;
    }
}
KT2 __attribute__((naked, used)) void pv_dtor(void)   /* 0x853ED0, thiscall, no args */
{
    __asm__("pushl %ecx\n\tpushl %ecx\n\tcall pv_unlist_c\n\taddl $4, %esp\n\tpopl %ecx\n\tpushl $0x853FB0\n\tret");
}
/* The same hidden walls, the ground: an intact wall or a gate takes the navigation mesh away round itself when the battle starts
   (0x595BF0) and gives it back only when it collapses (0x593180 -> 0x595A70, then the cell attributes of a rectangle round it
   lose their obstacle bits) or opens (state 0 at the end of its opening, 0x4F8FD5). ACT_HIDE_PROP took the wall away and left the
   ground cut, so the gap it leaves could not be walked through. hp_open (0x4BC520, in the prop removal 0x4BC4F0 once the prop is
   found, bytes 8b45fc83c03c): a K2CastleWall (vtable 0x9966C0) not yet collapsed runs the game's own collapse without its view
   message (the broken model, the dust and the debris belong to the view that is about to go) - from 0x5931DC: collapsed flag,
   mesh back, obstacle bits cleared; a K2CastleGate (0x99022C) not open (+0x24 != 0: closed 1, opening 2, closing 3) gives its
   mesh back (0x595A70 on +0x44) and is marked open. Every other prop is removed exactly as before. */
KT2 __attribute__((naked, used)) void hp_wcol(void)   /* thiscall (wall): the collapse 0x593180 from after its view message */
{
    __asm__("pushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x70, %esp\n\tmovl %ecx, -4(%ebp)\n\tpushl $0x5931DC\n\tret");
}
KT2 __attribute__((used, noinline)) void hp_open_c(char *o)
{
    char *w = *(char **)0xA62334;
    if (!o || !w) return;
    u32 vt = *(u32 *)o;
    if (vt == 0x9966C0 && !*(o + 0x38)) {
        __asm__ volatile("movl %0, %%ecx\n\tcall hp_wcol" : : "r"(o) : "eax", "ecx", "edx", "memory", "cc");
    } else if (vt == 0x99022C && *(i32 *)(o + 0x24) != 0) {
        ((void (TC *)(void *, void *))0x595A70)(w, o + 0x44);
        *(i32 *)(o + 0x24) = 0;
    }
}
KT2 __attribute__((naked, used)) void hp_open(void)   /* 0x4BC520, the prop in [ebp-0xC] */
{
    __asm__("pushal\n\tpushl -0xC(%ebp)\n\tcall hp_open_c\n\taddl $4, %esp\n\tpopal\n"
            "\tmovl -4(%ebp), %eax\n\taddl $0x3C, %eax\n\tpushl $0x4BC526\n\tret");
}
/* At exit the list's destructor (0x9877C0 -> 0x853E80) frees the head node but leaves its pointer at 0xA778AC; a view destroyed
   after that (quitting in the middle of a battle) would walk freed memory in pv_unlist_c. pv_exit (0x9877C0, bytes
   558becb9ac78a700): the same destructor, then the head pointer is 0, so pv_unlist_c finds no list. */
KT2 __attribute__((naked, used)) void pv_exit(void)
{
    __asm__("movl $0xA778AC, %ecx\n\tmovl $0x853E80, %eax\n\tcall *%eax\n\tmovl $0, 0xA778AC\n\tret");
}
