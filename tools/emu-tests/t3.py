exec(open('/tmp/emu/emu.py').read())
import subprocess
NS={}
for l in subprocess.run(['llvm-nm','/home/claude/battle-for-bersia-mp/net/net.elf'],capture_output=True,text=True).stdout.splitlines():
    p=l.split()
    if len(p)==3: NS[p[2]]=int(p[0],16)
w32(NS["ls_on"],1); w32(NS["rd_in"],0); mu.mem_write(NS["ls_log"], b"\xc3")   # logging stubbed
STB=HEAP+0xF000; mu.mem_write(STB, b"\x83\xc8\xff\xc2\x1c\x00"); w32(0x988134, STB)   # CreateFileA -> INVALID_HANDLE_VALUE: the netlog is not opened
REC=HEAP+0x800; mu.mem_write(REC,b'\0'*0x80)
PL=HEAP+0x5000; TR=HEAP+0x6000; U=HEAP+0x7000; V=HEAP+0x8000; AN=HEAP+0x9000
def ret_val(addr, val, nargs): mu.mem_write(addr, b'\xb8'+struct.pack('<I',val)+(b'\xc3' if nargs==0 else b'\xc2'+struct.pack('<H',4*nargs)))
ret_val(0x466B10,1,0); ret_val(0x466AD0,PL,1); ret_val(0x4DE970,1,0); ret_val(0x4DE990,TR,1); ret_val(0x464630,1,0); ret_val(0x464600,U,1)
w32(0xA62334, HEAP+0xA000)                        # battle manager present
mu.mem_write(U,b'\0'*0x100); mu.mem_write(U+0x3C,b'\x01'); w32(U+4,V)
w32(V,0x9a6a70); w32(V+8,AN); mu.mem_write(AN,b'\0'*0x40)
# SetPosition3D / SetSecondaryPosition2D: record the values the game would write
mu.mem_write(0x5862F6, b'\x8b\x45\x08\x8b\x10\x89\x15'+struct.pack('<I',REC)+b'\x8b\x50\x04\x89\x15'+struct.pack('<I',REC+4)+b'\x8b\x50\x08\x89\x15'+struct.pack('<I',REC+8)+b'\x89\xec\x5d\xc2\x04\x00')
mu.mem_write(0x586500, b'\x8b\x44\x24\x04\x8b\x10\x89\x15'+struct.pack('<I',REC+12)+b'\x8b\x50\x04\x89\x15'+struct.pack('<I',REC+16)+b'\xc2\x04\x00')
# a fix order: player 0 troop 0 soldier 0, flag 1 (view), values
lg=[1000.0+i for i in range(16)]; vv=[-1.5,2.5]; vb=[0.1*i for i in range(12)]; vt=[7,0x3f800000]
rec=struct.pack('<BBBB',0,0,0,1)+struct.pack('<16f',*lg)+struct.pack('<2f',*vv)+struct.pack('<12f',*vb)+struct.pack('<2I',*vt)
data=bytes([1])+rec
D=HEAP+0xB000; mu.mem_write(D,data)
r,pops,saved=call(NS['hl_order'],[0,0xFFF5,D,len(data)])
ok_pos = struct.unpack('<3f',mu.mem_read(REC,12))==tuple(lg[0:3])
ok_sec = struct.unpack('<2f',mu.mem_read(REC+12,8))==tuple(lg[12:14])
raw=[struct.unpack('<f',mu.mem_read(U+o,4))[0] for o in range(0x50,0x84,4)]
exp=[lg[(o-0x44)//4] if o not in (0x74,0x78) else 0.0 for o in range(0x50,0x84,4)]
ok_raw = raw==exp
ok_vv = rf(U+0x98,2)==vv
ok_an = [round(x,5) for x in rf(AN,12)]==[round(x,5) for x in vb]
ok_vt = (r32(V+0x14),r32(V+0x18))==tuple(vt)
print('heal write: position via SetPosition3D',ok_pos,'| secondary via setter',ok_sec,'| movement fields',ok_raw,'| vertical',ok_vv,'| view facing/position',ok_an,'| view turn state',ok_vt,'| popped',pops,'regs kept',saved)
# from a client slot: ignored
mu.mem_write(AN,b'\0'*0x30); call(NS['hl_order'],[1,0xFFF5,D,len(data)]); print('fix order from a non-host slot ignored:', rf(AN,12)==[0.0]*12)
# unit with an unknown view type: logic written, view untouched
w32(V,0x9b46f4); mu.mem_write(AN,b'\0'*0x30); call(NS['hl_order'],[0,0xFFF5,D,len(data)]); print('unknown view type: view left alone:', rf(AN,12)==[0.0]*12)
# wrong length: ignored
mu.mem_write(REC,b'\0'*12); call(NS['hl_order'],[0,0xFFF5,D,len(data)-1]); print('bad length ignored:', mu.mem_read(REC,12)==b'\0'*12)
