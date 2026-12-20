"""Generate out/keaton_fixes.py from Keaton's Community Patch 1.0.3 (used with her permission).
Input: the harness result for the chosen ini keys (harness.py, KNAME=PORT) - her DLL image after its setup ran, the exe bytes it
changed and its VirtualAlloc blocks. Her runtime routines are moved into a new exe section (.kf3 at KF3_VA); every absolute
address is fixed with the DLL's own base relocations, rel32 branches are re-aimed, thread-local data becomes one static block.
Usage: python3 gen103.py RESULT.pkl HER_DLL ORIGINAL_EXE"""
import sys,struct,pickle,subprocess,re,json,bisect,os
import pefile,capstone
from capstone.x86 import X86_OP_IMM,X86_OP_MEM,X86_REG_FS
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
RES=pickle.load(open(sys.argv[1],'rb')); DLLF=sys.argv[2]; EXEF=sys.argv[3]
B=0x10000000; KF3_VA=0xB5B000
SKIP_SITES={0x69073B}     # Ellen effect lookup: we keep our own v68 lk_wrap on 0x6906B0 (hers would never match behind it)
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32); md.detail=True
dpe=pefile.PE(DLLF); SNAP=RES['dll']
SEC={s.Name.rstrip(b'\0').decode():(B+s.VirtualAddress,s.Misc_VirtualSize) for s in dpe.sections}
TEXT,RDATA,DATA=SEC['.text'],SEC['.rdata'],SEC['.data']
inT=lambda v: TEXT[0]<=v<TEXT[0]+TEXT[1]
inDLL=lambda v: B<=v<B+dpe.OPTIONAL_HEADER.SizeOfImage
inV=lambda v: 0x34000000<=v<0x35000000
RELOC=set()
for blk in dpe.DIRECTORY_ENTRY_BASERELOC:
    for e in blk.entries:
        if e.type==3: RELOC.add(B+e.rva)
IMPS={}
for d in dpe.DIRECTORY_ENTRY_IMPORT:
    for im in d.imports: IMPS[im.address]=im.name.decode()
TLS=dpe.DIRECTORY_ENTRY_TLS.struct
TLS_TPL=SNAP[TLS.StartAddressOfRawData-B:TLS.EndAddressOfRawData-B]; TLS_SIZE=len(TLS_TPL)+TLS.SizeOfZeroFill
SNAP=bytearray(SNAP)
PRE={0x1003c3ab:'0f85',0x1003c56b:'0f85',0x1003c527:'e8',0x1003c6f4:'e8'}   # cos/sin: MXCSR/x87-mode test -> always SSE2; x87 fallback -> trap
for a,op in PRE.items():
    assert SNAP[a-B:a-B+len(bytes.fromhex(op))]==bytes.fromhex(op),hex(a)
    SNAP[a-B:a-B+(6 if op=='0f85' else 5)]=(b'\x90'*6) if op=='0f85' else b'\xcc'*5
SNAP=bytes(SNAP)
epe=pefile.PE(EXEF); EIMG=bytes(epe.get_memory_mapped_image())
EIAT={}
for d in epe.DIRECTORY_ENTRY_IMPORT:
    for im in d.imports:
        if im.name: EIAT[im.name.decode()]=im.address
# ---- replacements for CRT helpers whose speed paths depend on the CPU flags her CRT start-up stored ----
def compile_repl(at):
    o='/tmp/kf3_repl'
    subprocess.run(['clang','-target','i686-unknown-elf','-Os','-fno-vectorize','-fno-slp-vectorize','-ffreestanding','-fno-builtin','-fno-pic','-fno-stack-protector','-msse2',
                    '-fno-asynchronous-unwind-tables','-c',os.path.join(HERE,'repl103.c'),'-o',o+'.o'],check=True)
    subprocess.run(['ld.lld','-Ttext=0x%x'%at,'-e','0',o+'.o','-o',o+'.elf'],check=True)
    subprocess.run(['llvm-objcopy','-O','binary','-j','.text',o+'.elf',o+'.bin'],check=True)
    sy={l.split()[2]:int(l.split()[0],16) for l in subprocess.run(['llvm-nm',o+'.elf'],capture_output=True,text=True).stdout.splitlines() if len(l.split())==3}
    b=open(o+'.bin','rb').read(); assert len(b)<=0x400,len(b)
    return b,sy
