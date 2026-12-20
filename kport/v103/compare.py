import pickle,struct,sys,capstone,re
from capstone.x86 import *
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32); md.detail=True
EX=open('/mnt/user-data/attachments/f42b09a3-1490-5fae-8d0b-667a7c7a7ca7/cd760580-Heroes.exe','rb').read()
import pefile; pe=pefile.PE(data=EX); EIMG=bytearray(pe.get_memory_mapped_image())
def ld(p):
    try: return pickle.load(open(p,'rb'))
    except FileNotFoundError: return None
def after(r):
    img=bytearray(EIMG)
    for a,o,n in r['diff']: img[a-0x400000:a-0x400000+len(n)]=bytes(n)
    return img
import json,bisect
FN=sorted(x[0] for x in json.load(open('/tmp/fnidx.json'))); FNN={x[0]:x[1] for x in json.load(open('/tmp/fnidx.json'))}
def fname(a):
    i=bisect.bisect_right(FN,a)-1; return FNN[FN[i]] if i>=0 else '?'
def instrs_covering(img,a,n):
    i=bisect.bisect_right(FN,a)-1; st=FN[i]
    if a-st<0x4000:
        L=[]
        for ins in md.disasm(bytes(EIMG[st-0x400000:a-0x400000+n+16]),st):
            L.append(ins)
            if ins.address+ins.size>a: break
        # L: original instrs before a; last one may overlap a
        st2=L[-1].address if L and L[-1].address+L[-1].size>a else a
        if L and L[-1].address+L[-1].size<=a: st2=a
        out=[]
        for ins in md.disasm(bytes(img[st2-0x400000:st2-0x400000+n+32]),st2):
            if ins.address>=a+n: break
            out.append(ins)
        return out
    return instrs_covering_old(img,a,n)
def instrs_covering_old(img,a,n):
    # decode from a function-ish start: back up up to 16 bytes and find a decode that lands on a
    for back in range(0,16):
        st=a-back; L=[]; ok=False
        for i in md.disasm(bytes(img[st-0x400000:st-0x400000+back+n+16]),st):
            L.append(i)
            if i.address<=a<i.address+i.size: ok=True
            if i.address>=a+n: break
        if ok and L and L[0].address==st and all(L[j].address+L[j].size==L[j+1].address for j in range(len(L)-1)):
            return [i for i in L if i.address+i.size>a and i.address<a+n]
    return []
def refs(i):
    out=[]
    for op in i.operands:
        if op.type==X86_OP_IMM: v=op.imm&0xffffffff
        elif op.type==X86_OP_MEM and op.mem.base==0 and op.mem.index==0: v=op.mem.disp&0xffffffff
        else: continue
        out.append(v)
    return out
def dll_code(r,t,maxn=600):
    img=r['dll']; s=[]
    if 0x34000000<=t<0x35000000: return ['valloc:'+r['valloc'][0][1][:256].hex()]
    if not(0x10000000<=t<0x10000000+len(img)): return None
    for i in md.disasm(img[t-0x10000000:t-0x10000000+0x4000],t):
        op=re.sub(r'0x1[0-9a-f]{7}','G',i.op_str); s.append(i.mnemonic+' '+op)
        if i.mnemonic=='ret' or len(s)>maxn: break
        if i.mnemonic=='jmp' and not i.op_str.startswith('0x'): break
    return s
def summarize(r):
    img=after(r); res={}
    for a,o,n in r['diff']:
        for i in instrs_covering(img,a,len(n)):
            for v in refs(i):
                if 0x10000000<=v<0x10100000 or 0x34000000<=v<0x35000000:
                    kind='code' if i.mnemonic in('call','jmp') or i.mnemonic.startswith('j') else 'data'
                    if kind=='code': val=dll_code(r,v)
                    else: val=bytes(r['dll'][v-0x10000000:v-0x10000000+8]).hex() if v<0x34000000 else 'valloc'
                    res[i.address]=(i.mnemonic,kind,hex(v),val)
            if i.address not in res: res[i.address]=(i.mnemonic+' '+i.op_str,'plain',None,None)
    return res
for k in sys.argv[1:]:
    k1={'SaveSlots':'SaveSlots99'}.get(k,k)
    a=ld(f'/tmp/kp101/res/res_{k1}.pkl'); b=ld(f'/tmp/kp103/res_{k}.pkl')
    nb={x[0] for x in ld('/tmp/kp103/res_NONE.pkl')['diff']}
    b['diff']=[x for x in b['diff'] if x[0] not in nb]
    sb=summarize(b)
    if not a:
        print(f'== {k}: NEW in 1.0.3');
        for ad,v in sorted(sb.items()): print(f'   {ad:#x} {v[0]} {v[1]} {v[2] or ""} {("%d instrs"%len(v[3])) if isinstance(v[3],list) else (v[3] or "")}')
        continue
    sa=summarize(a)
    print(f'== {k} [{", ".join(sorted(set(fname(x[0]) for x in b["diff"])))}]: instrs 1.0.1 {len(sa)} / 1.0.3 {len(sb)}')
    for ad in sorted(set(sa)|set(sb)):
        x=sa.get(ad); y=sb.get(ad)
        if x is None or y is None: print(f'   {ad:#x} only in {"1.0.3" if x is None else "1.0.1"}: {(y or x)[0]}'); continue
        if x[1]=='plain': st='same' if x[0]==y[0] else f'DIFF {x[0]} | {y[0]}'
        elif x[1]=='data': st='same const' if x[3]==y[3] else f'CONST {x[3]} -> {y[3]}'
        else: st='same routine' if x[3]==y[3] else f'ROUTINE CHANGED ({len(x[3] or [])} -> {len(y[3] or [])} instrs)'
        print(f'   {ad:#x} {y[0]:<6} {st}')

def reach(r,t,lim=200):
    img=r['dll']; seen={}; todo=[t]
    while todo and len(seen)<lim:
        f=todo.pop()
        if f in seen or not(0x10000000<=f<0x10000000+len(img)): continue
        body=[]; far=f
        for i in md.disasm(img[f-0x10000000:f-0x10000000+0x6000],f):
            op=re.sub(r'0x1[0-9a-f]{7}','G',i.op_str); body.append(i.mnemonic+' '+op)
            if i.mnemonic=='call' and i.op_str.startswith('0x'): todo.append(int(i.op_str,16))
            if i.mnemonic.startswith('j') and i.op_str.startswith('0x'):
                tg=int(i.op_str,16)
                if tg>far and tg-f<0x3000: far=tg
                if i.mnemonic=='jmp' and (tg<f or tg-f>=0x3000): todo.append(tg)
            if i.mnemonic=='ret' and i.address>=far: break
            if i.mnemonic=='jmp' and not i.op_str.startswith('0x') and i.address>=far: break
        seen[f]=tuple(body)
    return seen
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='--deep':
    pass
