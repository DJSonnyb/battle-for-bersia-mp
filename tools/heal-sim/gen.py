import re
src=open('/home/claude/battle-for-bersia-mp/net/heal.c').read()
def cut(name):
    global src
    i=src.index(name); st=src.rfind('\n',0,i)+1; j=src.index('{',i); d=0; k=j
    while True:
        if src[k]=='{': d+=1
        elif src[k]=='}':
            d-=1
            if d==0: break
        k+=1
    src=src[:st]+src[k+1:]
for n in ('char *hl_troop(','int hl_ntroops(','int hl_nunits(','char *hl_unit(','char *hl_anim('): cut(n)
R=[('((void (TC*)(void*, float*))0x5862F0)(u, p3);','mock_setpos(u, p3);'),('((void (TC*)(void*, float*))0x586500)(u, p2);','mock_setpos2(u, p2);'),
   ('char *v = *(char **)(u + 4); *(u32 *)(v + 0x14) = f->vt[0]; *(u32 *)(v + 0x18) = f->vt[1];','mock_vt_set(u, f->vt);'),
   ('char *v = *(char **)(u + 4); f->vt[0] = *(u32 *)(v + 0x14); f->vt[1] = *(u32 *)(v + 0x18);','mock_vt_get(u, f->vt);'),
   ('*(u32 *)0xA62390','g_turn'),('*(char **)0xA62334','g_bm'),('void *(*al)(u32) = (void *(*)(u32))0x8D5E88;','void *(*al)(size_t) = malloc;')]
for a,b in R:
    assert a in src,a; src=src.replace(a,b)
hdr=open('hdr.txt').read() if False else r'''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned u32; typedef int i32;
#define KTEXT
#define TC
extern i32 g_turn; extern char *g_bm;
extern int ls_on, ls_my, net_spec;
int ls_add(int pid, const unsigned char *d, int len); int ls_room(int len);
void ls_log(const char *f, ...);
static u32 ls_mix(u32 h, u32 v) { h ^= v; h *= 16777619u; return h; }
char *hl_troop(char *bm, int p, int j); int hl_ntroops(char *bm, int p); int hl_nunits(char *t); char *hl_unit(char *t, int k); char *hl_anim(char *u);
void mock_setpos(char *u, float *p); void mock_setpos2(char *u, float *p); void mock_vt_set(char *u, u32 *v); void mock_vt_get(char *u, u32 *v);
'''
for P in ('A','B'):
    s=re.sub(r'\bhl_(?!troop\b|ntroops\b|nunits\b|unit\b|anim\b)', P+'_hl_', src); h=hdr
    for nm in ('g_turn','g_bm','ls_on','ls_my','net_spec','ls_add','ls_room','ls_log','hl_troop','hl_ntroops','hl_nunits','hl_unit','hl_anim','mock_setpos','mock_setpos2','mock_vt_set','mock_vt_get'):
        h=re.sub(r'\b%s\b'%nm,P+'_'+nm,h); s=re.sub(r'\b%s\b'%nm,P+'_'+nm,s)
    s=s.replace(P+'_ls_log(','ls_logx("'+P+'", '); h=h.replace('void '+P+'_ls_log(const char *f, ...);','void ls_logx(const char *who, const char *f, ...);')
    open('pc%s.c'%P,'w').write(h+s)
