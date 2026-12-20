/* Job tree cursor (USER 2026-12-20 09:41: "the navigation around doesn't follow the cardinal directions properly - the human tree for
   example to get to the high knights you have to go left at the elf warriors down to the elemental then right").

   The tree's move (0x6DFBB0, thiscall on the tree menu; node list +0x484, 0x34 bytes each: +0 job id, +0xC the job's 8 link slots
   N NE E SE S SW W NW, +0x2C col, +0x30 row; count +0xFE4; cursor node +0x1014; pressed direction +0x1024 in the same order - the
   arrow keys give N E S W only, 0x6DF3A4..): (1) if the current job has a link in that direction, the target is that job id - but
   it then goes through 0x6DFCD3, which treats any id past the tree's own range (human 0-17, dark elf 18-22, orc 23-34) as an
   elemental's index and turns it into another id (71 -> 96): every link to an added job (Elf Warrior S -> High Knights, Archer E ->
   Elf Ranger, Infantry W -> Heavy Maulers, Scorpion S -> Scorpion Catapult ...) was a dead key, and a link that exists is never
   followed by the search; (2) otherwise only the exact straight line is searched, so a job half a step off the line is never found.
   tn_move (whole function): a link in the pressed direction is followed to its own job id; otherwise the nearest job in that
   direction within 45 degrees (cardinal: score = distance along + 2 x off the line; diagonal: inside that quarter), ties to the
   straighter, then the earlier node. Every move the game already made is the same (links, straight lines - all nearer than any
   off-line job); only dead presses now go somewhere. Returns 1 and sets the cursor when it moved, 0 otherwise, as the game's. */
KT2 __attribute__((used, noinline)) int tn_move_c(char *m)
{
    static signed char D[8][2] KT2_D = { { 0, -1 }, { 1, -1 }, { 1, 0 }, { 1, 1 }, { 0, 1 }, { -1, 1 }, { -1, 0 }, { -1, -1 } };
    int n = *(i32 *)(m + 0xFE4), cur = *(i32 *)(m + 0x1014), d = *(i32 *)(m + 0x1024);
    if (n <= 0 || n > 64 || cur < 0 || cur >= n || d < 0 || d > 7) return 0;
    char *c = m + 0x484 + cur * 0x34;
    int ln = *(i32 *)(c + 0xC + 4 * d);
    if (ln != -1)
        for (int k = 0; k < n; k++) if (*(i32 *)(m + 0x484 + k * 0x34) == ln) { *(i32 *)(m + 0x1014) = k; return 1; }
    int dx = D[d][0], dy = D[d][1], cc = *(i32 *)(c + 0x2C), cr = *(i32 *)(c + 0x30), best = -1, bs = 0, bp = 0;
    for (int k = 0; k < n; k++) {
        if (k == cur) continue;
        char *e = m + 0x484 + k * 0x34;
        int ex = *(i32 *)(e + 0x2C) - cc, ey = *(i32 *)(e + 0x30) - cr, sc, pp;
        if (dx && dy) {
            if (ex * dx <= 0 || ey * dy <= 0) continue;
            int ax = ex < 0 ? -ex : ex, ay = ey < 0 ? -ey : ey;
            pp = ax > ay ? ax - ay : ay - ax; sc = ax + ay + 2 * pp;
        } else {
            int al = ex * dx + ey * dy, q = ex * dy - ey * dx;
            pp = q < 0 ? -q : q;
            if (al <= 0 || pp > al) continue;
            sc = al + 2 * pp;
        }
        if (best < 0 || sc < bs || (sc == bs && pp < bp)) { best = k; bs = sc; bp = pp; }
    }
    if (best < 0) return 0;
    *(i32 *)(m + 0x1014) = best;
    return 1;
}
KT2 __attribute__((naked, used)) void tn_move(void)   /* 0x6DFBB0, bytes 558bec83ec20 */
{
    __asm__("pushl %ecx\n\tcall tn_move_c\n\taddl $4, %esp\n\tret");
}
