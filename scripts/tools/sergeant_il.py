"""Test 55: stand-in job description picture for the Sergeant Spearmen (IL_job_J_Sergeant, 128x128, the frame of the
Sand-Stalkers' picture): a soldier in the Infantry's normal look (C_HU_NR) with the kite shield and the short spear, in the
overhand thrust's wind-up (human motion 161 f10 of assets/sergeant/units/C_HUMAN.SAF). Run from /home/claude/work/orcarch (rt.py,
IL_job_J_SandStalker.png); writes IL_job_J_Sergeant.png there."""
from rt import *
import smf
A='/home/claude/battle-for-bersia-mp/assets/sergeant/units/'
fr2,H2=saf.read_saf(open(A+'C_HUMAN.SAF','rb').read()); H2n={b['name']:b for b in H2}
def att(W,objs,bone):
    out=[]
    for o in objs:
        o=dict(o); v=np.c_[o['verts'],np.ones(len(o['verts']))]; o['verts']=(v@W[bone])[:,:3]; out.append(o)
    return out
ss=Image.open('IL_job_J_SandStalker.png').convert('RGBA'); sp=ss.load()
bg=Image.new('RGBA',(128,128),(0,0,0,0)); bp=bg.load()
for y in range(112):
    for x in range(80):
        bp[x,y]=sp[x,y] if (x in (0,1,78,79) or y in (0,1,110,111)) else sp[3,y]
m,f=161,10
W=world(H2,{b['name']:local(b,m,f) for b in H2})
off=W['Bip01'][3,:3].copy(); off[1]=0
for n in W: W[n]=W[n].copy(); W[n][3,:3]-=off
o=skin_objs(M('C_HU_NR'),H2n,W)+att(W,smf.read_smf(open(A+'E_HU_SSP_R.SMFX','rb').read()),'Bip01 R Hand')+att(W,smf.read_smf(open(A+'E_HU_KITE_L.SMFX','rb').read()),'Bip01 L Hand')
im=render.render(P,o,300,420,250,pitch=4,focus=(np.array([0,118,10]),118))
if not isinstance(im,Image.Image): im=Image.fromarray((np.clip(im,0,1)*255).astype('uint8'))
im=im.convert('RGBA')
k=im.getpixel((0,0)); ip=im.load()
for y in range(im.height):
    for x in range(im.width):
        c=ip[x,y]
        if abs(c[0]-k[0])+abs(c[1]-k[1])+abs(c[2]-k[2])<12: ip[x,y]=(0,0,0,0)
fig=im.resize((76,107),Image.LANCZOS)
lay=Image.new('RGBA',(128,128),(0,0,0,0)); lay.paste(fig,(2,3))
mask=Image.new('L',(128,128),0); ImageDraw.Draw(mask).rectangle([2,2,77,109],fill=255)
lay.putalpha(Image.composite(lay.split()[3],Image.new('L',(128,128),0),mask))
out=Image.alpha_composite(bg,lay)
out.save('IL_job_J_Sergeant.png'); out.resize((256,256),Image.NEAREST).save('IL_sergeant_x2.png')
