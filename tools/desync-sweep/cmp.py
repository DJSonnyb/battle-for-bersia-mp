import json,re,collections,os
pairs=json.load(open('/tmp/sweep/pairs.json'))
def parse(fr):
    T=collections.defaultdict(lambda: {'j':{},'d':{},'og':[]})
    for l in fr:
        m=re.match(r'FR t(\d+) (.*)',l); t=int(m.group(1)); r=m.group(2)
        if r.startswith('rng'):
            a=r.split(); T[t]['rng']=(a[1],a[2]); T[t]['cmd']=a[4]
        elif re.match(r'p\d+ j\d+:',r):
            pj,h=r.split(':'); p,j0=re.match(r'p(\d+) j(\d+)',pj).groups()
            for k,x in enumerate(h.split()): T[t]['j'][(int(p),int(j0)+k)]=x
        elif re.match(r'p\d+ t\d+ ',r):
            a=r.split(); p=int(a[0][1:]); tr=int(a[1][1:])
            T[t]['d'][(p,tr)]=dict(x=a[2],y=a[3],hp=a[4],st=a[5],c=a[7:12])
        elif r.startswith('og'): T[t]['og'].append(r)
    return T
def carry(T):
    last={}; out={}
    for t in sorted(T):
        last.update(T[t]['d']); out[t]=dict(last)
    return out
res=[]
seen=set()
for v in pairs:
    a,b=v[0],v[1]
    if not a['fr'] or not b['fr']: continue
    if a['fr']==b['fr']: continue
    key=(a['turn'],tuple(sorted((a['says'],a['own']))))
    if key in seen: continue
    seen.add(key)
    A,B=parse(a['fr']),parse(b['fr']); CA,CB=carry(A),carry(B)
    common=sorted(set(A)&set(B))
    first=None
    for t in common:
        ja,jb=A[t]['j'],B[t]['j']
        dif=[k for k in set(ja)|set(jb) if ja.get(k)!=jb.get(k)]
        rngd=A[t].get('rng')!=B[t].get('rng'); cmdd=A[t].get('cmd')!=B[t].get('cmd')
        if dif or rngd or cmdd:
            first=(t,sorted(dif),rngd,cmdd); break
    if not first:
        res.append(dict(game=os.path.basename(a['path']),turn=a['turn'],kind='no difference inside window (both FR equal on common turns)')); continue
    t,dif,rngd,cmdd=first
    comps=collections.Counter()
    detail=[]
    for k in dif:
        da,db=CA[t].get(k),CB[t].get(k)
        if not da or not db: comps['troop missing on one PC']+=1; detail.append((k,'missing')); continue
        names=['x','height','z','hp','state']
        n=min(len(da['c']),len(db['c']))
        if n>=5: d=[names[i] for i in range(5) if da['c'][i]!=db['c'][i]]
        else:
            d=[nm for nm,f in (('x',da['x']!=db['x']),('z',da['y']!=db['y']),('hp',da['hp']!=db['hp']),('state',da['st']!=db['st'])) if f]
        if not d and (da['st']!=db['st']): d=['troopstate']
        if not d: d=['(hash only, detail not printed yet)']
        for x in d: comps[x]+=1
        detail.append((k,d))
    res.append(dict(game=os.path.basename(a['path'])+' + '+os.path.basename(b['path']),desync_turn=a['turn'],first_turn=t,window_start=common[0],
                    at_window_start=(t==common[0]),rng=rngd,cmd=cmdd,troops=len(dif),comps=dict(comps),detail=detail[:6]))
json.dump(res,open('/tmp/sweep/res.json','w'),default=str)
for r in res: print(json.dumps(r,default=str)[:400])
