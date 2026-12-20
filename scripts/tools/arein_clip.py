"""arein_clip.py STYLE [LEADER|ELF|MALE] - (MALE: the High Knights' male elf, arein_male profile, every motion of its SAF; the Arein looks clip check over every motion (body through armour, arm / leg through the cuirass /
plates, cuirass through the pauldrons, plates through the cuirass): count / depth per motion (fix-register, Arein looks)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arein_gen import *
from scipy.spatial import cKDTree
import pickle
pk=pack.Pack('/mnt/user-data/uploads/data1.dat')
style=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'LEADER'
if which=='MALE':
    import arein_male as AM, arein_gen as _A
    _MS=open('/home/claude/battle-for-bersia-mp/assets/highknight/units/C_DARK_ELF_MALE.SAF','rb').read()
    AM.setup(pk, open('/home/claude/battle-for-bersia-mp/assets/highknight/base/C_DARK_ELF_MALE.SAF','rb').read())
    Yh=_A.Y
else: Yh=lambda y: y
g=build_geometry(pk,style)
o=g['body']; H=g['H']; Hn={b['name']:b for b in H}
fr,_=saf.read_saf(pk.read('C_HUMAN_ELF_LEADER.SAF')); HP=H; STEP=2
if which=='MALE': fr,HP=saf.read_saf(_MS); STEP=3
if which=='ELF':
    import elf_gen
    fr,HP=saf.read_saf(open('/home/claude/battle-for-bersia-mp/assets/arein/units/C_ELF.SAF','rb').read()); STEP=3
    _pose=saf.pose
    def _p(Hx,a,f):
        W=_pose(Hx,a,f)
        for k_,v_ in elf_gen.REMAP.items():
            if k_ not in W: W[k_]=W[v_]
        return W
    saf.pose=_p
m=g['armour']; P,N,UV,B,T=m.arrays(); part=np.array(m.part); edge=np.array(m.edge); outer=np.array(m.outer)
v=o['vb'][:,:3].astype(float); bn=vbones(o)
kv=np.unique(g['T'][g['keep']].ravel())
# body points to test: kept body vertices, not the drape (front robe: under the plates by design), not the face / head
test=np.zeros(len(v),bool); test[kv]=True; test&=~np.isin(bn,['BoxBone01','BoxBone02','BoxBone03','Bip01 Head'])
lim=g['limbs']; lv=lim['vb'][:,:3].astype(float); lb=vbones(lim)
def pose(pts,bones,W):
    out=np.zeros_like(pts)
    for b in set(bones):
        k=np.array(bones)==b; M=Hn[b]['ib']@W[b]; out[k]=(np.c_[pts[k],np.ones(k.sum())]@M)[:,:3]
    return out
def poseN(n,bones,W):
    out=np.zeros_like(n)
    for b in set(bones):
        k=np.array(bones)==b; M=Hn[b]['ib']@W[b]; out[k]=n[k]@M[:3,:3]
    return out
parts=sorted(set(part))
PAIRS=[('cuirass','pauldron_L'),('cuirass','pauldron_R'),('tassets','cuirass')]
def through(X,PA,NA,k):
    """points X outside the surface of the vertex set k (nearest vertex; skipped when it is an edge vertex)"""
    tr=cKDTree(PA[k]); d,i=tr.query(X,k=1); a=k[i]; s_=((X-PA[a])*NA[a]).sum(1)
    bad=(d<3.0)&(s_>0.3)&~edge[a]
    return bad, s_, a
BVb=np.r_[bn[test],lb]; BVy=np.r_[v[test,1],lv[:,1]]; BVx=np.abs(np.r_[v[test,0],lv[:,0]])
REG={'cuirass': np.isin(BVb,['Bip01 Spine','Bip01 Spine1','Bip01 Spine2']) | ((BVb=='Bip01 Pelvis')&(BVy>Yh(96))) | (np.isin(BVb,['Bip01 L Clavicle','Bip01 R Clavicle'])&(BVx<8.5*(_A.XS if which=='MALE' else 1))) | ((BVb=='Bip01 Neck')&(BVy<Yh(146))),
     'gorget': (BVb=='Bip01 Neck')&(BVy>=Yh(146))&(BVy<Yh(151)),
     'pauldron_L': np.isin(BVb,['Bip01 L UpperArm','Bip01 L Clavicle'])&(BVy>Yh(132)),
     'pauldron_R': np.isin(BVb,['Bip01 R UpperArm','Bip01 R Clavicle'])&(BVy>Yh(132)),
     'vambrace_L': BVb=='Bip01 L Forearm', 'vambrace_R': BVb=='Bip01 R Forearm',
     'tassets': np.isin(BVb,['Bip01 Pelvis','Bip01 L Thigh','Bip01 R Thigh'])&(BVy>Yh(60))&(BVy<Yh(100)),
     'helm': BVb=='Bip01 Head'}
ARMS=np.isin(BVb,['Bip01 L UpperArm','Bip01 R UpperArm','Bip01 L Forearm','Bip01 R Forearm','Bip01 L Hand','Bip01 R Hand'])&(BVy<Yh(132))
LEGS=np.isin(BVb,['Bip01 L Thigh','Bip01 R Thigh','Bip01 L Calf','Bip01 R Calf'])&(BVy<Yh(60))
def check(W, detail=False):
    PA=pose(P,B,W); NA=poseN(N,B,W)
    BV=np.r_[pose(v[test],list(bn[test]),W),pose(lv,list(lb),W)]
    res={}
    def put(key,bad,s_,X):
        res[key]=(int(bad.sum()),float(s_[bad].max()) if bad.any() else 0.0)
        if detail and bad.any(): res[key+'_where']=np.round(X[bad][:6],1).tolist()
    for pn in parts:
        k=np.where(outer&(part==pn))[0]
        X=BV[REG[pn]]; bad,s_,a=through(X,PA,NA,k); put('body>'+pn,bad,s_,X)
        if pn in ('cuirass','tassets','pauldron_L','pauldron_R'):
            X=BV[ARMS]; bad,s_,a=through(X,PA,NA,k); put('arm>'+pn,bad,s_,X)
        if pn=='tassets':
            X=BV[LEGS]; bad,s_,a=through(X,PA,NA,k); put('leg>'+pn,bad,s_,X)
    for pi,po in PAIRS:
        X=PA[outer&(part==pi)]; k=np.where(outer&(part==po))[0]
        bad,s_,a=through(X,PA,NA,k); put(pi+'>'+po,bad,s_,X)
    return res
W0=saf.pose(HP,None,0) if which in ('ELF','MALE') else saf.pose(H,None,0)
if len(sys.argv)>3:   # arein_clip.py STYLE WHICH a:f - the points of one frame (bind coordinates of the armour part's nearest vertex)
    a_,f_=map(int,sys.argv[3].split(':')); r=check(saf.pose(HP,a_,f_),True)
    for k_,v_ in r.items(): print(k_,v_)
    sys.exit()
print('bind', {k:v_ for k,v_ in check(W0,True).items()})
for a in range(len(fr)):
    worst={}
    for f in range(0,fr[a],STEP):
        r=check(saf.pose(HP,a,f))
        for pn,(n1,d1) in r.items():
            w=worst.get(pn,(0,0,0)); worst[pn]=(max(w[0],n1),max(w[1],d1),f if n1>w[0] else w[2])
    print('motion %2d'%a, ' '.join('%s:%d/%.1f@%d'%(pn,*w) for pn,w in worst.items() if w[0]), flush=True)
