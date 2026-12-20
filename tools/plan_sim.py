"""simulate the installer's check step (exe_patcher.py PowerShell plan) for a game folder state; prints the files that would stop it"""
import re,base64,gzip,struct,json,hashlib,os,sys
def head(fn):
    s=open(fn,newline='').read(); pay=gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]','',s[s.index('#PAYLOAD')+8:])))
    jl=struct.unpack_from('<I',pay,0)[0]; return json.loads(pay[4:4+jl])['files']
E=hashlib.sha256(b'').hexdigest()
def plan(files, state, bak):
    bad=[]; acts={}
    for f in files:
        hd=state.get(f['path'],''); hb=bak.get(f['path'],'')
        if hd==f['nsha']: acts[f['path']]='ok'; continue
        if hd==f['osha']: acts[f['path']]='build'; continue
        if hb==f['osha']: acts[f['path']]='build-bak'; continue
        if f['any']: acts[f['path']]='build-any'; continue
        if f.get('opt'): acts[f['path']]='opt-skip'; continue
        bad.append(f['path'])
    return bad, acts
new=head(sys.argv[1])
G=os.environ['KUF_GAME']; X=os.environ['KUF_HEROES_EXE']
def steam(p):
    q=X if p=='Heroes.exe' else os.path.join(G,*p.split('\\'))
    return hashlib.sha256(open(q,'rb').read()).hexdigest() if os.path.exists(q) else ''
steam_state={f['path']:steam(f['path']) for f in new}; steam_state={k:v for k,v in steam_state.items() if v}
print('fresh Steam install:', plan(new, steam_state, {})[0])
for old in sys.argv[2:]:
    of=head(old); st=dict(steam_state); bk={}
    for f in of:
        if st.get(f['path'])==f['osha'] and f['osize']: bk[f['bak']] = f['osha']
        st[f['path']]=f['nsha']
    bkp={f['path']:bk.get(f['bak'],'') for f in new}
    bad,acts=plan(new, st, bkp)
    print('over', os.path.basename(old), '-> stops on:', bad, '| new files:', sorted({a for p,a in acts.items() if p in ('Data\\FX\\HealingTreeB.fxb','Data\\Units\\C_DWARF.SAF')}))
