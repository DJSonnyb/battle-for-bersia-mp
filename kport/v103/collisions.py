import sys; sys.argv=['x']; exec(open('/tmp/kp103/an/cmp3.py').read().split("for k in sys.argv[1:]:")[0])
import importlib.util,glob,os
OURS=pefile.PE('/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe').get_memory_mapped_image()
n=min(len(EIMG),len(OURS))
spec=importlib.util.spec_from_file_location('kf','/home/claude/battle-for-bersia-mp/out/keaton_fixes.py'); kf=importlib.util.module_from_spec(spec); spec.loader.exec_module(kf)
kset=set()
for k,a,o,nb in kf.PATCHES:
    for j in range(len(nb)): kset.add(a+j)
ours=set()
for i in range(0x1000,n):
    if EIMG[i]!=OURS[i]: ours.add(0x400000+i)
ours_only=ours-kset
print('our changed bytes',len(ours),'of which not Keaton-1.0.1:',len(ours_only))
# our changed functions
ourfn={}
for a in ours_only: ourfn.setdefault(fname(a),[]).append(a)
keys=[os.path.basename(p)[4:-4] for p in glob.glob('/tmp/kp103/res_*.pkl')]
keys=[k for k in keys if k not in('ALL','none')]
for k in sorted(keys):
    r=ld(f'/tmp/kp103/res_{k}.pkl'); hits=[]; fhits=set()
    for a,o,nb in r['diff']:
        rng=set(range(a,a+len(nb)))
        if rng&ours_only: hits.append(hex(a))
        f=fname(a)
        if f in ourfn: fhits.add(f)
    if hits or fhits: print(f'{k}: byte overlap {hits}; same function as ours: {sorted(fhits)}')
print()
for f in ['FindMatchingEntityAndAllocPoolSlot','DispatchTargetListFilter','LoadTroopAIScript','KUF2FX_ChillingIce::Render','KUF2FX_HealingMagic::Render','K2UnitView::NoOpStub','ceneRenderer_DispatchObjectMessage','Audio_RemapCueIndex','K2MenuTrpInfoAndBrck::ValidateJobChange','CGame::UpdateMissionStageLoop','K2Troop::TryActivateAbility','K2FlyingUnitView::ProcessMessage','LoadCustomBarrackFile','K2LocalPlayer::RebuildTroopStatusCache','Kuf2MenuManager::Initialize','K2MenuBattle::Update','FormationMenu_PopulateCandidateList','FormationMenu_UpdateHelpAndInput','K2SoundManager::LoadSoundBankFile','K2TroopView::K2TroopView','PrecacheTroopAndEquipmentAssets','Act_ShowSkippingMessage::Execute','K2MenuTrpInfoAndBrck::HandleState4SubAction','K2MenuTrpInfoAndBrck::UpdateOfficerDetailPanel','SkillUpgradeUI::RefreshLearnedSkills']:
    addrs=sorted(ourfn.get(f,[]))
    # group
    grp=[]
    for a in addrs:
        if grp and a-grp[-1][1]<=4: grp[-1][1]=a
        else: grp.append([a,a])
    s=[]
    for lo,hi in grp:
        ins=instrs_covering(bytearray(OURS[:n]),lo,hi-lo+1)
        o=instrs_covering(EIMG,lo,hi-lo+1)
        s.append(f'{lo:#x}+{hi-lo+1}: {"; ".join(i.mnemonic+" "+i.op_str for i in o[:2])}  =>  {"; ".join(i.mnemonic+" "+i.op_str for i in ins[:2])}')
    print('##',f); [print('   ',x) for x in s[:6]]