CRT=json.load(open(os.path.join(HERE,'crt103.json')))      # {"0x1002251d":"ret", "0x10024f90":"memset", ...}
CRT={int(k,16):v for k,v in CRT.items()}
# ---- function ranges ----
def func_range(s):
    far=s; tables=[]; a=s
    for i in md.disasm(SNAP[s-B:s-B+0x8000],s):
        if i.mnemonic=='int3' and i.address>far: return s,i.address,tables
        if (i.mnemonic.startswith('j') or i.mnemonic=='loop') and i.op_str.startswith('0x'):
            t=int(i.op_str,16)
            if s<t<s+0x8000 and t>far: far=t
        if i.mnemonic=='jmp' and '*4 + 0x' in i.op_str:
            tables.append(int(re.search(r'\*4 \+ (0x[0-9a-f]+)',i.op_str).group(1),16))
        a=i.address+i.size
    raise SystemExit('no end %x'%s)
# ---- roots: DLL code that the exe patches and the VirtualAlloc blocks reach ----
diff=[(a,bytes(o),bytes(n)) for a,o,n in RES['diff'] if a not in SKIP_SITES]
AIMG=bytearray(EIMG)
for a,o,n in diff: AIMG[a-0x400000:a-0x400000+len(n)]=n
FNS=json.load(open(os.path.join(HERE,'fnstarts.json')))   # starts of the exe functions her sites are in (decomp index)
def instrs_covering(img,a,n):
    i=bisect.bisect_right(FNS,a)-1; st=FNS[i]; L=None
    for ins in md.disasm(EIMG[st-0x400000:a-0x400000+16],st):
        L=ins
        if ins.address+ins.size>a: break
    st2=L.address if L and L.address<a<L.address+L.size else a
    out=[]
    for ins in md.disasm(bytes(img[st2-0x400000:st2-0x400000+n+32]),st2):
        if ins.address>=a+n: break
        out.append(ins)
    return out
def refs(ins):
    """(field offset in instruction, absolute value, kind) for rel32 branches and abs32 imm/disp"""
    r=[]
    if ins.mnemonic in('call','jmp') or (ins.mnemonic.startswith('j') and ins.size>=5):
        if ins.op_str.startswith('0x') and ins.imm_size==4: r.append((ins.imm_offset,int(ins.op_str,16),'rel'))
        elif ins.op_str.startswith('0x'): r.append((None,int(ins.op_str,16),'rel8'))
    if ins.disp_size==4: r.append((ins.disp_offset,struct.unpack_from('<I',ins.bytes,ins.disp_offset)[0],'abs'))
    if ins.imm_size==4 and not (ins.mnemonic in('call','jmp') or ins.mnemonic.startswith('j')): r.append((ins.imm_offset,struct.unpack_from('<I',ins.bytes,ins.imm_offset)[0],'abs'))
    return r
roots=set(); VB={p:b for p,b in RES['valloc']}
for a,o,n in diff:
    for ins in instrs_covering(AIMG,a,len(n)):
        for off,v,k in refs(ins):
            if inT(v): roots.add(v)
def vcode_end(b): return len(b.rstrip(b'\0'))
for p,b in VB.items():
    for ins in md.disasm(b[:vcode_end(b)],p):
        for off,v,k in refs(ins):
            if inT(v): roots.add(v)
for p in range(DATA[0],DATA[0]+DATA[1]-3,4):
    v=struct.unpack_from('<I',SNAP,p-B)[0]
    if inT(v): roots.add(v); print('data root',hex(p),hex(v))
funcs={}; todo=list(roots)
while todo:
    f=todo.pop()
    if f in funcs or f in CRT: continue
    s,e,tables=func_range(f); funcs[f]=e
    for t in tables:
        if not (s<=t<e): raise SystemExit('jump table %x outside %x-%x'%(t,s,e))
    for i in md.disasm(SNAP[s-B:e-B],s):
        for off,v,k in refs(i):
            if k=='rel8' and not (s<=v<e): raise SystemExit('short branch out of %x at %x'%(s,i.address))
            if inT(v) and not (s<=v<e):
                if k=='rel' or (i.address+off in RELOC): todo.append(v)
# ---- lay out .kf3 ----
code=bytearray(); new={}
def al(n,fill=b'\xcc'):
    while len(code)%n: code.extend(fill)
rb,sy=compile_repl(KF3_VA); code+=rb; al(0x400)
for f,nme in CRT.items(): new[f]=sy[nme]
for f in sorted(funcs):
    al(16); new[f]=KF3_VA+len(code); code+=SNAP[f-B:funcs[f]-B]
