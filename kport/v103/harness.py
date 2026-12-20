import struct, sys, pefile
from unicorn import *
from unicorn.x86_const import *
EXE='/mnt/user-data/attachments/f42b09a3-1490-5fae-8d0b-667a7c7a7ca7/cd760580-Heroes.exe'
import os
DLL=os.environ.get('KDLL','/tmp/kp103/dinput8.dll'); OUT=os.environ.get('KOUT','/tmp/kp103')
ONLY=sys.argv[1] if len(sys.argv)>1 else ''
ALL = ONLY=='*'
pe_e=pefile.PE(EXE); pe_d=pefile.PE(DLL)
EIMG=bytearray(pe_e.get_memory_mapped_image()); DIMG=bytearray(pe_d.get_memory_mapped_image())
mu=Uc(UC_ARCH_X86, UC_MODE_32)
def mapr(a,n): mu.mem_map(a,(n+0xfff)&~0xfff)
mapr(0x400000,len(EIMG)); mu.mem_write(0x400000,bytes(EIMG))
DB=0x10000000; mapr(DB,len(DIMG)); mu.mem_write(DB,bytes(DIMG))
# relocations not needed (loaded at preferred base)
STK=0x00100000; mapr(STK,0x100000)
HEAP=0x30000000; mapr(HEAP,0x4000000); hp=[HEAP]
VA=[0x34000000]; mapr(0x34000000,0x1000000); valloc=[]
TEB=0x3c000000; mapr(TEB,0x10000)
mu.mem_write(TEB, struct.pack('<I',0xffffffff)); mu.mem_write(TEB+0x18, struct.pack('<I',TEB)); mu.mem_write(TEB+0x30, struct.pack('<I',TEB+0x1000)); mu.mem_write(TEB+0x2c, struct.pack('<I',TEB+0x2000))
GDT=0x3d000000; mapr(GDT,0x1000)
def seg(base,limit,access,flags): return (limit&0xffff)|((base&0xffff)<<16)|(((base>>16)&0xff)<<32)|((access&0xff)<<40)|(((limit>>16)&0xf)<<48)|((flags&0xf)<<52)|(((base>>24)&0xff)<<56)
mu.mem_write(GDT+8*1, struct.pack('<Q', seg(0,0xfffff,0x93,0xc)))     # flat data ring0 (SS)
mu.mem_write(GDT+8*2, struct.pack('<Q', seg(TEB,0xfffff,0xf3,0xc)))   # TEB data ring3 (FS)
mu.reg_write(UC_X86_REG_GDTR,(0,GDT,0x1000,0x0))
mu.reg_write(UC_X86_REG_SS,0x08)
mu.reg_write(UC_X86_REG_FS,0x13)
STUB=0x3e000000; mapr(STUB,0x10000)
# imports
imps={}; k=0
for e in pe_d.DIRECTORY_ENTRY_IMPORT:
    for i in e.imports:
        nm=i.name.decode() if i.name else '#%d'%i.ordinal
        s=STUB+16*k; k+=1; imps[s]=nm
        mu.mem_write(i.address, struct.pack('<I',s)); mu.mem_write(s,b'\xc3')
def r32(a): return struct.unpack('<I',mu.mem_read(a,4))[0]
def w32(a,v): mu.mem_write(a,struct.pack('<I',v&0xffffffff))
def wstr(a):
    b=bytearray()
    while True:
        c=mu.mem_read(a+len(b),2)
        if c==b'\0\0': break
        b+=c
    return b.decode('utf-16le')
def astr(a):
    b=bytearray()
    while True:
        c=mu.mem_read(a+len(b),1)
        if c==b'\0': break
        b+=c
    return b.decode('latin1')
def halloc(n):
    p=(hp[0]+15)&~15; hp[0]=p+n+16; mu.mem_write(p,b'\0'*n); return p
