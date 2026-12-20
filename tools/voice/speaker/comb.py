import numpy as np,csv,pickle,warnings; warnings.filterwarnings('ignore')
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
E=np.load('emb.npy'); cues,frm,dur=pickle.load(open('frm.pkl','rb'))
L,g,sg=pickle.load(open('gmmcv.pkl','rb'))
X=StandardScaler().fit_transform(E)
ps=cross_val_predict(SVC(C=3,class_weight='balanced',probability=True,random_state=0),X[L],g,cv=StratifiedKFold(5,shuffle=True,random_state=0),method='predict_proba')[:,1]
short=np.array([dur[cues[i]]<2 for i in L])
print('svm short AUC %.3f'%roc_auc_score(g[short],ps[short]))
z=lambda v:(v-np.median(v))/np.std(v)
# combined: logit svm + scaled gmm
lg=np.log(np.clip(ps,1e-3,1-1e-3)/(1-np.clip(ps,1e-3,1-1e-3)))
k=np.std(lg)/np.std(sg); comb=lg+k*sg
print('comb AUC %.3f short %.3f'%(roc_auc_score(g,comb),roc_auc_score(g[short],comb[short])))
# thresholds: hi = lowest score above which no non-Gerald; lo = highest below which no Gerald
hi=comb[g==0].max(); lo=comb[g==1].min()
for t in np.percentile(comb,[50,60,70,80]): pass
order=np.argsort(comb)
print('non-G max %.2f  G min %.2f'%(hi,lo))
# choose bands that keep CV errors at <=1 each side
sG=np.sort(comb[g==1]); sN=np.sort(comb[g==0])
lo_t=sG[2]; hi_t=sN[-3]
print('lo_t %.2f hi_t %.2f'%(lo_t,hi_t))
print('labelled: sure G',(comb>hi_t).sum(),'(wrong %d)'%((comb>hi_t)&(g==0)).sum(),' sure not',(comb<lo_t).sum(),'(wrong %d)'%((comb<lo_t)&(g==1)).sum(),' unsure',((comb>=lo_t)&(comb<=hi_t)).sum())
pickle.dump((k,lo_t,hi_t),open('thr.pkl','wb'))
