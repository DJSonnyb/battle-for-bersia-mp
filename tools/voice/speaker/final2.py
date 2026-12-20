import numpy as np,csv,pickle,warnings,collections; warnings.filterwarnings('ignore')
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
E=np.load('emb.npy'); cues,frm,dur=pickle.load(open('frm.pkl','rb'))
P=[lab[c]['portraits'].split() for c in cues]; k,_,_=pickle.load(open('thr.pkl','rb')); gm=pickle.load(open('gmmU.pkl','rb'))
L,g,sg=pickle.load(open('gmmcv.pkl','rb')); comb=pickle.load(open('combcv.pkl','rb'))
GB={'0010','0050','0060','0070','0080','0090','1000','1060','3060','9000','9200'}
inG=np.array([cues[i][:4] in GB for i in L])
# thresholds on lines from Gerald's missions/castle: allow at most 1 error each side
sN=np.sort(comb[(g==0)&inG]); sG=np.sort(comb[g==1])
hi=sN[-2]; lo=sG[1]
print('in-mission labelled: G %d others %d  hi %.2f lo %.2f'%(g.sum(),((g==0)&inG).sum(),hi,lo))
print('  sure G',((comb>hi)&inG).sum(),'wrong',((comb>hi)&inG&(g==0)).sum(),' sure not',((comb<lo)&inG).sum(),'wrong',((comb<lo)&inG&(g==1)).sum(),' unsure',((comb>=lo)&(comb<=hi)&inG).sum())
U=[i for i,p in enumerate(P) if '-1' in p]
X=StandardScaler().fit_transform(E); Lr=list(L)
p=np.mean([SVC(C=3,class_weight='balanced',probability=True,random_state=s).fit(X[Lr],g).predict_proba(X[U])[:,1] for s in range(3)],0)
p=np.clip(p,1e-3,1-1e-3); s=np.log(p/(1-p))+k*np.array([gm[cues[i]] for i in U])
out=[]
for j,i in enumerate(U):
    c=cues[i]; m=c[:4]; here=m in GB
    if not here: v='Not Gerald (he is not in this mission)' + (' - but sounds like his actor' if s[j]>hi else '')
    else: v='Gerald' if s[j]>hi else 'Not Gerald' if s[j]<lo else 'Unsure - listen'
    out.append((c,v,s[j],dur[c],lab[c]['text']))
out.sort(); pickle.dump((out,hi,lo),open('final2.pkl','wb'))
print(collections.Counter(o[1] for o in out))
for o in out:
    if o[1] in ('Gerald','Unsure - listen') or 'actor' in o[1]: print('%s %-12s %6.2f %s'%(o[0],o[1][:12],o[2],o[4][:85]))