tls={}; ntls=[1]; lasterr=[0]; log=[]
fake_mod={}
def ret(uc,val,nargs):
    sp=uc.reg_read(UC_X86_REG_ESP); ra=r32(sp)
    uc.reg_write(UC_X86_REG_EAX,val&0xffffffff); uc.reg_write(UC_X86_REG_ESP,sp+4+4*nargs); uc.reg_write(UC_X86_REG_EIP,ra)
def arg(i): return r32(mu.reg_read(UC_X86_REG_ESP)+4+4*i)
written={}
def H(uc,addr,size,ud):
    nm=imps.get(addr)
    if nm is None: return
    if nm not in ('HeapAlloc','HeapFree','EnterCriticalSection','LeaveCriticalSection','GetLastError','SetLastError','TlsGetValue','FlsGetValue','EncodePointer','DecodePointer','GetPrivateProfileIntW'): log.append(('call',nm,[hex(arg(i)) for i in range(4)],hex(r32(uc.reg_read(UC_X86_REG_ESP)))))
    a=arg
    if nm in ('HeapAlloc',): ret(uc,halloc(a(2)),3)
    elif nm=='HeapFree': ret(uc,1,3)
    elif nm=='GetProcessHeap': ret(uc,1,0)
    elif nm=='VirtualAlloc':
        n=(a(1)+0xfff)&~0xfff; p=a(0) if a(0) else VA[0]
        if a(0):
            try: mapr(p,n)
            except UcError: pass
        else: VA[0]+=n+0x1000
        valloc.append((p,n)); ret(uc,p,4)
    elif nm=='VirtualFree': ret(uc,1,3)
    elif nm=='VirtualProtect':
        if a(3): w32(a(3),0x20)
        ret(uc,1,4)
    elif nm=='FlushInstructionCache': ret(uc,1,3)
    elif nm=='GetCurrentProcess': ret(uc,0xffffffff,0)
    elif nm=='GetModuleHandleW':
        ret(uc,0x400000 if a(0)==0 else 0,1)
    elif nm=='GetModuleHandleExW':
        w32(a(2), DB if (a(0)&4) else 0x400000); ret(uc,1,3)
    elif nm=='GetModuleFileNameW':
        s='C:\\G\\Heroes.exe'; mu.mem_write(a(1),(s+'\0').encode('utf-16le')); ret(uc,len(s),3)
    elif nm=='GetSystemDirectoryW':
        s='C:\\W'; mu.mem_write(a(0),(s+'\0').encode('utf-16le')); ret(uc,len(s),2)
    elif nm=='GetPrivateProfileIntW':
        key=wstr(a(1)); v=1 if (ALL or key in ONLY.split(',')) else 0
        log.append(('ini',wstr(a(0)),key,a(2))); ret(uc,v,4)
    elif nm in ('LoadLibraryW','LoadLibraryExW'): ret(uc,0,1 if nm=='LoadLibraryW' else 3)
    elif nm=='GetProcAddress': ret(uc,0,2)
    elif nm in ('CreateFileA',): log.append(('CreateFileA',astr(a(0)))); ret(uc,0xffffffff,7)
    elif nm in ('GetFileAttributesA',): ret(uc,0xffffffff,1)
    elif nm in ('GetFileAttributesW',): ret(uc,0xffffffff,1)
    elif nm=='FindFirstFileA': ret(uc,0xffffffff,2)
    elif nm=='FindFirstFileExW': ret(uc,0xffffffff,6)
    elif nm=='GetLastError': ret(uc,lasterr[0],0)
    elif nm=='SetLastError': lasterr[0]=a(0); ret(uc,0,1)
    elif nm in ('EncodePointer','DecodePointer'): ret(uc,a(0),1)
    elif nm=='InitializeCriticalSectionAndSpinCount': ret(uc,1,2)
    elif nm=='InitializeCriticalSectionEx': ret(uc,1,3)
    elif nm in ('EnterCriticalSection','LeaveCriticalSection','DeleteCriticalSection','InitializeSListHead'): ret(uc,0,1)
    elif nm=='DisableThreadLibraryCalls': ret(uc,1,1)
    elif nm=='IsProcessorFeaturePresent': ret(uc,1 if a(0) in (6,10,23) else 0,1)
    elif nm=='QueryPerformanceCounter': w32(a(0),1); w32(a(0)+4,0); ret(uc,1,1)
    elif nm=='GetSystemTimeAsFileTime': w32(a(0),1); w32(a(0)+4,0); ret(uc,0,1)
    elif nm in ('GetCurrentProcessId','GetCurrentThreadId'): ret(uc,1,0)
    elif nm=='InitOnceExecuteOnce':
        # call fn(o,p,c) then return 1 - emulate by pushing a frame: simplest: jump into fn with our return
        o,f,p,c=a(0),a(1),a(2),a(3); sp=uc.reg_read(UC_X86_REG_ESP); ra=r32(sp)
        sp=sp+4+16                          # drop our args
        # push args for fn and a return into a small stub that sets eax=1 and returns to ra
        stub=STUB+0xF000; mu.mem_write(stub,b'\xb8\x01\x00\x00\x00\xc3')
        sp-=4; w32(sp,ra); sp-=4; w32(sp,c); sp-=4; w32(sp,p); sp-=4; w32(sp,o); sp-=4; w32(sp,stub)
        uc.reg_write(UC_X86_REG_ESP,sp); uc.reg_write(UC_X86_REG_EIP,f)
    elif nm in ('TlsAlloc','FlsAlloc'): ntls[0]+=1; ret(uc,ntls[0],0 if nm=='TlsAlloc' else 1)
    elif nm in ('TlsGetValue','FlsGetValue'): ret(uc,tls.get(a(0),0),1)
    elif nm in ('TlsSetValue','FlsSetValue'): tls[a(0)]=a(1); ret(uc,1,2)
    elif nm in ('TlsFree','FlsFree'): ret(uc,1,1)
    elif nm=='IsDebuggerPresent': ret(uc,0,0)
    elif nm=='GetStdHandle': ret(uc,0xffffffff,1)
    elif nm=='GetFileType': ret(uc,0,1)
    elif nm in ('GetACP','GetOEMCP'): ret(uc,1252,0)
    elif nm=='GetCommandLineA': p=halloc(4); mu.mem_write(p,b'h\0'); ret(uc,p,0)
    elif nm=='GetCommandLineW': p=halloc(4); mu.mem_write(p,'h\0'.encode('utf-16le')); ret(uc,p,0)
    elif nm=='GetEnvironmentStringsW': p=halloc(8); ret(uc,p,0)
    elif nm=='FreeEnvironmentStringsW': ret(uc,1,1)
    elif nm=='GetStartupInfoW': mu.mem_write(a(0),b'\0'*68); w32(a(0),68); ret(uc,0,1)
    elif nm=='GetCPInfo': mu.mem_write(a(1),b'\0'*20); w32(a(1),1); ret(uc,1,2)
    elif nm=='IsValidCodePage': ret(uc,1,1)
    elif nm=='MultiByteToWideChar':
        cp,fl,s,n,d,dn=[a(i) for i in range(6)]
        src=astr(s) if n==0xffffffff else bytes(mu.mem_read(s,n)).decode('latin1')
        if n==0xffffffff: src+='\0'
        if dn: mu.mem_write(d,src.encode('utf-16le')[:2*dn])
        ret(uc,len(src),6)
    elif nm=='WideCharToMultiByte':
        cp,fl,s,n,d,dn=[a(i) for i in range(6)]
        src=wstr(s)+'\0' if n==0xffffffff else bytes(mu.mem_read(s,2*n)).decode('utf-16le')
        if dn: mu.mem_write(d,src.encode('latin1','replace')[:dn])
        ret(uc,len(src),8)
    elif nm=='GetStringTypeW':
        n=a(2); 
        if n==0xffffffff: n=len(wstr(a(1)))
        mu.mem_write(a(3),b'\x00\x01'*n); ret(uc,1,4)
    elif nm=='LCMapStringW': ret(uc,0,6)
    elif nm=='SetUnhandledExceptionFilter': ret(uc,0,1)
    elif nm=='CloseHandle' or nm=='FindClose': ret(uc,1,1)
    elif nm=='ReadProcessMemory':
        h,src,dst,n,got=[a(i) for i in range(5)]
        mu.mem_write(dst,bytes(mu.mem_read(src,n)))
        if got: w32(got,n)
        ret(uc,1,5)
    elif nm=='WriteProcessMemory':
        h,dst,src,n,got=[a(i) for i in range(5)]
        mu.mem_write(dst,bytes(mu.mem_read(src,n)))
        if got: w32(got,n)
        ret(uc,1,5)
    elif nm=='Sleep': ret(uc,0,1)
    else:
        print('UNIMPLEMENTED', nm, 'ra', hex(r32(uc.reg_read(UC_X86_REG_ESP)))); uc.emu_stop()
