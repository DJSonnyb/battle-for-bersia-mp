import sys,os,csv,subprocess,tempfile,wave
sys.path.insert(0,'/home/claude/battle-for-bersia-mp/tools/voice')
import extract_lines as X
V='/home/claude/work/voxall/ENG'; os.makedirs('wav',exist_ok=True)
lab={r['cue']:r for r in csv.DictReader(open('labels.csv'))}
n=0;bad=0
import glob as G
for bank in sorted({os.path.basename(f)[:-4] for f in G.glob(V+'/*.xwb')}):
    cues,bn=X.xsb_cues(f'{V}/{bank}.xsb'); wb=X.XWB(f'{V}/{bank}.xwb')
    for c in lab:
        if not c.startswith(bank.lower()+'_'): continue
        ws=cues.get(c)
        if not ws: bad+=1; print('nocue',c); continue
        bi,wi=ws[0]
        if bn[bi]!=wb.name: bad+=1; continue
        tag,ch,rate,fmt,raw,seek,ns=wb.entry(wi); fn=f'wav/{c}.wav'
        if tag==3:
            with tempfile.NamedTemporaryFile(suffix='.xwma',delete=False) as t: t.write(X.xwma_riff(ch,rate,fmt,raw,seek))
            r=subprocess.run(['ffmpeg','-v','error','-y','-i',t.name,'-ac','1','-ar','16000','-c:a','pcm_s16le',fn],capture_output=True); os.unlink(t.name)
            if r.returncode: bad+=1; continue
        else:
            bad+=1; continue
        n+=1
print('extracted',n,'missing',bad)
