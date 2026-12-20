import numpy as np, wave, glob, os, csv
from scipy.fft import dct
from scipy.signal import lfilter
def readw(f):
    w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768; return x
def melfb(n=40,nfft=512,sr=16000,lo=60,hi=7600):
    m=lambda f:2595*np.log10(1+f/700); im=lambda m:700*(10**(m/2595)-1)
    pts=im(np.linspace(m(lo),m(hi),n+2)); b=np.floor((nfft+1)*pts/sr).astype(int); fb=np.zeros((n,nfft//2+1))
    for i in range(n):
        for k in range(b[i],b[i+1]): fb[i,k]=(k-b[i])/max(1,b[i+1]-b[i])
        for k in range(b[i+1],b[i+2]): fb[i,k]=(b[i+2]-k)/max(1,b[i+2]-b[i+1])
    return fb
FB=melfb()
def frames(x,L=400,H=160):
    if len(x)<L: x=np.pad(x,(0,L-len(x)))
    n=1+(len(x)-L)//H; idx=np.arange(L)[None]+H*np.arange(n)[:,None]; return x[idx]
def mfcc(x):
    y=lfilter([1,-0.97],1,x); F=frames(y)*np.hamming(400)
    P=np.abs(np.fft.rfft(F,512))**2; E=np.log(P.sum(1)+1e-10)
    M=np.log(P@FB.T+1e-10); C=dct(M,norm='ortho',axis=1)[:,1:21]
    return C,E,frames(x)
def f0(fr,sr=16000):
    out=[]
    for f in fr:
        f=f-f.mean()
        if np.sqrt((f**2).mean())<0.01: out.append(0);continue
        a=np.correlate(f,f,'full')[399:]; lo,hi=sr//400,sr//60
        k=lo+np.argmax(a[lo:hi]); out.append(sr/k if a[k]>0.35*a[0] else 0)
    return np.array(out)
def embed(f):
    x=readw(f); C,E,fr=mfcc(x)
    keep=E>np.percentile(E,30)  # speech frames
    C=C[keep]; d=np.diff(C,axis=0) if len(C)>1 else np.zeros((1,20))
    p=f0(fr[keep][::2]); p=p[p>0]
    ps=[np.median(p),np.percentile(p,10),np.percentile(p,90)] if len(p)>5 else [0,0,0]
    return np.concatenate([C.mean(0),C.std(0),np.abs(d).mean(0),np.log(np.array(ps)+1)]), C, len(x)/16000
if __name__=='__main__':
    lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
    cues=[];embs=[];frm={};dur={}
    for f in sorted(glob.glob('wav/*.wav')):
        c=os.path.basename(f)[:-4]; e,C,d=embed(f); cues.append(c); embs.append(e); frm[c]=C; dur[c]=d
    np.save('emb.npy',np.array(embs)); import pickle; pickle.dump((cues,frm,dur),open('frm.pkl','wb')); print(len(cues))
