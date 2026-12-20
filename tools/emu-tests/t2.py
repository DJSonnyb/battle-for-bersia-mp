exec(open('/tmp/emu/emu.py').read())
import subprocess
NS={}
for l in subprocess.run(['llvm-nm','/home/claude/battle-for-bersia-mp/net/net.elf'],capture_output=True,text=True).stdout.splitlines():
    p=l.split()
    if len(p)==3: NS[p[2]]=int(p[0],16)
w32(NS['ls_on'],1); w32(NS['rd_in'],0)
REC=HEAP+0x800
# 1. GetBoneLocalMatrix with a unit replaced by a still model (+0x46=1): game fills identity
u=HEAP+0x1000; mu.mem_write(u, b'\0'*0x200); mu.mem_write(u+0x46, b'\x01')
out=HEAP+0x2000; wf(out,[9.0]*16)
r,pops,saved=call(0x828B90,[0x1b,out],ecx=u)
print('GetBoneLocalMatrix (still model): identity', rf(out,16)==[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1], 'popped',pops,'regs kept',saved)
# 2. GetBoneWorldPosition, still model: returns u+0x24..
wf(u+0x24,[11.0,22.0,33.0]); out2=HEAP+0x2100
r,pops,saved=call(0x828BF0,[0,out2],ecx=u)
print('GetBoneWorldPosition (still model): pos', rf(out2,3), 'popped',pops,'regs kept',saved)
# 3. bone_eval main path with a fake kernel / object / skeleton; UpdateAnimation(Blended) replaced by recorders
kern=HEAP+0x10000; tab=HEAP+0x20000; obj=HEAP+0x21000; sk=HEAP+0x22000; frames=HEAP+0x23000
w32(0xA85E38,kern); w32(kern+0x13264,10); w32(kern+0x13268,tab); w32(kern+4,777)
w32(tab+4*3,obj); w32(obj,0x9B46F4); w32(obj+0x7C,sk); w32(sk+0x14,frames)
for i in range(8): w32(frames+4*i,40)
u2=HEAP+0x3000; mu.mem_write(u2,b'\0'*0x200); w32(u2+0x54,3); w32(u2+0x68,5); wf(u2+0x74,[12.5]); w32(u2+0x80,0xFFFFFFFF)
# stubs: UpdateAnimation (thiscall, 3 args, ret 0xc) and Blended (6 args, ret 0x18) record ecx + args
def stub(addr, nargs):
    code=b''
    code+=b'\x89\x0d'+struct.pack('<I',REC)                       # mov [REC],ecx
    for k in range(nargs): code+=b'\x8b\x44\x24'+bytes([4+4*k])+b'\xa3'+struct.pack('<I',REC+4+4*k)   # mov eax,[esp+4+4k]; mov [REC+4+4k],eax
    code+=b'\xff\x05'+struct.pack('<I',REC+0x40)                   # inc [REC+0x40]
    code+=b'\xc2'+struct.pack('<H',4*nargs)
    mu.mem_write(addr, code)
stub(0x894A30,3); stub(0x892C30,6)
mu.mem_write(REC,b'\0'*0x50)
r,pops,saved=call(NS['bone_eval'],[u2])
print('bone_eval (no blend): calls',r32(REC+0x40),'ecx=skeleton',r32(REC)==sk,'anim',r32(REC+8),'frame',struct.unpack('<f',mu.mem_read(REC+12,4))[0],'identity parent',rf(r32(REC+4),16)==[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1] if False else 'n/a')
call(NS['bone_eval'],[u2]); print('   same turn again -> cached: calls still', r32(REC+0x40))
w32(kern+4,778); call(NS['bone_eval'],[u2]); print('   after a new render frame: calls', r32(REC+0x40))
# blended
w32(u2+0x80,2); wf(u2+0x84,[7.0]); wf(u2+0x88,[10.0]); wf(u2+0x8C,[4.0])
call(NS['bone_eval'],[u2])
print('bone_eval (blend): blended calls',r32(REC+0x40)-3>=0,'anim',r32(REC+8),'frame',struct.unpack('<f',mu.mem_read(REC+12,4))[0],'src',r32(REC+16),'src frame',struct.unpack('<f',mu.mem_read(REC+20,4))[0],'weight',struct.unpack('<f',mu.mem_read(REC+24,4))[0])
# guards: wrong object type, bad handle, still model, drawing in progress, single player
n0=r32(REC+0x40)
w32(obj,0x12345678); w32(kern+4,779); call(NS['bone_eval'],[u2]); a1=r32(REC+0x40)==n0; w32(obj,0x9B46F4)
w32(u2+0x54,99); w32(kern+4,780); call(NS['bone_eval'],[u2]); a2=r32(REC+0x40)==n0; w32(u2+0x54,3)
w32(NS['rd_in'],1); w32(kern+4,781); call(NS['bone_eval'],[u2]); a3=r32(REC+0x40)==n0; w32(NS['rd_in'],0)
w32(NS['ls_on'],0); w32(NS['net_nplayers'],0); w32(kern+4,782); call(NS['bone_eval'],[u2]); a4=r32(REC+0x40)==n0; w32(NS['ls_on'],1)
print('guards (skips): other object type',a1,'bad handle',a2,'while drawing',a3,'single player',a4)
# 4. rd_hook: body replaced by a recorder of rd_in
mu.mem_write(0x69C576, b'\xa1'+struct.pack('<I',NS['rd_in'])+b'\xa3'+struct.pack('<I',REC+0x48)+b'\x89\xec\x5d\xc3')
r,pops,saved=call(0x69C570,[],ecx=0x55555555)
print('drawing hook: rd_in during drawing',r32(REC+0x48),'after',r32(NS['rd_in']),'popped',pops,'regs kept',saved)
# 5. SetPosition3D / SetDirection2D hooks pass through (bodies replaced by recorders, ret 4)
mu.mem_write(0x5862F6, b'\x8b\x45\x08\xa3'+struct.pack('<I',REC+0x4C)+b'\x89\x0d'+struct.pack('<I',REC+0x50)+b'\x89\xec\x5d\xc2\x04\x00')
mu.mem_write(0x586577, b'\x8b\x45\x08\xa3'+struct.pack('<I',REC+0x4C)+b'\x8b\x4d\xfc\x89\x0d'+struct.pack('<I',REC+0x50)+b'\x89\xec\x5d\xc2\x04\x00')
p3=HEAP+0x4000; wf(p3,[1,2,3])
r,pops,saved=call(0x5862F0,[p3],ecx=u2); print('SetPosition3D hook: arg',hex(r32(REC+0x4C))==hex(p3),'this',r32(REC+0x50)==u2,'popped',pops,'regs kept',saved)
r,pops,saved=call(0x586570,[p3],ecx=u2); print('SetDirection2D hook: arg',r32(REC+0x4C)==p3,'this',r32(REC+0x50)==u2,'popped',pops,'regs kept',saved)
