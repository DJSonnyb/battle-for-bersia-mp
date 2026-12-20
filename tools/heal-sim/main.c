#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
typedef unsigned u32; typedef int i32;
#define NP 2
#define NT 3
#define NS 5
#define D 5
#define US 0x1B0                   /* unit bytes (Urukubarr's momentum fields at +0x198..+0x1A0) */
typedef struct { unsigned char u[NP][NT][NS][US]; float an[NP][NT][NS][15]; u32 vt[NP][NT][NS][2]; } world;
static world W[2];
void ls_logx(const char *who, const char *f, ...) { va_list a; va_start(a, f); printf("[%s] ", who); vprintf(f, a); printf("\n"); va_end(a); }
typedef struct { int n; int pid[64]; int len[64]; unsigned char d[64][2048]; } bund;
static bund open_[2], bk[400][2];
static int full[2];
#define MK(P, I) \
 i32 P##_g_turn; char *P##_g_bm = (char*)1; int P##_ls_on = 1, P##_ls_my = I, P##_net_spec = 0; \
 int P##_ls_room(int len) { return !full[I] && len < 1400; } \
 int P##_ls_add(int pid, const unsigned char *d, int len) { bund *b=&open_[I]; b->pid[b->n]=pid; b->len[b->n]=len; memcpy(b->d[b->n], d, len); b->n++; return 1; } \
 int P##_hl_ntroops(char *bm, int p) { return p < NP ? NT : 0; } \
 char *P##_hl_troop(char *bm, int p, int j) { return (p < NP && j < NT) ? (char*)(long)(1000 + p * 100 + j) : 0; } \
 int P##_hl_nunits(char *t) { return NS; } \
 char *P##_hl_unit(char *t, int k) { long v=(long)t-1000; return (char*)W[I].u[v/100][v%100][k]; } \
 static void P##_ids(char *u, int *p, int *j, int *k) { long o = u - (char*)W[I].u; o /= US; *k = o % NS; o /= NS; *j = o % NT; *p = o / NT; } \
 char *P##_hl_anim(char *u) { int p,j,k; P##_ids(u,&p,&j,&k); return (char*)W[I].an[p][j][k]; } \
 void P##_mock_setpos(char *u, float *q) { memcpy(u + 0x44, q, 12); } \
 void P##_mock_setpos2(char *u, float *q) { memcpy(u + 0x74, q, 8); } \
 void P##_mock_vt_set(char *u, u32 *v) { int p,j,k; P##_ids(u,&p,&j,&k); W[I].vt[p][j][k][0]=v[0]; W[I].vt[p][j][k][1]=v[1]; } \
 void P##_mock_vt_get(char *u, u32 *v) { int p,j,k; P##_ids(u,&p,&j,&k); v[0]=W[I].vt[p][j][k][0]; v[1]=W[I].vt[p][j][k][1]; }
