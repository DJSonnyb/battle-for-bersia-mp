import numpy as np,csv,pickle,warnings; warnings.filterwarnings('ignore')
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.model_selection import StratifiedKFold, cross_val_predict
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
E=np.load('emb.npy'); cues,frm,dur=pickle.load(open('frm.pkl','rb'))
L,g,sg=pickle.load(open('gmmcv.pkl','rb')); k,lo,hi=pickle.load(open('thr.pkl','rb'))
X=StandardScaler().fit_transform(E)
ps=cross_val_predict(SVC(C=3,class_weight='balanced',probability=True,random_state=0),X[L],g,cv=StratifiedKFold(5,shuffle=True,random_state=0),method='predict_proba')[:,1]
ps=np.clip(ps,1e-3,1-1e-3); comb=np.log(ps/(1-ps))+k*sg
pickle.dump(comb,open('combcv.pkl','wb'))
o=np.argsort(-comb)
import collections; cnt=collections.Counter()
print('top non-Gerald:')
n=0
for j in o:
    if g[j]==0:
        i=L[j]; c=cues[i]; p=lab[c]['portraits']
        if n<25: print('  %.2f %s portrait %s %s'%(comb[j],c,p,lab[c]['text'][:70]))
        if comb[j]>-3.43: cnt[p]+=1
        n+=1
print('non-G above lo by portrait:',cnt.most_common(12))
