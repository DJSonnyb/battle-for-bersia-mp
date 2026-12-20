import numpy as np,csv,pickle,warnings; warnings.filterwarnings('ignore')
from sklearn.mixture import GaussianMixture
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
cues,frm,dur=pickle.load(open('frm.pkl','rb'))
P=[lab[c]['portraits'].split() for c in cues]
def cmn(C): return (C-C.mean(0))  # per-utterance mean norm
def feats(c):
    C=frm[c]; d=np.vstack([np.zeros((1,20)),np.diff(C,axis=0)]); return np.hstack([cmn(C),d])
F={c:feats(c) for c in cues}
L=np.array([i for i,p in enumerate(P) if len(p)==1 and p[0]!='-1']); g=np.array([P[i][0]=='0' for i in L]).astype(int)
def adapt(ubm,X,r=8):
    post=ubm.predict_proba(X); n=post.sum(0); ex=(post.T@X)/np.maximum(n[:,None],1e-6)
    a=(n/(n+r))[:,None]; m=GaussianMixture(ubm.n_components,covariance_type='diag')
    m.weights_=ubm.weights_; m.covariances_=ubm.covariances_; m.precisions_cholesky_=ubm.precisions_cholesky_; m.means_=a*ex+(1-a)*ubm.means_; return m
def train(idx):
    allX=np.vstack([F[cues[i]] for i in idx]); rng=np.random.default_rng(0); allX=allX[rng.choice(len(allX),min(60000,len(allX)),replace=False)]
    ubm=GaussianMixture(64,covariance_type='diag',max_iter=50,random_state=0).fit(allX)
    G=adapt(ubm,np.vstack([F[cues[i]] for i in idx if P[i][0]=='0']))
    O=adapt(ubm,np.vstack([F[cues[i]] for i in idx if P[i][0]!='0']))
    return G,O
def score(m,c): G,O=m; X=F[c]; return (G.score_samples(X)-O.score_samples(X)).mean()
s=np.zeros(len(L))
for tr,te in StratifiedKFold(5,shuffle=True,random_state=0).split(L,g):
    m=train(L[tr])
    for j in te: s[j]=score(m,cues[L[j]])
print('GMM AUC %.3f'%roc_auc_score(g,s)); short=np.array([dur[cues[i]]<2 for i in L]); print('short AUC %.3f n=%d'%(roc_auc_score(g[short],s[short]),short.sum()))
pickle.dump((L,g,s),open('gmmcv.pkl','wb'))
m=train(L); U=[i for i,p in enumerate(P) if '-1' in p]
pickle.dump({cues[i]:score(m,cues[i]) for i in U},open('gmmU.pkl','wb'))
