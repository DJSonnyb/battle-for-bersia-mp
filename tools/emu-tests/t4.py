exec(open('/tmp/emu/emu.py').read())
import subprocess
NS={}
for l in subprocess.run(['llvm-nm','/home/claude/battle-for-bersia-mp/net/net.elf'],capture_output=True,text=True).stdout.splitlines():
    p=l.split()
    if len(p)==3: NS[p[2]]=int(p[0],16)
CLK=HEAP+0x100; CNT=HEAP+0x104; TBP=HEAP+0x108; SLP=HEAP+0x10C; OVR=HEAP+0x110
S=HEAP+0x1000
# timeGetTime: clock++ (each poll costs ~1 tick of 0.1ms? use 1 ms granularity: every 10 polls +1 ms), count polls
tgt=S; mu.mem_write(tgt, b'\xff\x05'+struct.pack('<I',CNT)+b'\xa1'+struct.pack('<I',CNT)+b'\x31\xd2\xb9\x0a\x00\x00\x00\xf7\xf1\x85\xd2\x75\x06\xff\x05'+struct.pack('<I',CLK)+b'\xa1'+struct.pack('<I',CLK)+b'\xc3')
tbp=S+0x40; mu.mem_write(tbp, b'\x8b\x44\x24\x04\xa3'+struct.pack('<I',TBP)+b'\x31\xc0\xc2\x04\x00')
slp=S+0x80; mu.mem_write(slp, b'\x8b\x44\x24\x04\x03\x05'+struct.pack('<I',OVR)+b'\x01\x05'+struct.pack('<I',CLK)+b'\xff\x05'+struct.pack('<I',SLP)+b'\xc2\x04\x00')   # sleeps n + overshoot ms
w32(0x988470,tgt); w32(0x988474,tbp); w32(0x9881DC,slp)
T_=HEAP+0x2000
def run(start, now, interval, active=1, overshoot=0):
    mu.mem_write(T_, b'\0'*0x20); mu.mem_write(T_+8, bytes([active])); w32(T_+4,interval); w32(T_+0x10,start)
    w32(CLK,now); w32(CNT,0); w32(SLP,0); w32(OVR,overshoot)
    r,pops,saved=call(0x75C7F0,[],ecx=T_)
    return r32(CLK)-start, r32(CNT), r32(SLP), pops, saved
w32(TBP,0)
print('frame due in 33 ms   -> returns at +%d ms, clock reads %d, sleeps %d, popped %d, regs kept %s'%run(1000,1000,33))
print('timeBeginPeriod asked for', r32(TBP), 'ms')
w32(TBP,99)
print('second frame         -> returns at +%d ms, clock reads %d, sleeps %d, popped %d, regs kept %s'%run(5000,5020,33), '| timeBeginPeriod called again:', r32(TBP)!=99)
print('already late         -> returns at +%d ms, clock reads %d, sleeps %d'%run(9000,9040,33)[:3])
print('timer off            -> returns at +%d ms, clock reads %d, sleeps %d'%run(9000,9000,33,active=0)[:3])
print('Sleep oversleeps 1ms -> returns at +%d ms, clock reads %d, sleeps %d'%run(1000,1000,33,overshoot=1)[:3])
