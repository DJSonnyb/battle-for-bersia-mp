exec(open('/tmp/emu/emu.py').read())
import numpy as np
NS={}
import subprocess
for l in subprocess.run(['llvm-nm','/home/claude/battle-for-bersia-mp/net/net.elf'],capture_output=True,text=True).stdout.splitlines():
    p=l.split()
    if len(p)==3: NS[p[2]]=int(p[0],16)
# native SSE2 versions (from the DLL's SSE2 table)
NAT={'mm':0x101ba245,'tc':0x101bd34b,'tn':0x101baf1a,'ry_x87':0x10031b05}
w32(NS['ls_on'],1); w32(NS['rd_in'],0)
A,B,O=HEAP,HEAP+0x100,HEAP+0x200
A=(A+15)&~15; B=(B+15)&~15; O=(O+15)&~15
random.seed(3)
def rnd(n,s=100): return [random.uniform(-s,s) for _ in range(n)]
def m4(l): return np.array(l,dtype=np.float64).reshape(4,4)
worst={}
abi=set()
for it in range(300):
    a=rnd(16,3); b=rnd(16,3)
    # matrix multiply
    wf(A,a); wf(B,b); r,pops,saved=call(NS['dx_mm'],[O,A,B]); abi.add(('mm',pops,saved,r==O))
    mine=np.array(rf(O,16)); ref=(m4(a)@m4(b)).ravel()
    wf(A,a); wf(B,b); call(NAT['mm'],[O,A,B]); nat=np.array(rf(O,16))
    worst['mm vs exact']=max(worst.get('mm vs exact',0), np.max(np.abs(mine-ref)))
    worst['mm vs DirectX']=max(worst.get('mm vs DirectX',0), np.max(np.abs(mine-nat)))
    # aliasing out==a
    wf(A,a); wf(B,b); call(NS['dx_mm'],[A,A,B]); worst['mm alias']=max(worst.get('mm alias',0), np.max(np.abs(np.array(rf(A,16))-mine)))
    # transform coord: affine matrix (w column 0,0,0,1)
    m=rnd(16,2); m[3]=m[7]=m[11]=0.0; m[15]=1.0; m[12:15]=rnd(3,5000)
    v=rnd(3,5000)
    wf(A,m); wf(B,v); r,pops,saved=call(NS['dx_tc'],[O,B,A]); abi.add(('tc',pops,saved,r==O))
    mine=np.array(rf(O,3)); vv=np.array(v+[1.0]); ref=(vv@m4(m))[:3]
    wf(A,m); wf(B,v); call(NAT['tc'],[O,B,A]); nat=np.array(rf(O,3))
    worst['tc vs exact']=max(worst.get('tc vs exact',0), np.max(np.abs(mine-ref)))
    worst['tc vs DirectX']=max(worst.get('tc vs DirectX',0), np.max(np.abs(mine-nat)))
    # transform normal
    wf(A,m); wf(B,v); r,pops,saved=call(NS['dx_tn'],[O,B,A]); abi.add(('tn',pops,saved,r==O))
    mine=np.array(rf(O,3)); ref=(np.array(v)@m4(m)[:3,:3])
    wf(A,m); wf(B,v); call(NAT['tn'],[O,B,A]); nat=np.array(rf(O,3))
    worst['tn vs exact']=max(worst.get('tn vs exact',0), np.max(np.abs(mine-ref)))
    worst['tn vs DirectX']=max(worst.get('tn vs DirectX',0), np.max(np.abs(mine-nat)))
    # rotation Y
    ang=random.uniform(-7,7)
    r,pops,saved=call(NS['dx_ry'],[O,struct.unpack('<I',struct.pack('<f',ang))[0]]); abi.add(('ry',pops,saved,r==O))
    mine=np.array(rf(O,16)); c,s=math.cos(np.float32(ang)),math.sin(np.float32(ang))
    ref=np.array([c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1])
    call(NAT['ry_x87'],[O,struct.unpack('<I',struct.pack('<f',ang))[0]]); nat=np.array(rf(O,16))
    worst['ry vs exact']=max(worst.get('ry vs exact',0), np.max(np.abs(mine-ref)))
    worst['ry vs DirectX']=max(worst.get('ry vs DirectX',0), np.max(np.abs(mine-nat)))
    # transformation (rotation quaternion + translation), others NULL
    ax=np.array(rnd(3,1)); ax/=np.linalg.norm(ax); th=random.uniform(-3,3)
    q=list(ax*math.sin(th/2))+[math.cos(th/2)]; t=rnd(3,1000)
    wf(A,q); wf(B,t); r,pops,saved=call(NS['dx_tf'],[O,0,0,0,0,A,B]); abi.add(('tf',pops,saved,r==O))
    mine=np.array(rf(O,16))
    x,y,z,ww=q
    R=np.array([[1-2*(y*y+z*z),2*(x*y+z*ww),2*(x*z-y*ww),0],[2*(x*y-z*ww),1-2*(x*x+z*z),2*(y*z+x*ww),0],[2*(x*z+y*ww),2*(y*z-x*ww),1-2*(x*x+y*y),0],[t[0],t[1],t[2],1]])
    worst['tf vs exact']=max(worst.get('tf vs exact',0), np.max(np.abs(mine-R.ravel())))
    # slerp
    a1=np.array(rnd(3,1)); a1/=np.linalg.norm(a1); a2=np.array(rnd(3,1)); a2/=np.linalg.norm(a2)
    q1=list(a1*math.sin(0.7))+[math.cos(0.7)]; q2=list(a2*math.sin(-1.1))+[math.cos(-1.1)]; tt=random.random()
    wf(A,q1); wf(B,q2); r,pops,saved=call(NS['dx_sl'],[O,A,B,struct.unpack('<I',struct.pack('<f',tt))[0]]); abi.add(('sl',pops,saved,r==O))
    mine=np.array(rf(O,4))
    Q1=np.array(rf(A,4),dtype=np.float64); Q2=np.array(rf(B,4),dtype=np.float64); d=Q1@Q2; tq=np.float32(tt)
    if d<0: Q2=-Q2; d=-d
    th2=math.acos(min(1,d)); ref=(math.sin((1-tq)*th2)*Q1+math.sin(tq*th2)*Q2)/math.sin(th2)
    worst['slerp vs exact']=max(worst.get('slerp vs exact',0), np.max(np.abs(mine-ref)))
for k,v in worst.items(): print('%-18s %.3g'%(k,v))
print('ABI (name, bytes popped, ebx/esi/edi/ebp kept, returns out):', sorted(abi))
