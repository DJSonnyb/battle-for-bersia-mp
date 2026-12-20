import sys, io, os, numpy as np
R='/home/claude/battle-for-bersia-mp/'
sys.path.insert(0,R+'tools/looks'); sys.path.insert(0,R+'scripts/tools'); sys.path.insert(0,R+'scripts/tools/kendal')
import pack, smfw, kendal_preview as KP
from PIL import Image as I, ImageDraw as D, ImageFont as FN
pk=pack.Pack('/mnt/user-data/uploads/data1.dat')
def dds(n): return np.array(I.open(io.BytesIO(pk.read(n))).convert('RGBA'))
texs={'c_du_sp_body':dds('C_DU_SP_Body.dds'),'c_hu_cp_body':dds('C_HU_CP_body.dds')}
S=0.5; Z0=float(sys.argv[2]) if len(sys.argv)>2 else -110.0
DECK=float(sys.argv[3]) if len(sys.argv)>3 else 256.0
HUT={'BoxBone10','Bone55','Bone56','Bone58','Bone59','Bone61','Bone62','Bone64','Bone65'}
DROPC={'BoxBone01','BoxBone02','BoxBone03','BoxBone04','BoxBone07','BoxBone08','BoxBone28'}
def domb(o):
    P=o['vb']; dom=np.zeros(len(P),int); best=np.zeros(len(P))
    for v,b,x in zip(o['w']['v'],o['w']['b'],o['w']['w']):
        if x>best[v]: best[v]=x; dom[v]=b
    return np.array([o['bones'][b] for b in dom])
sc=smfw.read(pk.read('C_DU_SP.SMFX')); body=[]; car=[]
for o in sc['objs']:
    T=smfw.tris(o); nm=domb(o); bad=np.isin(nm,list(HUT)); T=T[~bad[T].any(1)]
    P=o['vb'][:,:3].astype(float); body.append(dict(P=P,N=o['vb'][:,3:6].astype(float),uv=o['vb'][:,6:8].astype(float),T=T,tex='c_du_sp_body'))
    car.append(P[np.isin(nm,['BoxBone01','BoxBone02','BoxBone03','BoxBone04'])])
