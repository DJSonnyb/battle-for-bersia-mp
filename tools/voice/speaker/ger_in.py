import glob,os,struct,collections,pickle
src=open('/home/claude/battle-for-bersia-mp/tools/voice/gerald_lines.py').read()
src=src[:src.index('mis, txt, outcsv')].replace("n, = u('<I'); p += n * (544 if CRUS else 548)","n, = u('<I'); TR.extend(data[p+i*548:p+(i+1)*548] for i in range(n)); p += n * (544 if CRUS else 548)")
import sys; sys.argv=['x']; TR=[]
exec(src)
res={}
for f in sorted(glob.glob('/home/claude/game/Data/Mission/**/*.stg',recursive=True)):
    TR.clear()
    try: utt,acts=walk(open(f,'rb').read())
    except Exception as e: print('ERR',os.path.basename(f),repr(e)[:100]); continue
    lead=collections.Counter(t[0x58] for t in TR)
    names=[t[:32].split(b'\0')[0].decode('cp949','replace') for t in TR]
    g=any(t[0x58]==32 for t in TR); gn=any(('gerald' in n.lower()) or ('게럴드' in n) or ('제럴드' in n) for n in names)
    res[os.path.relpath(f,'/home/claude/game/Data/Mission')[:-4]]=(utt,g,gn,sorted(set(t[0x58] for t in TR)),names[:6])
pickle.dump(res,open('gerin.pkl','wb'))
by=collections.defaultdict(list)
for s,v in res.items(): by[v[0]].append((s,v[1],v[2]))
for u in sorted(by):
    if u<9000: print(u, ' '.join('%s:%s%s'%(s,'L' if g else '-','N' if gn else '-') for s,g,gn in by[u]))
