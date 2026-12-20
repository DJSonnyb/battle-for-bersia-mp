"""Test 55: stand-in job description picture for the Spellswords (IL_job_J_Spellsword, 128x128, the frame of the Sand-Stalkers'
picture): a dark elf in the D.Fighter's helmeted look (C_DL_EL00) with Lucretia's two swords, in her combat stance (elf motion 99
of assets/spellsword/units/C_ELF.SAF). Run from /home/claude/work/orcarch (rt.py, IL_job_J_SandStalker.png); writes
IL_job_J_Spellsword.png there."""
from rt import *
A='/home/claude/battle-for-bersia-mp/assets/spellsword/units/'
fr2,E2=saf.read_saf(open(A+'C_ELF.SAF','rb').read()); E2n={b['name']:b for b in E2}
ss=Image.open('IL_job_J_SandStalker.png').convert('RGBA'); sp=ss.load()
bg=Image.new('RGBA',(128,128),(0,0,0,0)); bp=bg.load()
for y in range(112):
    for x in range(80):
        bp[x,y]=sp[x,y] if (x in (0,1,78,79) or y in (0,1,110,111)) else sp[3,y]
m,f=99,24
W=world(E2,{b['name']:local(b,m,f) for b in E2})
off=W['Bip01'][3,:3].copy(); off[1]=0
for n in W: W[n]=W[n].copy(); W[n][3,:3]-=off
o=skin_objs(M('C_DL_EL00'),E2n,W)+weapon('E_DP_LC_R',W,'Bip01 R Hand')+weapon('E_DP_LC_L',W,'Bip01 L Hand')
im=render.render(P,o,300,420,215,pitch=4,focus=(np.array([0,112,0]),112))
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
out.save('IL_job_J_Spellsword.png'); out.resize((256,256),Image.NEAREST).save('IL_spellsword_x2.png')