MK(A, 0)
MK(B, 1)
void A_hl_alloc_reset(int); void B_hl_alloc_reset(int);
void A_hl_round(char*, i32); void B_hl_round(char*, i32);
void A_hl_after(void); void B_hl_after(void);
int A_hl_order(int, int, const unsigned char*, int); int B_hl_order(int, int, const unsigned char*, int);
static void sim(world *w, int t) {
  for (int p=0;p<NP;p++) for (int j=0;j<NT;j++) for (int k=0;k<NS;k++) { unsigned char *u=w->u[p][j][k]; if (!u[0x3c]) continue;
    float *x=(float*)(u+0x44), *z=(float*)(u+0x48), *vx=(float*)(u+0x6c), *vz=(float*)(u+0x70);
    *x += *vx * 1.37f; *z += *vz * 0.91f; if ((t + k) % 17 == 0) { *vx = -*vx; }
    if (*(u32*)u == 0x98FC20 && u[0x1a0]) { *x += *(float*)(u+0x198); *z += *(float*)(u+0x19c); }   /* K2PlayerOgre::Update momentum */
    float *an=w->an[p][j][k]; an[9]=*x; an[11]=*z; an[6] = *vx; w->vt[p][j][k][0] += 1; }
}
static int same(void){ unsigned char a=W[0].u[1][2][4][0x50], b=W[1].u[1][2][4][0x50]; W[1].u[1][2][4][0x50]=a; int r = !memcmp(W[0].u,W[1].u,sizeof W[0].u); W[1].u[1][2][4][0x50]=b; return r && !memcmp(W[0].an,W[1].an,sizeof W[0].an) && !memcmp(W[0].vt,W[1].vt,sizeof W[0].vt); }
int main(int argc, char **argv) {
  int scen = argc > 1 ? atoi(argv[1]) : 0;
  srand(5);
  for (int p=0;p<NP;p++) for (int j=0;j<NT;j++) for (int k=0;k<NS;k++) { unsigned char *u=W[0].u[p][j][k]; for (int i=0;i<US;i++) u[i]=rand(); u[0x3c]=1; for (int o=0x44;o<0xA0;o+=4) *(float*)(u+o) = (float)(rand()%1000)/7.0f;
     float f[]={100.f+p*50+j*10+k, 200.f+k, 5.f}; memcpy(u+0x44,f,12); float v[]={0.5f+k*0.1f, -0.3f}; memcpy(u+0x6c,v,8); }
  W[0].u[1][2][4][0x3c]=0;                       /* an inactive soldier */
  { unsigned char *o=W[0].u[1][0][0]; *(u32*)o = 0x98FC20; memset(o+0x198, 0, 9); }   /* player 1 troop 0's hero is an Ogre (Urukubarr) */
  memcpy(&W[1], &W[0], sizeof W[0]);
  W[1].u[1][2][4][0x50] ^= 0x5A;                 /* garbage that differs in the inactive soldier (must be ignored) */
  A_hl_alloc_reset(1); B_hl_alloc_reset(1);
  int firstsame=-1, desync_at=-1;
  for (int N=1; N<=400; N++) {
    A_g_turn = B_g_turn = N;
    if (N > 1 && (N-1) % 30 == 0) { A_hl_round((char*)1, N-1); B_hl_round((char*)1, N-1); }
    if (N + D < 400) { bk[N+D][0] = open_[0]; bk[N+D][1] = open_[1]; }
    open_[0].n = open_[1].n = 0;
    if (N > D) {
      for (int s=0;s<2;s++) for (int i=0;i<bk[N][s].n;i++) { A_hl_order(s, bk[N][s].pid[i], bk[N][s].d[i], bk[N][s].len[i]); B_hl_order(s, bk[N][s].pid[i], bk[N][s].d[i], bk[N][s].len[i]); }
      A_hl_after(); B_hl_after();
    }
    sim(&W[0], N); sim(&W[1], N);
    if (scen==0 && N == 100) { float *x=(float*)(W[1].u[1][0][3]+0x44); *x += 0.001f; W[1].an[1][0][3][9] = *x; printf("drift injected on B at turn 100\n"); }
    if (scen==1 && N == 100) { float *x=(float*)(W[0].u[0][1][2]+0x48); *x -= 0.5f; printf("drift injected on host A at turn 100\n"); }
    if (scen==2 && N == 100) { W[1].u[0][2][1][0x3c] = 0; printf("soldier gone on B only at turn 100 (cannot heal)\n"); }
    if (scen==3 && N == 100) { *(float*)(W[1].u[0][0][0]+0x9c) += 1; *(float*)(W[1].u[0][0][4]+0x54) += 0.01f; W[1].vt[0][0][0][1] ^= 1; full[0]=1; printf("two drifts on B, host's bundle full for a while\n"); }
    if (scen==3 && N == 170) full[0]=0;
    if (scen==4 && N == 100) { for (int p=0;p<NP;p++) for (int j=0;j<NT;j++) for (int k=0;k<2;k++) { *(float*)(W[1].u[p][j][k]+0x44) += 0.25f; W[1].an[p][j][k][9] += 0.25f; } printf("12 soldiers in 6 troops drifted on B\n"); }
    if (scen==5 && N == 100) { W[1].u[1][0][0][0x1a0] = 1; printf("Ogre's momentum flag set on B only at turn 100 (vector still zero: nothing moves)\n"); }
    if (scen==5 && N == 170) { for (int i=0;i<2;i++) { float v[2]={2.5f,-1.0f}; memcpy(W[i].u[1][0][0]+0x198, v, 8); } printf("turn 170: the Ogre's vector becomes non-zero on both (a grab)\n"); }
    if (scen==3 && (N==186||N==187)) printf("dbg N=%d bk0=%d bk1=%d next=%d\n", N, bk[N][0].n, bk[N][1].n, open_[0].n);
    int sm = same();
    if (N>100 && sm && firstsame<0) firstsame=N;
    if (!sm && N>100) firstsame=-1;
  }
  printf("scenario %d: worlds identical at the end: %s (identical since turn %d)\n", scen, same() ? "YES" : "NO", firstsame);
  return 0;
}
