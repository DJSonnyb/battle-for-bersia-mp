exec(open('/tmp/emu/emu.py').read())
import subprocess
NS={}
for l in subprocess.run(['llvm-nm','/home/claude/battle-for-bersia-mp/net/net.elf'],capture_output=True,text=True).stdout.splitlines():
    p=l.split()
    if len(p)==3: NS[p[2]]=int(p[0],16)
logs=[]
def strat(a):
    b=bytes(mu.mem_read(a,80)); return b.split(b'\0')[0].decode('latin1')
LOGF=NS['ls_log']; mu.mem_write(LOGF,b'\xc3')
def hk(uc,addr,size,ud):
    if addr==LOGF:
        sp=uc.reg_read(UC_X86_REG_ESP); f=strat(r32(sp+4)); a=[r32(sp+8+4*i) for i in range(4)]
        args=[]
        for x,c in zip(a, [t for t in __import__('re').findall(r'%[sd]',f)]): args.append(strat(x) if c=='%s' else x)
        logs.append(f % tuple(args) if args else f)
mu.hook_add(UC_HOOK_CODE,hk,begin=LOGF,end=LOGF)
FS=HEAP+0xE000
mu.mem_write(FS, b'\xb8\x34\x12\x00\x00\xc2\x1c\x00')          # CreateFileA -> handle 0x1234
mu.mem_write(FS+0x10, b'\x8b\x44\x24\x10\x85\xc0\x74\x06\x8b\x4c\x24\x0c\x89\x08\xb8\x01\x00\x00\x00\xc2\x14\x00')   # WriteFile: *written = n, TRUE
mu.mem_write(FS+0x30, b'\x31\xc0\xc3')                              # GetTickCount
w32(0x988134,FS); w32(0x988140,FS+0x10); w32(0x9881a4,FS+0x30)
def wfh(uc,addr,size,ud):
    sp=uc.reg_read(UC_X86_REG_ESP); buf=r32(sp+8); n=r32(sp+12); logs.append(bytes(uc.mem_read(buf,n)).decode('latin1').strip())
mu.hook_add(UC_HOOK_CODE,wfh,begin=FS+0x10,end=FS+0x10)
loaded={}
def setup(mods, exports):
    S=HEAP+0x6000; code=S
    # GetModuleHandleA stub: compares name against table -> python hook
    mu.mem_write(S,b'\xc2\x04\x00'); mu.mem_write(S+8,b'\xc2\x08\x00')
    w32(0x988170,S); w32(0x98829C,S+8)
    def gmh(uc,addr,size,ud):
        sp=uc.reg_read(UC_X86_REG_ESP); n=strat(r32(sp+4)).lower(); uc.reg_write(UC_X86_REG_EAX, mods.get(n,0))
    def gpa(uc,addr,size,ud):
        sp=uc.reg_read(UC_X86_REG_ESP); m=r32(sp+4); n=strat(r32(sp+8)); uc.reg_write(UC_X86_REG_EAX, (HEAP+0x7200 if n=='wine_get_version' else 0x7000) if (m,n) in exports else 0)
    return mu.hook_add(UC_HOOK_CODE,gmh,begin=S,end=S), mu.hook_add(UC_HOOK_CODE,gpa,begin=S+8,end=S+8)
for label,mods,exps in (('plain D3D9',{'ntdll.dll':0x77000000,'d3d9.dll':0x5000000},set()),
                        ('D3D9On12',{'ntdll.dll':0x77000000,'d3d9.dll':0x5000000,'d3d9on12.dll':0x5100000,'d3d12.dll':0x5200000},set()),
                        ('DXVK',{'ntdll.dll':0x77000000,'d3d9.dll':0x5000000,'vulkan-1.dll':0x5300000},{(0x5000000,'DXVK_RegisterAnnotation')}),
                        ('Proton DXVK',{'ntdll.dll':0x77000000,'d3d9.dll':0x5000000,'vulkan-1.dll':0x5300000},{(0x5000000,'DXVK_RegisterAnnotation'),(0x77000000,'wine_get_version')})):
    h=setup(mods,exps); logs.clear()
    if (0x77000000,'wine_get_version') in exps:
        mu.mem_write(HEAP+0x7200, b'\xb8'+struct.pack('<I',HEAP+0x7100)+b'\xc3')
        mu.mem_write(HEAP+0x7100,b'9.0\0'); mu.mem_map(0x7000-0x7000,0x8000) if False else None
    try: call(NS['cpu_log'],[])
    except Exception as e: print(label,'fault',e)
    print('%-12s'%label, ' | '.join(logs))
    for x in h: mu.hook_del(x)
