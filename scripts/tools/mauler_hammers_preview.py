from rt import *
import smf
A='/home/claude/battle-for-bersia-mp/assets/mauler/units/'
fr2,H2=saf.read_saf(open(A+'C_HUMAN.SAF','rb').read()); H2n={b['name']:b for b in H2}
km=M('C_HU_FL')
names=['E_HS_MAULER','E_HS_MAULER02','E_HS_MAULER04','E_HS_MAULER03','E_HS_MAULER05']   # barracks look order (WeaponMeshList type 54)
sh=Image.new('RGB',(len(names)*230,300),(20,20,24))
for i,nm in enumerate(names):
    ham=smf.read_smf(open(A+nm+'.SMFX','rb').read())
    W=world(H2,{b['name']:local(b,142,0) for b in H2})
    off=W['Bip01'][3,:3].copy(); off[1]=0
    for n in W: W[n]=W[n].copy(); W[n][3,:3]-=off
    hw=[]
    for o in ham:
        o=dict(o); v=np.c_[o['verts'],np.ones(len(o['verts']))]; o['verts']=(v@W['Bip01 L Hand'])[:,:3]; hw.append(o)
    sh.paste(panel(skin_objs(km,H2n,W)+hw,'Look %d'%(i+1),focus=(np.array([0,100,0]),125)),(i*230,0))
sh.save('/home/claude/work/mauler_hammer_looks.png')
