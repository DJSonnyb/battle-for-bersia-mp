import json,re,os,subprocess
dates={}
for l in open('/tmp/netlogs.txt'):
    d,sz,p=l.split(None,2); dates[os.path.basename(p.strip())]=d
pairs=json.load(open('pairs.json')); res=json.load(open('res.json'))
byname={}
for v in pairs:
    for g in v: byname[os.path.basename(g['path'])]=g
def info(p):
    L=open(p,encoding='latin1').read()
    m=re.findall(r'co-op level: (\w+)',L); mm=re.findall(r'(?:map|Map) (\d+|\w+)',L[:5000])
    mode='co-op '+m[-1] if m else ('invasion' if 'wave' in L.lower() else 'versus?')
    return mode
for r in res:
    if 'kind' in r: continue
    a,b=r['game'].split(' + ')
    ga,gb=byname[a],byname[b]
    t=r['first_turn']
    def lines(g,pfx): return [l for l in g['fr'] if l.startswith('FR t%d %s'%(t,pfx))]
    extra=''
    if r['rng']:
        ra,rb=lines(ga,'ra'),lines(gb,'ra')
        A=' '.join(x.split(' ',3)[3] for x in ra).split(); B=' '.join(x.split(' ',3)[3] for x in rb).split()
        k=next((i for i in range(min(len(A),len(B))) if A[i]!=B[i]),min(len(A),len(B)))
        extra='rng calls %d vs %d, first different caller #%d: %s vs %s'%(len(A),len(B),k,A[k] if k<len(A) else '-',B[k] if k<len(B) else '-')
    if r['comps'].get('hp'):
        extra+=' hits: '+str(lines(ga,'hit')[:3])+' | '+str(lines(gb,'hit')[:3])
    print(dates.get(a),'|',info(ga['path']),'| desync',r['desync_turn'],'first',r['first_turn'],'| rng',r['rng'],'cmd',r['cmd'],'|',r['comps'],'|',extra[:300])
