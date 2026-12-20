/* stand-ins for the MSVC CRT helpers her routines call (cdecl, same contracts); her CRT picks speed paths from CPU flags its
   start-up stored, so the copies would carry the harness machine's flags - these are plain byte loops instead. */
typedef unsigned int size_t;
void *k_memset(void *d, int c, size_t n){ unsigned char *p=d; while(n--) *p++=(unsigned char)c; return d; }
void *k_memmove(void *d, const void *s, size_t n){ unsigned char *a=d; const unsigned char *b=s;
  if(a>b && a<b+n){ while(n--) a[n]=b[n]; } else { for(size_t i=0;i<n;i++) a[i]=b[i]; } return d; }
int k_strcpy_s(char *d, size_t sz, const char *s){ if(!d||!sz) return 22; if(!s){ d[0]=0; return 22; }
  for(size_t i=0;i<sz;i++){ d[i]=s[i]; if(!s[i]) return 0; } d[0]=0; return 34; }
int k_strcat_s(char *d, size_t sz, const char *s){ if(!d||!sz) return 22; if(!s){ d[0]=0; return 22; }
  size_t i=0; while(i<sz&&d[i]) i++; if(i==sz){ d[0]=0; return 22; }
  for(size_t j=0;i<sz;i++,j++){ d[i]=s[j]; if(!s[j]) return 0; } d[0]=0; return 34; }
int k_stricmp(const char *a, const char *b){ for(;;){ int x=(unsigned char)*a++, y=(unsigned char)*b++;
  if(x>='A'&&x<='Z') x+=32; if(y>='A'&&y<='Z') y+=32; if(x!=y||!x) return x-y; } }
char *k_strrchr(const char *s, int c){ const char *r=0; c=(char)c; for(;;s++){ if(*s==c) r=s; if(!*s) return (char*)r; } }
__attribute__((naked)) void k_ret(void){ __asm__("ret"); }
__attribute__((naked)) void k_sqrtsd(void){ __asm__("sqrtsd %xmm0,%xmm0\n ret"); }   /* __libm_sse2_sqrt_precise: only reached for x<0 -> NaN */
