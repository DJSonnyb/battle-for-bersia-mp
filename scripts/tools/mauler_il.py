# Test 53 stand-in description picture IL_job_J_HMauler (render of the Mauler on the Sand-Stalker picture background; run in /home/claude/work/orcarch)
from rt import *
import smf
A='/home/claude/battle-for-bersia-mp/assets/mauler/units/'
fr2,H2=saf.read_saf(open(A+'C_HUMAN.SAF','rb').read()); H2n={b['name']:b for b in H2}
ham=smf.read_smf(open(A+'E_HS_MAULER.SMFX','rb').read()); km=M('C_HU_FL')
def hw(W):
    out=[]
    for o in ham:
        o=dict(o); v=np.c_[o['verts'],np.ones(len(o['verts']))]; o['verts']=(v@W['Bip01 L Hand'])[:,:3]; out.append(o)
    return out
ss=Image.open('IL_job_J_SandStalker.png').convert('RGBA'); sp=ss.load()
bg=Image.new('RGBA',(128,128),(0,0,0,0)); bp=bg.load()
for y in range(112):
    for x in range(80):
        bp[x,y]=sp[x,y] if (x in (0,1,78,79) or y in (0,1,110,111)) else sp[3,y]
m,f=142,0
W=world(H2,{b['name']:local(b,m,f) for b in H2})
off=W['Bip01'][3,:3].copy(); off[1]=0
for n in W: W[n]=W[n].copy(); W[n][3,:3]-=off
o=skin_objs(km,H2n,W)+hw(W)
im=render.render(P,o,300,420,200,pitch=4,focus=(np.array([10,105,0]),85))
if not isinstance(im,Image.Image): im=Image.fromarray((np.clip(im,0,1)*255).astype('uint8'))
im=im.convert('RGBA')
# key out the render background (top-left colour)
k=im.getpixel((0,0)); ip=im.load()
for y in range(im.height):
    for x in range(im.width):
        c=ip[x,y]
        if abs(c[0]-k[0])+abs(c[1]-k[1])+abs(c[2]-k[2])<12: ip[x,y]=(0,0,0,0)
fig=im.resize((76,107),Image.LANCZOS)
lay=Image.new('RGBA',(128,128),(0,0,0,0)); lay.paste(fig,(2,3))
# keep inside the frame
mask=Image.new('L',(128,128),0); ImageDraw.Draw(mask).rectangle([2,2,77,109],fill=255)
lay.putalpha(Image.composite(lay.split()[3],Image.new('L',(128,128),0),mask))
out=Image.alpha_composite(bg,lay)
out.save('IL_job_J_HMauler.png'); out.resize((256,256),Image.NEAREST).save('IL_mauler_x2.png')
