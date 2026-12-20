# Community Patch 1.0.3 analysis (2026-12-07)

harness.py runs her dinput8.dll setup in unicorn against the original Heroes.exe and pickles, per ini key, the exe bytes it
changes, its VirtualAlloc blocks and the DLL image after setup (env KDLL = dll path, KOUT = result folder, KCNT = instruction
limit; argument = the one ini key switched on, `*` = all, NONE = none). The 1.0.3 setup runs through
InitOnceExecuteOnce(0x10051ED8, 0x10002440 -> 0x10001560); it must run with no instruction limit (pattern scans).
compare.py: per fix, 1.0.1 vs 1.0.3 (site bytes, data constants, hook routines). collisions.py: 1.0.3 sites vs our built exe.
Paths inside are the /tmp ones used on 2026-12-07 (results in /tmp/kp103, /tmp/kp101/res). Findings: notes/fix-register.md.

## Port (Test 40)
    KNAME=PORT python3 harness.py Pathfinding,Rotation,EquipmentResistance,CombatBonuses,Frontal,VoiceInterruption,OfficerHealSound,LavaRender,SaveEnumeration,SaveDelete,SaveIntegrity,SaveSlots,AIFilterFix,ElementalBoostFix,ScorpionRefactor,MapSizeExpansion,EllenHomingArrows,LipSyncFix   (KNAME=PORT2)
    python3 gen103.py /tmp/kp103/res_PORT2.pkl HER_dinput8.dll ORIGINAL_Heroes.exe      # -> ../../out/keaton_fixes.py
crt103.json maps her CRT helpers to repl103.c stand-ins; sites103.json names each site's fix; fnstarts.json = exe function
starts around her sites. Checks: tools/emu-tests/t6_kf3.py, t7_trx.py, t8_kf3run.py.
