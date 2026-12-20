/* Runs the launcher's real check_thread against scripted GitHub answers. */
#include "lc.c"
#include <stdio.h>
void *calloc(unsigned long,unsigned long); void *realloc(void*,unsigned long); void free(void*); void *malloc(unsigned long);
char *strstr(const char*,const char*); int strcmp(const char*,const char*); char *strcpy(char*,const char*); char *strcat(char*,const char*); char *strchr(const char*,int); unsigned long strlen(const char*);
typedef struct { const char *url_part; int code; DWORD err; const char *file; const char *hdr_left, *hdr_reset; } RESP;
static RESP *script; static int nscript; static DWORD lasterr; static int calls;
static const RESP *cur; static char *body; static size_t blen, bpos; static char log_[4000];
static char *u8(LPCWSTR w){ static char b[16][2048]; static int k; char *o=b[k++&15]; int i=0; for(;w&&w[i]&&i<2047;i++) o[i]=(char)w[i]; o[i]=0; return o; }
void *HeapAlloc(HANDLE h, DWORD f, SIZE_T n){ return calloc(1,n); }
void *HeapReAlloc(HANDLE h, DWORD f, void *p, SIZE_T n){ return realloc(p,n); }
BOOL HeapFree(HANDLE h, DWORD f, void *p){ free(p); return 1; }
int MultiByteToWideChar(UINT cp, DWORD f, const char *s, int n, LPWSTR w, int cap){ if(n<0) n=strlen(s)+1; int k=0; for(int i=0;i<n;){ unsigned c=(unsigned char)s[i]; unsigned v; int l;
  if(c<0x80){v=c;l=1;} else if((c>>5)==6){v=c&31;l=2;} else if((c>>4)==14){v=c&15;l=3;} else {v=c&7;l=4;}
  for(int j=1;j<l;j++) v=(v<<6)|(s[i+j]&63); i+=l; if(v>0xFFFF){ if(w&&k<cap) w[k]=0xFFFD; k++; } else { if(w&&k<cap) w[k]=v; k++; } }
  return n>0 && s[n-1]==0 ? k : k; }
BOOL PostMessageW(HWND h, UINT m, WPARAM w, LPARAM l){ return 1; }
void Sleep(DWORD ms){}
DWORD GetLastError(void){ return lasterr; }
static UINT64 NOW = 1796000000ULL;
void GetSystemTimeAsFileTime(UINT64 *ft){ *ft = (NOW + 11644473600ULL) * 10000000ULL; }
BOOL WinHttpCrackUrl(LPCWSTR url, DWORD l, DWORD f, URL_COMPONENTS *uc){ char *u=u8(url); char *h=strstr(u,"://")+3; char *p=strchr(h,'/');
  int i=0; for(;h+i<p;i++) uc->lpszHostName[i]=h[i]; uc->lpszHostName[i]=0; i=0; for(;p[i];i++) uc->lpszUrlPath[i]=p[i]; uc->lpszUrlPath[i]=0; uc->nScheme=2; uc->nPort=443; return 1; }
static char host_[256];
HINTERNET WinHttpOpen(LPCWSTR a, DWORD b, LPCWSTR c, LPCWSTR d, DWORD e){ return (HINTERNET)1; }
BOOL WinHttpSetOption(HINTERNET h, DWORD o, void *b, DWORD l){ return 1; }
HINTERNET WinHttpConnect(HINTERNET s, LPCWSTR h, WORD p, DWORD r){ strcpy(host_,u8(h)); return (HINTERNET)2; }
HINTERNET WinHttpOpenRequest(HINTERNET c, LPCWSTR v, LPCWSTR path, LPCWSTR a, LPCWSTR b, LPCWSTR *t, DWORD f){
  char full[2400]; snprintf(full,sizeof full,"%s%s",host_,u8(path)); calls++; cur=0;
  for(int i=0;i<nscript;i++) if(strstr(full,script[i].url_part)){ cur=&script[i]; break; }
  strcat(log_, full); strcat(log_, cur? (cur->code? " -> answered\n":" -> no answer\n") : " -> UNSCRIPTED\n");
  return (HINTERNET)3; }
BOOL WinHttpSendRequest(HINTERNET r, LPCWSTR h, DWORD hl, void *o, DWORD ol, DWORD tl, ULONG_PTR c){
  if(!cur||!cur->code){ lasterr=cur?cur->err:12007; return 0; }
  free(body); body=0; blen=bpos=0;
  if(cur->file){ FILE *f=fopen(cur->file,"rb"); fseek(f,0,2); blen=ftell(f); rewind(f); body=malloc(blen); fread(body,1,blen,f); fclose(f); }
  return 1; }
BOOL WinHttpReceiveResponse(HINTERNET r, void *x){ return 1; }
BOOL WinHttpQueryHeaders(HINTERNET r, DWORD lvl, LPCWSTR name, void *buf, DWORD *len, DWORD *idx){
  if(lvl==(19|0x20000000)){ *(DWORD*)buf=cur->code; return 1; }
  if(lvl==(5|0x20000000)){ *(DWORD*)buf=(DWORD)blen; return 1; }
  if(lvl==65535){ const char *v=0; char *n=u8(name); if(!strcmp(n,"X-RateLimit-Remaining")) v=cur->hdr_left; else if(!strcmp(n,"X-RateLimit-Reset")) v=cur->hdr_reset;
    if(!v) return 0; WCHAR *w=buf; int i=0; for(;v[i];i++) w[i]=v[i]; w[i]=0; return 1; }
  return 0; }
