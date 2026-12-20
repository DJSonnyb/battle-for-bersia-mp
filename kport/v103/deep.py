import sys; sys.argv=['x']; exec(open('/tmp/kp103/an/cmp3.py').read())
import collections
KEYS='Pathfinding Rotation EquipmentResistance CombatBonuses Frontal OfficerHealSound LavaRender SaveEnumeration SaveDelete SaveIntegrity SaveSlots CustomSaves CrossFactionVoice VoiceInterruption'.split()
for k in KEYS:
    k1={'SaveSlots':'SaveSlots99'}.get(k,k)
    a=ld(f'/tmp/kp101/res/res_{k1}.pkl'); b=ld(f'/tmp/kp103/res_{k}.pkl')
    nb={x[0] for x in ld('/tmp/kp103/res_NONE.pkl')['diff']}; b['diff']=[x for x in b['diff'] if x[0] not in nb]
    sa=summarize(a); sb=summarize(b)
    fa=collections.Counter(); fb=collections.Counter()
    for ad in sa:
        if sa[ad][1]=='code' and int(sa[ad][2],16)<0x34000000: fa.update(reach(a,int(sa[ad][2],16)).values())
    for ad in sb:
        if sb[ad][1]=='code' and int(sb[ad][2],16)<0x34000000: fb.update(reach(b,int(sb[ad][2],16)).values())
    da=set(fa)-set(fb); db=set(fb)-set(fa)
    print(f'{k}: functions reached 1.0.1 {len(set(fa))} / 1.0.3 {len(set(fb))}; differing bodies: {len(da)} old-only, {len(db)} new-only')