BP=np.vstack(car)
cp=smfw.read(pk.read('C_HU_CP.SMFX')); o=cp['objs'][0]; nm=domb(o); P=o['vb'][:,:3].astype(float); T=smfw.tris(o)
frame=nm=='BoxBone05'
keepv=~np.isin(nm,list(DROPC)) & ~(frame&(P[:,1]<150))
keepv &= ~np.isin(nm,['BoxBone20','BoxBone21','BoxBone22','BoxBone23','BoxBone24','BoxBone25'])   # winch ropes (their rollers are gone)
T=T[keepv[T].all(1)]
# drop loose pieces: connected parts (shared positions) of the frame that do not reach the upright tops
key=np.round(P,1); uid={}; vid=np.array([uid.setdefault(tuple(k),len(uid)) for k in key])
par=list(range(len(uid)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for t in T:
    a,b_,c=f(vid[t[0]]),f(vid[t[1]]),f(vid[t[2]]); par[b_]=a; par[f(c)]=a
comp=np.array([f(vid[t[0]]) for t in T])
keepc=set()
for c in set(comp):
    vv=np.unique(T[comp==c]); ys=P[vv,1]
    if ys.max()>=250 or (nm[vv]=='BoxBone06').any(): keepc.add(c)
T=T[np.array([c in keepc for c in comp])]
print('catapult tris kept',len(T))
rail=frame&(P[:,1]<120); ruv=o['vb'][rail,6:8]; u0,v0=np.percentile(ruv,15,0); u1,v1=np.percentile(ruv,85,0)
SK=12.0                                     # skid height
Y0=DECK+SK-150*S
Q=P*S; Q[:,1]+=Y0; Q[:,2]+=Z0
cat=dict(P=Q,N=o['vb'][:,3:6].astype(float),uv=o['vb'][:,6:8].astype(float),T=T,tex='c_hu_cp_body')
V=[];UV=[];TT=[]; CUR_UV=None
_rp=np.isin(nm,['BoxBone20','BoxBone21','BoxBone22','BoxBone23','BoxBone24','BoxBone25']); _ru=o['vb'][_rp,6:8]; ra,rb=np.percentile(_ru,30,0); rc,rd=np.percentile(_ru,70,0)
ROPE_UV=[[ra,rb],[rc,rb],[rc,rd],[ra,rd]]
def quad(a,b,c,d,uvq=None):
    n=len(V); V.extend([a,b,c,d]); UV.extend(uvq or CUR_UV or [[u0,v0],[u1,v0],[u1,v1],[u0,v1]]); TT.extend([[n,n+1,n+2],[n,n+2,n+3]])
def box(x0,x1,y0,y1,z0,z1):
    c=lambda i,j,k:[(x0,x1)[i],(y0,y1)[j],(z0,z1)[k]]
    quad(c(0,1,0),c(1,1,0),c(1,1,1),c(0,1,1)); quad(c(0,0,1),c(1,0,1),c(1,0,0),c(0,0,0))
    quad(c(0,0,0),c(1,0,0),c(1,1,0),c(0,1,0)); quad(c(1,0,1),c(0,0,1),c(0,1,1),c(1,1,1))
    quad(c(0,0,1),c(0,0,0),c(0,1,0),c(0,1,1)); quad(c(1,0,0),c(1,0,1),c(1,1,1),c(1,1,0))
XW=88.0; ZA,ZB=-170.0,float(os.environ.get('ZB','90'))                                                    # narrower: the back is a steep roof, so a wide deck hovers
def hw(z): return XW if z>=-70 else 72.0+(XW-72.0)*(z-ZA)/(-70.0-ZA)            # narrows toward the tail
def bodyy(x,z):                                                                 # height of the scorpion's back at |x|, z
    sel=(np.abs(BP[:,2]-z)<25)&(np.abs(np.abs(BP[:,0])-x)<15)
    g=np.interp(x,[0,40,70,90,120],[245,185,148,140,128])
    return max(BP[sel,1].max(),g) if sel.any() else g
ZZ=np.arange(ZA,ZB+1,20.0)
for k,(za,zb) in enumerate(zip(ZZ[:-1],ZZ[1:])):                                # planks across the back, slight gaps
    w=hw((za+zb)/2); box(-w,w,DECK-9,DECK+(1.5 if k%2 else 0),za+1,zb-1)
# legs: from the skids up to the bottom of each kept upright block (their own lower posts went with the rails)
kv=np.unique(T); KF=Q[kv][frame[kv]]
for sx in (-1,1):
    sd=KF[(KF[:,0]*sx)>20]; xm=np.abs(sd[:,0]).mean(); box(sx*xm-9,sx*xm+9,DECK,DECK+SK,sd[:,2].min()-14,sd[:,2].max()+14)   # skids
for sx in (-1,1):
    side=KF[(KF[:,0]*sx)>20]
    if len(side)==0: continue
    yb=side[:,1].min(); x0,x1=np.abs(side[:,0]).min(),np.abs(side[:,0]).max(); z0,z1=side[:,2].min(),side[:,2].max()
    for zz in (z0+4, z1-4):
        box(sx*x0, sx*x1, DECK+SK-2, yb+6, zz-5, zz+5) if sx>0 else box(sx*x1, sx*x0, DECK+SK-2, yb+6, zz-5, zz+5)
    print('side',sx,'block bottom',round(yb),'x',round(x0),round(x1),'z',round(z0),round(z1))
for sx in (-1,1):                                                              # side skirts down to the body, so no gap shows
    segs=[(za,zb,hw((za+zb)/2),bodyy(hw((za+zb)/2),(za+zb)/2)-6) for za,zb in zip(ZZ[:-1],ZZ[1:])]
    for yt in np.arange(DECK-6,min(g[3] for g in segs)-14,-15.0):              # horizontal boards, long runs, stacked down to the body
        run=None
        for za,zb,w,yb in segs+[(None,None,None,1e9)]:
            if yb<yt and za is not None:
                run=[za,zb,w] if run is None else [run[0],zb,max(run[2],w)]
            elif run is not None:
                w=run[2]; box(sx*w-(7 if sx>0 else 0),sx*w+(0 if sx>0 else 7),max(yt-14,yb if za is None else -1e9) if False else yt-14,yt,run[0],run[1]); run=None
box(-XW+4,XW-4,DECK,DECK+SK*0.6,Z0+40,Z0+56)                                       # cross brace
# lashing bands from the deck edge down the flanks
for zc in (-95.0, ZB-45):
    w=hw(zc); ys=bodyy(w,zc)-6; prof=[]
    for y in np.linspace(90, ys, 5):
        sel=(np.abs(BP[:,2]-zc)<35)&(np.abs(BP[:,1]-y)<25)
        prof.append((max(np.abs(BP[sel,0]).max()+4 if sel.any() else w, w+8 if y>=ys-1 else 0), y))
    prof.append((w+8, DECK-6)); prof.append((w+2, DECK+2))
    for sx in (-1,1):
        for (w0,y0),(w1,y1) in zip(prof[:-1],prof[1:]):
            quad([sx*w0,y0,zc-8],[sx*w1,y1,zc-8],[sx*w1,y1,zc+8],[sx*w0,y0,zc+8])
            quad([sx*w0,y0,zc+8],[sx*w1,y1,zc+8],[sx*w1,y1,zc-8],[sx*w0,y0,zc-8])
# ---- crew: an orc cranking a winch in front of the catapult (clear of the arm, which lies back toward the tail when cocked)
import os, smfx_render as SR
OC,OF=int(os.environ.get('OC','23')),float(os.environ.get('OF','27')); DZ=float(os.environ.get('DZ','-8')); OS=float(os.environ.get('OSC','1.0'))
safd=pk.read('C_ORC.SAF'); ob=pk.read('C_DU_ON.SMFX'); orc=KP.posed(ob,safd,OC,OF)
sk=SR.pose_skin(SR.parse_saf(safd),OC,OF); BW={bb['name']:np.linalg.inv(bb['inv'])@sk[bb['name']] for bb in SR.parse_saf(safd)['bones']}
hands=np.array([BW['Bip01 L Hand'][3,:3],BW['Bip01 R Hand'][3,:3]])
foot=min(o['P'][:,1].min() for o in orc)
def oxf(p): q=p*OS; q=q*np.array([-1,1,-1]); return q
hz=oxf(hands)[:,2].mean(); OZ=DZ-hz; OY=DECK+1.5-foot*OS
for o in orc:
    o['P']=oxf(o['P'])+np.array([0,OY,OZ]); o['N']=o['N']*np.array([-1,1,-1])
    for ext in ('.dds','.tga'):
        d_=pk.read(o['tex']+ext)
        if d_ is not None: texs[o['tex']]=np.array(I.open(io.BytesIO(d_)).convert('RGBA')); break
H=oxf(hands)+np.array([0,OY,OZ]); HY=H[:,1].mean(); HX=np.abs(H[:,0]).max()
print('orc hands', np.round(H), 'orc z %.0f..%.0f top %.0f'%(min(o['P'][:,2].min() for o in orc),max(o['P'][:,2].max() for o in orc),max(o['P'][:,1].max() for o in orc)))
def prism(p0,p1,r,n=8):                       # a rod or drum from p0 to p1
    p0=np.array(p0,float); p1=np.array(p1,float); a=p1-p0; a/=np.linalg.norm(a)
    u=np.cross(a,[0,1,0] if abs(a[1])<0.9 else [1,0,0]); u/=np.linalg.norm(u); v=np.cross(a,u)
    ring=[r*(np.cos(t)*u+np.sin(t)*v) for t in np.linspace(0,2*np.pi,n+1)[:-1]]
    for k in range(n):
        c0,c1=ring[k],ring[(k+1)%n]; quad(list(p0+c0),list(p1+c0),list(p1+c1),list(p0+c1))
    for p,s_ in ((p0,-1),(p1,1)):
        for k in range(0,n-2,2): quad(list(p+ring[0]),list(p+ring[k+1]),list(p+ring[k+2]),list(p+ring[min(k+3,n-1)]))
WZ=DZ-6; WY=HY-16
for sx in (-1,1): box(sx*62-6,sx*62+6,DECK,WY+10,WZ-7,WZ+7)                     # winch posts
prism([-62,WY,WZ],[62,WY,WZ],14)                                                # drum
CUR_UV=ROPE_UV; prism([-54,WY,WZ],[54,WY,WZ],17,10); CUR_UV=None                                            # rope wound on it
for sx in (-1,1):                                                                # crank arms + handles at the orc's hands
    prism([sx*62,WY,WZ],[sx*(HX+2),WY,WZ],3)
    prism([sx*(HX+2),WY,WZ],[sx*(HX+2),HY,DZ],3); prism([sx*(HX-8),HY,DZ],[sx*(HX+10),HY,DZ],3.5)
# the rope: drum -> along the deck under the catapult -> a block at the back -> up to the arm
RB=ZA+10
CUR_UV=ROPE_UV; prism([0,WY-17,WZ],[0,DECK+6,WZ-30],3); prism([0,DECK+6,WZ-30],[0,DECK+6,RB],3)
box(-10,10,DECK,DECK+16,RB-10,RB+10)
ARM=np.array(eval(os.environ.get('ARMTOP','[0,420,-75]')),float)
prism([0,DECK+12,RB],list(ARM),3); CUR_UV=None
V=np.array(V,float); TT=np.array(TT); N=np.zeros_like(V)
for t in TT: N[t]+=np.cross(V[t[1]]-V[t[0]],V[t[2]]-V[t[0]])
N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
deck=dict(P=V,N=N,uv=np.array(UV,float),T=TT,tex='c_hu_cp_body')
def fig(yaw,lab):
    objs=[dict(b) for b in body]+[dict(cat),dict(deck)]+([] if os.environ.get('NOORC') else [dict(o) for o in orc])
    for x in objs: x['yaw']=yaw
    return (objs,texs,lab)
figs=[fig(200,'front'),fig(110,'side'),fig(20,'back'),fig(150,'three-quarter')]
tiles=[]
for k,(objs,tx,lab) in enumerate(figs):
    KP.render([(objs,tx,lab)],'g%d.png'%k,W=700,H=560,spacing=0,zoom=(0.0,3.4,14.0))
    tiles.append((I.open('g%d.png'%k).convert('RGB'),lab))
# close-up of the mount (side and back)
for k,(yaw,lab) in enumerate(((110,'crew - side, close'),(int(os.environ.get('CY','165')),'crew - other side, close'))):
    KP.render([fig(yaw,lab)],'gz%d.png'%k,W=700,H=560,spacing=0,zoom=(0.0,2.6,6.5)); tiles.append((I.open('gz%d.png'%k).convert('RGB'),lab))
W=I.new('RGB',(700*3,600*2),(40,42,46)); d=D.Draw(W); F=FN.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for k,(im,lab) in enumerate(tiles): x,y=700*(k%3),600*(k//3); W.paste(im,(x,y)); d.text((x+20,y+568),lab,font=F,fill=(235,235,235))
W.save(sys.argv[1])
