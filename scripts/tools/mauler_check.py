# Test 53 preview renders (needs /home/claude/work/orcarch/rt.py, common.py on the path): Heavy Maulers poses
from rt import *
import smf
A='/home/claude/battle-for-bersia-mp/assets/mauler/units/'
fr2,H2=saf.read_saf(open(A+'C_HUMAN.SAF','rb').read()); H2n={b['name']:b for b in H2}
ham=smf.read_smf(open(A+'E_HS_MAULER.SMFX','rb').read())
km=M('C_HU_FL')
def hw(W):
    out=[]
    for o in ham:
        o=dict(o); v=np.c_[o['verts'],np.ones(len(o['verts']))]; o['verts']=(v@W['Bip01 L Hand'])[:,:3]; out.append(o)
    return out
pick=[(142,0,'stand'),(150,17,'combo hit1'),(150,46,'combo hit2'),(150,80,'smash'),(154,6,'quick'),(144,10,'walk'),(146,30,'taunt'),(148,60,'death')]
sh=Image.new('RGB',(len(pick)*230,300),(20,20,24))
for i,(m,f,l) in enumerate(pick):
    W=world(H2,{b['name']:local(b,m,f) for b in H2})
    off=W['Bip01'][3,:3].copy(); off[1]=0
    for n in W: W[n]=W[n].copy(); W[n][3,:3]-=off
    o=skin_objs(km,H2n,W)+hw(W)
    sh.paste(panel(o,l,focus=(np.array([0,100,0]),125)),(i*230,0))
sh.save('mauler_check.png')
# old motions unchanged?
frH0,H0=S('c_human')
import itertools
bad=0
for b0,b1 in zip(H0,H2):
    for m in (0,25,77,141):
        for f in (0,5):
            a=local(b0,m,f); c=local(b1,m,f)
            if not (np.allclose(a[0],c[0]) and np.allclose(a[1],c[1])): bad+=1
print('old motions differing:',bad, 'frames',fr2[142:])
