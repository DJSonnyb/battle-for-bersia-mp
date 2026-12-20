import numpy as np,csv,pickle,warnings; warnings.filterwarnings('ignore')
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
E=np.load('emb.npy'); cues,frm,dur=pickle.load(open('frm.pkl','rb'))
P=[lab[c]['portraits'].split() for c in cues]; k,lo,hi=pickle.load(open('thr.pkl','rb')); gm=pickle.load(open('gmmU.pkl','rb'))
L=[i for i,p in enumerate(P) if len(p)==1 and p[0]!='-1']; U=[i for i,p in enumerate(P) if '-1' in p]
X=StandardScaler().fit_transform(E); g=np.array([P[i][0]=='0' for i in L]).astype(int)
p=SVC(C=3,class_weight='balanced',probability=True,random_state=0).fit(X[L],g).predict_proba(X[U])[:,1]
p=np.clip(p,1e-3,1-1e-3); s=np.log(p/(1-p))+k*np.array([gm[cues[i]] for i in U])
out=[]
for j,i in enumerate(U):
    c=cues[i]; v='Gerald' if s[j]>hi else 'Not Gerald' if s[j]<lo else 'Unsure - listen'
    out.append((c,v,s[j],lab[c]['text']))
out.sort(); pickle.dump(out,open('final.pkl','wb'))
for o in out: print('%s %-16s %6.2f %s'%(o[0],o[1],o[2],o[3][:80]))
import collections; print(collections.Counter(o[1] for o in out))
