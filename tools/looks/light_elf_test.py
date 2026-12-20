# Theory test (USER 2026-12-14): light-elf (Human Elf Leader, C_HL_E0x) bodies on the Dark Elf skeleton C_ELF.SAF, re-bound per bone;
# run from a folder holding the extracted C_HL_E0x.SMFX / C_DU_EL.SMFX / c_elf.saf / c_human_elf_leader.saf. Final choice: pads -> Clavicle.
import sys; sys.path.insert(0,'/home/claude/battle-for-bersia-mp/tools/looks')
import numpy as np, saf, smf, render, pack, copy
from PIL import Image, ImageDraw
P=pack.Pack('/mnt/user-data/uploads/data1.dat')
frE,E=saf.read_saf(open('c_elf.saf','rb').read()); frH,H=saf.read_saf(open('c_human_elf_leader.saf','rb').read())
En={b['name']:b for b in E}; Hn={b['name']:b for b in H}
REMAP={'Bip01 L Toe0':'Bip01 L Foot','Bip01 R Toe0':'Bip01 R Foot','BoxBone_L':'Bip01 L Clavicle','BoxBone_R':'Bip01 R Clavicle',
       'Bip01 Ponytail2':'Bip01 Head','Bip01 Ponytail21':'Bip01 Head','Bip01 Ponytail22':'Bip01 Head'}
def convert(objs, rebind=True):
    out=[]
    for o in objs:
        o=copy.deepcopy(o)
        if o['bones']:
            newb=[REMAP.get(b,b) for b in o['bones']]
            if rebind:
                v=np.c_[o['verts'],np.ones(len(o['verts']))]; nv=o['verts'].copy(); done=np.zeros(len(nv),bool)
                for r in o['weights']:
                    b=newb[r['b']]
                    if not done[r['v']]: nv[r['v']]=0; done[r['v']]=True
                    nv[r['v']]+=r['w']*(v[r['v']]@Hn[b]['ib']@np.linalg.inv(En[b]['ib']))[:3]
                o['verts']=nv
            o['bones']=newb
        out.append(o)
    return out
def posed(objs, bones, Wm):
    bn={b['name']:b for b in bones}; out=[]
    for o in objs:
        o=dict(o)
        if o['bones']: o['verts']=saf.skin(o,bn,Wm)
        out.append(o)
    return out
def load(n): return smf.read_smf(open(n,'rb').read())
def panel(objs, title, yaw=200, focus=None):
    im=render.render(P,objs,300,420,yaw,pitch=6,focus=focus)
    if not isinstance(im,Image.Image): im=Image.fromarray((np.clip(im,0,1)*255).astype('uint8'))
    d=ImageDraw.Draw(im); d.text((8,6),title,fill=(235,235,235)); return im