mu.hook_add(UC_HOOK_CODE,H,begin=STUB,end=STUB+16*k)
RET=0x3f000000; mapr(RET,0x1000); mu.mem_write(RET,b'\xf4')
def call(fn,args):
    sp=STK+0xF0000
    for x in reversed(args): sp-=4; w32(sp,x)
    sp-=4; w32(sp,RET); mu.reg_write(UC_X86_REG_ESP,sp)
    mu.emu_start(fn,RET,count=int(os.environ.get('KCNT','0')))
entry=DB+pe_d.OPTIONAL_HEADER.AddressOfEntryPoint
try:
    call(entry,[DB,1,0])
except UcError as e:
    print('fault in DllMain',e,hex(mu.reg_read(UC_X86_REG_EIP)))
print('DllMain eax',hex(mu.reg_read(UC_X86_REG_EAX)))
out=halloc(16)
trace=[]
def TR(uc,addr,size,ud):
    if 0x10001560<=addr<0x10002400: trace.append(addr)
th=mu.hook_add(UC_HOOK_CODE,TR,begin=0x10001560,end=0x10002400) if not os.environ.get('KDLL') else None
try:
    call(DB+[e.address for e in pe_d.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'DirectInput8Create'][0],[0x400000,0x800,halloc(16),out,0])