al(16); trap=KF3_VA+len(code); code+=b'\xcc'
# imports: exe IAT where the exe has them, else a lazy GetProcAddress slot
need=set()
for f,e in funcs.items():
    for r in RELOC:
        if f<=r<e:
            v=struct.unpack_from('<I',SNAP,r-B)[0]
            if v in IMPS and IMPS[v] not in EIAT: need.add(IMPS[v])
lazy={}; al(16)
slots=len(code); code+=b'\0'*(4*len(need))
kstr=KF3_VA+len(code); code+=b'kernel32.dll\0'
names={}
for n in sorted(need): names[n]=KF3_VA+len(code); code+=n.encode()+b'\0'
for i,n in enumerate(sorted(need)):
    al(16); t=KF3_VA+len(code); slot=KF3_VA+slots+4*i
    code+=b'\x60\x68'+struct.pack('<I',kstr)+b'\xff\x15'+struct.pack('<I',EIAT['GetModuleHandleA'])
    code+=b'\x68'+struct.pack('<I',names[n])+b'\x50\xff\x15'+struct.pack('<I',EIAT['GetProcAddress'])
    code+=b'\xa3'+struct.pack('<I',slot)+b'\x61\xff\x25'+struct.pack('<I',slot)
    struct.pack_into('<I',code,slots+4*i,t); lazy[n]=slot
# thread-local data: one static block (her TLS users all run on the game thread); fs:[0x2c] -> a one-entry array
al(16); tls_blk=KF3_VA+len(code); code+=TLS_TPL+b'\0'*TLS.SizeOfZeroFill
al(16); tls_arr=KF3_VA+len(code); code+=b'\0'*64
for k in range(16): struct.pack_into('<I',code,tls_arr-KF3_VA+4*k,tls_blk)
# VirtualAlloc blocks (code + tables)
vnew={}
for p in sorted(VB):
    al(16); vnew[p]=KF3_VA+len(code); code+=VB[p][:max(vcode_end(VB[p]),1)]
al(0x1000,b'\0'); rd_base=KF3_VA+len(code); code+=SNAP[RDATA[0]-B:RDATA[0]-B+RDATA[1]]
al(0x1000,b'\0'); da_base=KF3_VA+len(code); code+=SNAP[DATA[0]-B:DATA[0]-B+DATA[1]]
unm=[]
def m_addr(v,ctx):
    if v in new: return new[v]
    for f,e in funcs.items():
        if f<=v<e: return new[f]+(v-f)
    if v in IMPS: n=IMPS[v]; return EIAT[n] if n in EIAT else lazy[n]
    if RDATA[0]<=v<RDATA[0]+RDATA[1]: return rd_base+v-RDATA[0]
    if DATA[0]<=v<DATA[0]+DATA[1]: return da_base+v-DATA[0]
    for p in VB:
        if p<=v<p+len(VB[p]): return vnew[p]+(v-p)
    if inT(v): unm.append((v,ctx)); return trap
    return None
# relocate transplanted code
tlsfix=[]
for f,e in funcs.items():
    nf=new[f]
    for r in RELOC:
        if f<=r<e:
            v=struct.unpack_from('<I',SNAP,r-B)[0]; nv=m_addr(v,'code %x'%r)
            if nv is None: raise SystemExit('unmapped %x in code at %x'%(v,r))
            struct.pack_into('<I',code,nf-KF3_VA+r-f,nv)
    for i in md.disasm(SNAP[f-B:e-B],f):
        for off,v,k in refs(i):
            if k=='rel' and not (f<=v<e):
                nt=m_addr(v,'branch %x'%i.address)
                if nt is None: nt=v                                    # exe address (absolute target kept)
                p=nf+(i.address-f)+off; struct.pack_into('<i',code,p-KF3_VA,nt-(p+4))
        if i.prefix[0]==0x64 or b'\x64' == i.bytes[:1]:
            if i.mnemonic=='mov' and i.disp==0x2c and len(i.operands)==2 and i.operands[0].type==1:
                reg=i.reg_name(i.operands[0].reg); regno=['eax','ecx','edx','ebx','esp','ebp','esi','edi'].index(reg)
                rep=bytes([0xb8+regno])+struct.pack('<I',tls_arr); rep+=b'\x90'*(i.size-len(rep))
                o=nf-KF3_VA+(i.address-f); code[o:o+i.size]=rep; tlsfix.append(i.address)
            else: raise SystemExit('fs access %x %s %s'%(i.address,i.mnemonic,i.op_str))
