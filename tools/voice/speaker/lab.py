import sys,os,glob,csv,importlib.util
sys.argv=['x','/home/claude/game/Data/Mission','/home/claude/work/gvo/htext2','/dev/null']
src=open('/home/claude/battle-for-bersia-mp/tools/voice/gerald_lines.py').read()
src=src[:src.index('mis, txt, outcsv')]
exec(src)
rows=[]
for f in sorted(glob.glob('/home/claude/game/Data/Mission/**/*.stg',recursive=True)):
    try: utt,acts=walk(open(f,'rb').read())
    except Exception as e: continue
    T=texts('/home/claude/work/gvo/htext2/UserTextTable%04d_ENG.txt'%utt)
    for tn,op,a in acts:
        pr=[]
        if op in (6,89,504,700): pr=[(a[0],a[1])]
        elif op==160: pr=[(a[i],a[i+1]) for i in range(0,len(a)-1,2) if isinstance(a[i],int) and a[i]>=0]
        elif op==726: pr=[(a[1],a[2])]
        elif op==54: pr=[(-1,a[0])]
        elif op==70: pr=[(-1,a[3])]
        for por,tid in pr:
            if not isinstance(tid,int): continue
            s,cue=T.get(tid,('',''))
            if cue: rows.append((os.path.basename(f)[:-4],op,por,cue.lower(),s))
seen={}
for r in rows:
    seen.setdefault(r[3],set()).add(r[2])
with open('labels.csv','w',newline='') as fo:
    w=csv.writer(fo); w.writerow(['cue','portraits','text'])
    txt={r[3]:r[4] for r in rows}
    for c,p in sorted(seen.items()): w.writerow([c,' '.join(map(str,sorted(p))),txt[c]])
import collections
print(len(seen)); cnt=collections.Counter()
for c,p in seen.items():
    if c[:4] in ('0010','0060','0070','0080','1000','1060','3060','9000','9200'): cnt[tuple(sorted(p))]+=1
print(cnt.most_common(40))
