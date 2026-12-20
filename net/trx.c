/* Test 40 (USER 2026-12-07: include Keaton's Community Patch 1.0.3 "TroopExpansion", up to 255 troops on a map).
   Her fix, rebuilt per player. K2LocalPlayer::RebuildTroopStatusCache (0x4D0D90) writes the "troops this player knows about"
   list into the player object (+0x128 count, +0x12C records of 0x88 bytes) - room for 70; more troops wrote past the object.
   Her DLL keeps the records past 70 in ONE side buffer (the last rebuilt player's) and GetTroopRoster (0x423730) hands that
   buffer to the player it belongs to. In network co-op we rebuild TWO players' lists every update (lp_build_c, in a different
   order on each PC), so with one buffer slot 0's list would come out differently on the two PCs once a map has more than
   70 troops. Same algorithm here with a buffer per player:
     0x4D0E11 record pointer: index < 70 -> in the object (unchanged), 70..254 -> the player's buffer, 255+ -> skipped
     0x4D1210 count store: the buffer gets the whole list (her copy / merge-back of the +0x4C / +0x50 fields), the object
              keeps at most 70
     0x423737 GetTroopRoster: the player's buffer while his list is longer than 70, else the object as before.
   Maps with 70 troops or fewer never allocate anything and behave exactly as before. */
#define TRX_N 8
#define TRX_MAX 255
#define TRX_IN 70
#define TRX_SZ 0x88
typedef struct { char *pl; char *blk; u32 use; i32 n, valid, served; } trx_ent;
static trx_ent trx_t[TRX_N] __attribute__((section(".ktext_d")));
static u32 trx_clock __attribute__((section(".ktext_d")));
i32 trx_r __attribute__((section(".ktext_d")));
#define TRX_KEYS(e) ((u32 *)(e)->blk)                      /* [70][3]: troop, +0x4C, +0x50 as stored */
#define TRX_BUF(e) ((e)->blk + TRX_IN * 12)               /* count, then 255 records */
KTEXT static trx_ent *trx_find(char *pl, int make)
{
    trx_ent *old = &trx_t[0];
    for (int i = 0; i < TRX_N; i++) { if (trx_t[i].pl == pl) return &trx_t[i]; if (trx_t[i].use < old->use) old = &trx_t[i]; }
    if (!make || !pl) return 0;
    if (!old->blk) old->blk = ((char *(*)(u32))0x8D5E88)(TRX_IN * 12 + 4 + TRX_MAX * TRX_SZ);
    if (!old->blk) return 0;
    old->pl = pl; old->n = old->valid = old->served = 0; old->use = ++trx_clock;
    return old;
}
KTEXT i32 trx_ovf(char *pl)                                /* record 70..254 of this rebuild -> buffer (+4 per record index) */
{
    trx_ent *e = trx_find(pl, 1);
    if (!e) return 0;
    if (pl[0x265c]) e->valid = e->served = 0;              /* first build of a (new) player object */
    return (i32)TRX_BUF(e);
}
KTEXT void trx_store(char *pl, u32 cnt)
{
    trx_ent *e = trx_find(pl, cnt > TRX_IN);
    if (!e || cnt > TRX_MAX) return;
    if (pl[0x265c]) e->valid = e->served = 0;
    int n = cnt < TRX_IN ? (int)cnt : TRX_IN;
    char *in = pl + 0x12c, *bf = TRX_BUF(e) + 4; u32 *k = TRX_KEYS(e);
    if (e->valid && e->served) {                           /* her merge: fields the game changed in the handed-out copy */
        int m = n < e->n ? n : e->n;
        for (int j = 0; j < m; j++) {
            char *a = in + j * TRX_SZ, *b = bf + j * TRX_SZ; u32 *kk = k + j * 3, t = *(u32 *)a;
            if (t && t == kk[0] && t == *(u32 *)b && *(u32 *)(a + 0x4c) == kk[1] && *(unsigned short *)(a + 0x50) == (unsigned short)kk[2]
                && (*(u32 *)(a + 0x4c) != *(u32 *)(b + 0x4c) || *(unsigned short *)(a + 0x50) != *(unsigned short *)(b + 0x50))) {
                *(u32 *)(a + 0x4c) = *(u32 *)(b + 0x4c); *(unsigned short *)(a + 0x50) = *(unsigned short *)(b + 0x50);
            }
        }
    }
    for (int j = 0; j < n * TRX_SZ; j++) bf[j] = in[j];
    for (int j = 0; j < n; j++) { char *a = in + j * TRX_SZ; k[j * 3] = *(u32 *)a; k[j * 3 + 1] = *(u32 *)(a + 0x4c); k[j * 3 + 2] = *(unsigned short *)(a + 0x50); }
    e->n = n; *(u32 *)TRX_BUF(e) = cnt; e->valid = 1; e->served = cnt > TRX_IN; e->use = ++trx_clock;
}
KTEXT i32 trx_get(char *pl)
{
    if (pl && !pl[0x265c]) { trx_ent *e = trx_find(pl, 0); if (e && e->valid && e->served) return (i32)TRX_BUF(e); }
    return (i32)(pl + 0x128);
}
KTEXT __attribute__((naked)) void trx_slot_h(void)        /* 0x4D0E11 (imul ecx,[ebp-0x48],0x88), record index [ebp-0x48], player [ebp-0x38] */
{
    __asm__("cmpl $0xff, -0x48(%ebp)\n\tjae 3f\n\tcmpl $0x46, -0x48(%ebp)\n\tjb 2f\n\t"
            "pushal\n\tpushl -0x38(%ebp)\n\tcall trx_ovf\n\taddl $4, %esp\n\tmovl %eax, trx_r\n\tpopal\n\t"
            "cmpl $0, trx_r\n\tje 3f\n\t"
            "imull $0x88, -0x48(%ebp), %ecx\n\tmovl -0x38(%ebp), %edx\n\tmovl trx_r, %eax\n\tleal 4(%eax,%ecx), %eax\n\t"
            "movl %eax, -0x28(%ebp)\n\tpushl $0x4D0E25\n\tret\n"
            "2:\n\timull $0x88, -0x48(%ebp), %ecx\n\tmovl -0x38(%ebp), %edx\n\tleal 0x12c(%edx,%ecx), %eax\n\t"
            "movl %eax, -0x28(%ebp)\n\tpushl $0x4D0E25\n\tret\n"
            "3:\n\tpushl $0x4D0DC5\n\tret");
}
KTEXT __attribute__((naked)) void trx_cnt_h(void)         /* 0x4D1210 (mov [edx+0x128],eax): count eax, player edx */
{
    __asm__("pushal\n\tpushl %eax\n\tpushl %edx\n\tcall trx_store\n\taddl $8, %esp\n\tpopal\n\t"
            "cmpl $0x46, %eax\n\tjbe 1f\n\tmovl $0x46, %eax\n"
            "1:\n\tmovl %eax, 0x128(%edx)\n\tpushl $0x4D1216\n\tret");
}
KTEXT __attribute__((naked)) void trx_roster_h(void)      /* 0x423737 GetTroopRoster body (mov eax,[ebp-4]; add eax,0x128) */
{
    __asm__("pushal\n\tpushl -4(%ebp)\n\tcall trx_get\n\taddl $4, %esp\n\tmovl %eax, trx_r\n\tpopal\n\t"
            "movl trx_r, %eax\n\tpushl $0x42373F\n\tret");
}
