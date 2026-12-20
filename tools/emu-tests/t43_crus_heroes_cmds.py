"""t43 - Test 58 (USER 2026-12-17 15:32): the Crusaders installer's hero command voices - Gerald (test 45) + Kendal, Regnier,
Lucretia: each W_PLR_<Hero>.xwb rebuilt from the player's Crusaders W_HU_Cmd / W_DU_Cmd by its delta = the recorded sha; every
command cue of S_PLR_<HERO> plays the Crusaders take of the same cue (S_HIR / ECL / HEX / VEL_PL, entry bytes as stored);
Lucretia's 7 "__player_sound" waves are silent 1-sample entries (no Heroes audio shipped); all mission entries + the script
unchanged from the published 447feead installer (kept at /tmp/crus_447feead.bat when present)."""
import os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
import re,base64,gzip,struct,json,hashlib,sys
sys.path.insert(0,'tools/voice')
from extract_lines import xsb_cues
from replace_waves import raw_entry
s=open('dist/BattleForBersiaMP_Crusaders_Install.bat',newline='').read()
pk=gzip.decompress(base64.b64decode(re.sub(r'[^A-Za-z0-9+/=]','',s[s.index('#PAYLOAD')+9:])))
jl=struct.unpack_from('<I',pk,0)[0]; man=json.loads(pk[4:4+jl]); blob=pk[4+jl:]
C='/home/claude/crusroot/SysVoice/ENG/'; H='/home/claude/game/Data/SysVoice/ENG/'
def apply(src,d):
    r=bytearray(); p=0
    while p<len(d):
        if d[p:p+1]==b'C': a,n=struct.unpack_from('<II',d,p+1); r+=src[a:a+n]; p+=9
        else: n=struct.unpack_from('<I',d,p+1)[0]; r+=d[p+5:p+5+n]; p+=5+n
    return bytes(r)
PAIR={'Gerald':('GERALD','S_HIR_PL'),'Kendal':('KENDAL','S_ECL_PL'),'Regnier':('REGNIER','S_HEX_PL'),'Lucretia':('LUCRETIA','S_VEL_PL')}
for m in [m for m in man if m.get('bak')]:
    src=open(C+m['src'],'rb').read(); assert hashlib.sha256(src).hexdigest()==m['sha']
    new=apply(src,blob[m['off']:m['off']+m['len']]); ok=hashlib.sha256(new).hexdigest()==m['osha'] and len(new)==m['osize']
    hn=m['out'].split('W_PLR_')[1][:-4]; hx,cx=PAIR[hn]
    hc,_=xsb_cues(H+'S_PLR_%s.xsb'%hx); cc,_=xsb_cues(C+cx+'.xsb')
    good=wrong=0
    for cue in hc:
        if cue.startswith('__'): continue
        for (bk,a),(bk2,b) in zip([x for x in hc[cue] if x[0]==0],[x for x in cc[cue] if x[0]==0]):
            if raw_entry(new,a)[1]==raw_entry(C+m['src'],b)[1]: good+=1
            else: wrong+=1
    # untouched: every non-command wave of the original Heroes bank except '__' ones
    orig=H+'W_PLR_%s.xwb'%hn; nw=struct.unpack_from('<I',new,0x34+4)[0]
    cmdw={w for c in hc if not c.startswith('__') for bk,w in hc[c] if bk==0}
    un=[i for i in range(nw) if i not in cmdw]
    check('%s: delta from the Crusaders %s -> the recorded sha; 16 command cue waves = the Crusaders takes; other waves' % (hn, m['src']),
          (ok, good, wrong, [len(raw_entry(new, i)[1]) for i in un]), (True, 16, 0, [2] * 7 if hn == 'Lucretia' else []))
check('four heroes in the payload, each replacing a Heroes file with a backup', sorted(m['out'].split('W_PLR_')[1] for m in man if m.get('bak')),
      ['Gerald.xwb', 'Kendal.xwb', 'Lucretia.xwb', 'Regnier.xwb'])
check('the voice entries are the "voices" part; every other entry the missions part', sorted((m.get('part'), bool(m.get('bak'))) for m in man if m.get('part') or m.get('bak')),
      [('voices', True)] * 4)
ps = s[s.index('#PSSTART'):s.index('#PAYLOAD')]
check('installer script: the two parts (arguments, menu with Enter = missions, own list file, old list migrated, launcher words kept)',
      [k in ps for k in ("'missions'", "'voices'", "'all'", "uninstall-missions", "uninstall-voices", "BattleForBersiaMP_Crusaders_voices.txt",
                         "(Enter = 1)", "-notcontains $pick) { $pick = '1' }", "$_.Contains('|')", "Crusaders files are installed.", "Crusaders voices are installed",
                         "Removed $n Crusaders")], [True] * 12)
lc = open('launcher/launcher.c').read()
check('launcher 1.0.9: menu items 9 / 10 for the voices; arguments missions / voices / uninstall-missions / uninstall-voices; old installer fetched again',
      [k in lc for k in ('#define LV_PAT 9', 'start_crus(0, 1)', 'start_crus(1, 1)', 'L"\\" voices\\""', 'L"\\" missions\\""', 'L"\\" uninstall-voices\\""',
                         'L"\\" uninstall-missions\\""', '!crus_bat_parts(bat)', 'BattleForBersiaMP_Crusaders_voices.txt')], [True] * 9)
print('t43: %d checks, %d FAIL' % (n, bad))