except UcError as e:
    print('fault in DirectInput8Create',e,hex(mu.reg_read(UC_X86_REG_EIP)))
print('DirectInput8Create eax',hex(mu.reg_read(UC_X86_REG_EAX)),'eip',hex(mu.reg_read(UC_X86_REG_EIP)))
print('installer last addrs', [hex(x) for x in trace[-12:]], 'max', hex(max(trace)) if trace else None, 'n', len(trace))
inis=[x for x in log if x[0]=='ini']
print('ini reads', len(inis))
after=bytes(mu.mem_read(0x400000,len(EIMG)))
diff=[]; i=0
while i<len(EIMG):
    if after[i]!=EIMG[i]:
        j=i
        while j<len(EIMG) and (after[j]!=EIMG[j] or (j+1<len(EIMG) and after[j+1]!=EIMG[j+1]) or (j+2<len(EIMG) and after[j+2]!=EIMG[j+2])): j+=1
        diff.append((0x400000+i,EIMG[i:j],after[i:j])); i=j
    else: i+=1
print('exe ranges changed', len(diff), 'valloc', [(hex(p),hex(n)) for p,n in valloc])
import pickle
pickle.dump({'diff':diff,'valloc':[(p,bytes(mu.mem_read(p,n))) for p,n in valloc],'dll':bytes(mu.mem_read(DB,len(DIMG))),'log':log},open(OUT+'/res_%s.pkl'%os.environ.get('KNAME',ONLY.replace('*','ALL') or 'none'),'wb'))
for va,o,n in diff[:60]: print('  ',hex(va),len(o),o[:16].hex(),'->',n[:16].hex())