# VirtualAlloc block code: re-aim rel32 branches to targets outside the block, fix abs DLL refs
for p in VB:
    b=VB[p]; n=vcode_end(b)
    for i in md.disasm(b[:n],p):
        for off,v,k in refs(i):
            if k=='rel8':
                assert p<=v<p+len(b),('short branch out of a VirtualAlloc block',hex(i.address)); continue
            fo=vnew[p]-KF3_VA+(i.address-p)+off
            if k=='rel' and not (p<=v<p+len(b)):
                nt=m_addr(v,'vblock') if (inDLL(v) or inV(v)) else v
                struct.pack_into('<i',code,fo,nt-(vnew[p]+(i.address-p)+off+4))
            elif k=='abs' and (inDLL(v) or inV(v)):
                struct.pack_into('<I',code,fo,m_addr(v,'vblock abs'))
# data copies: DLL relocations and runtime-written pointers into the DLL / VirtualAlloc blocks
for base,(sa,sz) in ((rd_base,RDATA),(da_base,DATA)):
    for p in range(sa,sa+sz-3):
        v=struct.unpack_from('<I',SNAP,p-B)[0]
        if p in RELOC or (sa==DATA[0] and p%4==0 and (inDLL(v) or inV(v))):
            r=m_addr(v,'data %x'%p)
            if r is not None: struct.pack_into('<I',code,base-KF3_VA+(p-sa),r)
# ---- exe patches ----
patches=[]
for a,o,n in diff:
    lo,hi=a,a+len(n); fields=[]
    for ins in instrs_covering(AIMG,a,len(n)):
        for off,v,k in refs(ins):
            if inDLL(v) or inV(v):
                if k=='rel8': raise SystemExit('short branch into DLL at %x'%ins.address)
                nv=m_addr(v,'exe %x'%ins.address)
                if nv is None: raise SystemExit('unmapped exe ref %x at %x'%(v,ins.address))
                fa=ins.address+off; fields.append((fa,nv,k)); lo=min(lo,fa); hi=max(hi,fa+4)
    nb=bytearray(AIMG[lo-0x400000:hi-0x400000])
    for fa,nv,k in fields:
        struct.pack_into('<i' if k=='rel' else '<I',nb,fa-lo,(nv-(fa+4)) if k=='rel' else nv)
    for q in range(len(nb)-3):
        v=struct.unpack_from('<I',nb,q)[0]
        assert not (inDLL(v) and v>=TEXT[0]) and not inV(v), ('left over DLL address',hex(lo+q),hex(v))
    patches.append((lo,bytes(EIMG[lo-0x400000:hi-0x400000]),bytes(nb)))
patches.sort()
for x,y in zip(patches,patches[1:]): assert x[0]+len(x[1])<=y[0],'overlap %x %x'%(x[0],y[0])
ky=json.load(open(os.path.join(HERE,'sites103.json')))      # site -> fix name (from the per-key harness runs)
def fixname(lo,n):
    for s,k in ky:
        if lo<=s<lo+n or s<=lo<s+8: return k
    return '?'
with open(os.path.join(ROOT,'out','keaton_fixes.py'),'w') as f:
    f.write('# Generated by kport/v103/gen103.py - Keaton (KeatonKuF) Community Patch 1.0.3 fixes, used with her permission.\n')
    f.write('KFIX_VA=0xB00000\nKFIX_BLOB=b""\nKFX_VA=0xB01000\nKFX_BLOB=b""\n')
    f.write('KF3_VA=0x%X\nKF3_BLOB=bytes.fromhex(%r)\nPATCHES=[\n'%(KF3_VA,code.hex()))
    for lo,o,nb in patches: f.write('  (%r,0x%X,bytes.fromhex(%r),bytes.fromhex(%r)),\n'%(fixname(lo,len(nb)),lo,o.hex(),nb.hex()))
    f.write(']\n')
print('kf3 size %#x funcs %d need %s tls-fixes %s'%(len(code),len(funcs),sorted(need),[hex(x) for x in tlsfix]))
print('patches',len(patches)); print('data/code pointers to untransplanted DLL code -> trap:',len(unm))
json.dump({'funcs':{hex(k):[hex(v),hex(new[k])] for k,v in funcs.items()},'unmapped':[[hex(v),c] for v,c in unm],'roots':sorted(hex(r) for r in roots)},open('/tmp/kf3_map.json','w'),indent=0)