BOOL WinHttpQueryDataAvailable(HINTERNET r, DWORD *n){ *n = blen-bpos > 8192 ? 8192 : (DWORD)(blen-bpos); return 1; }
BOOL WinHttpReadData(HINTERNET r, void *b, DWORD n, DWORD *got){ memcpy(b,body+bpos,n); bpos+=n; *got=n; return 1; }
BOOL WinHttpCloseHandle(HINTERNET h){ return 1; }
static int bad;
static void run(const char *name, int tester, RESP *s, int n, const char *want_status, const char *want_tag, const char *want_url_part){
  script=s; nscript=n; calls=0; log_[0]=0; opt_test=tester; installed[0]=0; installed_note[0]=0; hs=0;
  check_thread(0);
  char *st=u8(status), *tg=u8(rel_tag), *ru=u8(rel_url);
  int ok = strstr(st,want_status) && (!want_tag || !strcmp(tg,want_tag)) && (!want_url_part || strstr(ru,want_url_part));
  if(!ok) bad++;
  printf("%s %s\n   status: %s\n   release: %s  installer: %s\n   launcher update: %s  crusaders: %s\n%s", ok?"ok  ":"FAIL", name, st, tg, ru, u8(launcher_url), u8(crus_url), log_);
}
int main(void){
  heap=(HANDLE)1;
  char reset[32]; snprintf(reset,sizeof reset,"%llu", NOW+25*60-10);
  RESP okall[]={ {"releases?per_page=6",200,0,"list.json"}, {"releases/latest",200,0,"latest.json"}, {"test-builds/tag.txt",200,0,"tag.txt"}, {"test-builds/title.txt",200,0,"title.txt"},{"stable/tag.txt",200,0,"stag.txt"},{"stable/title.txt",200,0,"stitle.txt"} };
  run("tester, GitHub fine", 1, okall, 6, "New version available: v1.5.1 Test 43", "v1.5.1-test43", "v1.5.1-test43_Install.bat");
  run("non-tester, GitHub fine (official release is 40th - was 'No release found yet')", 0, okall, 6, "New version available: Battle for Bersia MP v1.5.01", "v1.5.01", "v1.5.01_Install.bat");
  RESP rl[]={ {"api.github.com",403,0,"rl.json","0",reset}, {"test-builds/tag.txt",200,0,"tag.txt"}, {"test-builds/title.txt",200,0,"title.txt"},{"stable/tag.txt",200,0,"stag.txt"},{"stable/title.txt",200,0,"stitle.txt"} };
  rl[0].hdr_reset=reset;
  run("tester, hourly limit used up -> plain-file fallback", 1, rl, 5, "(GitHub's hourly limit for this internet connection is used up - try again in 25 minutes.)", "v1.5.1-test43", "releases/download/v1.5.1-test43/BattleForBersiaMP_v1.5.1-test43_Install.bat");
  run("non-tester, hourly limit used up -> plain-file fallback", 0, rl, 5, "New version available: Battle for Bersia MP v1.5.01 (GitHub's hourly limit", "v1.5.01", "releases/download/v1.5.01/BattleForBersiaMP_v1.5.01_Install.bat");
  RESP blocked[]={ {"github",0,12029,0} , {"githubusercontent",0,12029,0} };
  run("everything blocked (firewall)", 1, blocked, 2, "Could not connect to GitHub - a firewall or antivirus may be blocking the launcher. You can still play.", "", 0);
  RESP nonet[]={ {"github",0,12007,0} };
  run("no internet", 0, nonet, 1, "No internet connection (github.com could not be found). You can still play.", "", 0);
  RESP tls[]={ {"api.github.com",0,12175,0}, {"test-builds/tag.txt",200,0,"tag.txt"}, {"test-builds/title.txt",200,0,"title.txt"} };
  run("tester, secure connection to the API fails, plain files work", 1, tls, 3, "(The secure connection to GitHub failed", "v1.5.1-test43", 0);
  RESP listfail[]={ {"releases?per_page=6",502,0,"rl.json"}, {"releases/latest",200,0,"latest.json"}, {"test-builds/tag.txt",200,0,"tag.txt"}, {"test-builds/title.txt",200,0,"title.txt"} };
  run("tester, list fails but official works -> NOT offered the official one (no going backwards)", 1, listfail, 4, "Test 43", "v1.5.1-test43", 0);
  RESP newer[]={ {"releases?per_page=6",200,0,"list_l1010.json"}, {"releases/latest",200,0,"latest.json"} };
  run("a newer launcher (1.0.10) in a release -> offered", 1, newer, 2, "New version available", "v1.5.1-test43", 0);
  printf("launcher_url after 1.0.10 test: %s\n", u8(launcher_url));
  if(!strstr(u8(launcher_url),"1.0.10")) { bad++; printf("FAIL launcher update not offered\n"); }
  run("1.0.6 in the releases -> not offered (older than 1.0.7)", 1, okall, 6, "Test 43", "v1.5.1-test43", 0);
  if(u8(launcher_url)[0]) { bad++; printf("FAIL older launcher offered\n"); }
  printf("problems %d\n", bad); return bad!=0;
}
