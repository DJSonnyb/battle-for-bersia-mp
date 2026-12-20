import re,sys,json,collections
paths=[l.strip() for l in open('/tmp/nl_paths.txt')]
D=re.compile(r'DESYNC at turn (\d+): slot (\d+) says ([0-9a-f]{8}), slot (\d+) differs')
V=re.compile(r'\(slot (\d+) value ([0-9a-f]{8})\)')
games=[]
for p in paths:
    try: L=open(p,encoding='latin1').read().splitlines()
    except Exception: continue
    i=0
    while i<len(L):
        m=D.search(L[i])
        if m:
            T,s,x,me=int(m.group(1)),int(m.group(2)),m.group(3),int(m.group(4))
            y=None
            if i+1<len(L):
                v=V.search(L[i+1]); y=v.group(2) if v else None
            # FR block that follows
            fr=[]; j=i+1
            while j<len(L) and j<i+20000:
                if 'FR flight recorder' in L[j]: 
                    k=j+1
                    while k<len(L) and '] FR t' in L[k]: fr.append(L[k].split('] ',1)[1]); k+=1
                    break
                if D.search(L[j]): break
                j+=1
            # header info: test build, map
            games.append(dict(path=p,turn=T,says=x,own=y,slot=s,me=me,fr=fr,line=i))
            # skip further desyncs of this battle
            k=i+1
            while k<len(L) and 'battle end' not in L[k]: k+=1
            i=k
        i+=1
json.dump(games,open('/tmp/sweep/games.json','w'))
print('first desyncs',len(games),'with FR',sum(1 for g in games if g['fr']))
pairs=collections.defaultdict(list)
for g in games:
    if g['own']: pairs[(g['turn'],frozenset((g['says'],g['own'])).__repr__())].append(g)
pp=[v for v in pairs.values() if len({x['path'] for x in v})>=2]
print('paired games',len(pp),'paired with FR on both',sum(1 for v in pp if all(x['fr'] for x in v[:2])))
json.dump([[x for x in v] for v in pp],open('/tmp/sweep/pairs.json','w'))
