# Merging Co-op Story into the main build - assessment (2026-12-09)

USER 2026-12-07: "when we get there, with no mistakes". USER 2026-12-09: "begin an assessment on how the merge between current
test builds and the coop story mode will be integrated together". Nothing is merged yet; this is the plan.

USER 2026-12-09 (direction): main's test build is the base and keeps ALL its fixes and improvements; only the Co-op Story mode
(the seamless story gameplay) is ported in. Where the two branches differ on anything that is not story mode, main wins.

Branches: main `v1.5-dev` (Test 43, f5aee5d) and `coop-story` (Co-op Story 48, 12f2b04). Split at 0d4d2ae (2026-12-02):
100 commits on main since, 71 on coop-story. Trial merge 2026-12-09 (scratch worktree, aborted, nothing committed).

## 1. What conflicts (11 files)

| File | Hunks | Resolution |
|---|---|---|
| out/patch_heroes_multi_lobby.py | 49 | 34 are code blobs / VA constants: rebuilt by relink, never hand-merged. The rest is the patch-site list: take main's file, then add the story sites (below). |
| net/net.c | 15 | see 2 |
| scripts/make_kuf.py | 4 | see 3 |
| scripts/relink.py | 1 | union of both call-site lists, minus the old filter hooks |
| net/eq.c | 1 | main's map story lines (tx_*) - keep; both sides' Crusaders fix merged to one copy by git (checked) |
| build.sh | 1 | new stamp, VER |
| .gitignore | 1 | union |
| notes/fix-register.md | 3 | both change logs, newest first; one decisions list |
| tools/emu-tests (emu.py, t11, t12) | 4 | main's copies (paths to main), add t13 with main paths |

### Patch sites
- main 263 sites, coop-story 241; union 278, no overlaps.
- 37 main-only (nav fixes, tactics guard, troop expansion, D3DX maths, frame limiter, achievements, sound / model jobs...): keep.
- 15 coop-story-only:
  - KEEP 8 story sites: 0x4F9A48 (pub), 0x5A1CC2 / 0x5A1CD2 (Save / Load), 0x69B4FF, 0x69B5D3, 0x69E624, 0x69EB16, 0x6A238C.
  - DROP 7: the old TEST42 AI-filter patches 0x6BA1E1, 0x6BA24C, 0x575BC9 and flt_a..flt_d (0x573EF2, 0x574049, 0x574441,
    0x57454A). Main's Test 40 removed them on purpose: Keaton's 1.0.3 AIFilterFix replaces them, and 0x6BA1E1 / 0x6BA24C /
    0x575BC9 are HER patch sites. A plain union would put ours back over hers. (Checked: no other story site touches any of
    her 88 sites.)

## 2. net.c hunks
1. map_name / valid_map / mode_name: main's Missions mode (3, MAP_NOMIS 99, "No custom missions") + coop-story's CS_ID block
   (9 entries, cs_names, cs_camp, cs_first). valid_map(mode 2) = 100 .. CS_ID + CS_N - 1. Id ranges never clash: versus 0-26,
   custom 27.., 99 no-missions, co-op 100-194, story 195-203 (one byte, room to 255).
2. lobby reader 'KS': coop-story moved it into cs_ks(); main's only change since the split is mode <= 3 -> put that into cs_ks.
   Keep coop-story's 'KR' / 'KG' / 'KY' lines.
3-5, 14. comments only.
6. ds_spread_c: coop-story's line (adds "|| cs_pend").
7. main's nav block (453 lines): keep.
8. hb_eng: same decision both sides; coop-story adds a log (story 37, P2's enemy HP bar). Keep the log only if that is still open.
9-11, 13. KTEXT vs .text placement of rnd_net_c / lp_unit_c / fx_room / fxh_mask_apply: decide by space (3).
12. main's Bone Dragon hit log (test 35): keep.
15. coop-story's "cs_rr_n = 0; cs_rr_got = 0;": keep.
Also: the lobby reader's "if (!buf || sz > 4096) break;" (both repos) -> read and drop, as coop-story 48 did for its own readers.

## 3. make_kuf.py (asm) hunks
1. achievements include: keep (main).
2. do_map: main moved the lobby map button to C (lb_map_next) - extend its co-op range to + CS_N in C; drop coop-story's asm.
3. lobby_rows: main's lr_fix (C) - extend its co-op range to + CS_N (story entries keep Co-op); drop coop-story's asm.
4. battle end: BOTH, in the order cs_wb, ach_battle, ls_end (checked: ach_battle reads nothing cs_wb resets).
Setup screen (cg_map, ocg, map_name's cstab): coop-story's SN = 9 version; better: the story names from C (cs_names) to save asm.

## 4. Space (the hard limit)
| Area | Limit | main now | story code to add | After merge |
|---|---|---|---|---|
| asm kuf.bin | < 0x8000 | 32324 (444 free) | ~516 + ~124 changed labels | OVER by ~100-200 unless the story's do_map / lobby_rows / cstab move to C (~260 saved) |
| net .text | 0xF000 | 61339 (~100 free) | ~530 | move the story's .text functions to KTEXT |
| netdata | 0x4000 | 15468 | ~84 | fits |
| .bss | to 0xB1C000 | FULL (8192) | 0 (story statics are in .ktext_d) | fits - no new bss |
| KTEXT | 0x3F000 | 206956 | ~33000 | ~240 KB, ~18 KB free |
Check all four after the first merged build (make_kuf asserts them).

## 5. Behaviour the merged build changes for Co-op Story (test these)
- Keaton's 1.0.3 port (.kf3: Scorpion Shock Wave, Elemental Boost, AI filter / avoidance, big maps, Ellen homing arrows,
  Ellen view guard) now runs in story battles too.
- Troop expansion (trx.c): only maps over 70 troops change; campaign stages are below that.
- Main's nav fixes (tests 16-19), tactics guard, frame limiter, D3DX maths, achievements: all modes.
- Map story lines (tx_get at 0x808AA0): only ids 60000+ while a stage carries Map Forge lines; story stages never do.
- Custom map download: main's 4 files (.dds too) - git took main's.
- Story missions count toward the co-op mission achievements: the story host starts each battle as the real co-op mission
  (cs_mission: want_map = 100 + idx, sent in 'KS'), which is what ach_battle checks. Nothing to add.
- New build stamp: everyone (main testers and story testers) updates together.

## 6. Before the merge (USER 2026-12-07)
- Co-op Story should also play the other Crusaders campaigns: Lucretia (chapter 8), Kendal (9), Regnier (10). Gerald (7) is in
  (46, fixed in 48). Each needs: cs_camp / cs_first / cs_names entries, CS_N and make_kuf SN, the cs_vw_recv chapter limit
  (now <= 7), the Crusaders installer's world-map files for that chapter.
- USER test of Co-op Story 48 (Gerald campaign end to end, castle / pub / save / Continue).

## 7. Order of work at the merge
1. Branch `merge-story` from v1.5-dev. `git merge coop-story`.
2. Resolve 1-3 above; patch-site list = main's + the 8 story sites; relink list = union minus flt_a..d.
3. Build; fix space (story asm -> C, story .text -> KTEXT) until make_kuf's asserts pass.
4. Check: every story call site reaches its function (disassemble), no overlap with Keaton's sites (kport/v103/collisions.py
   and the overlap script), emu t1-t13 on the merged exe.
5. USER tests one game of each mode (versus, co-op, Invasion, Roguelike, Missions, Co-op Story) before anything is published.

- 2026-12-10 (main Test 46, not yet in Co-op Story): map colour layers - net/tint.c (KTEXT/.ktext_d only, no asm area, no .bss), 32 call sites in the "test 46" relink list (map loaders 0x5982C9 / 0x5A57EB, terrain 0x8A12E6 / 0x8A13E4 / 0x8A1489, prop views 0x87E290 x11, grass 0x8612E9, ApplyRenderState x5, RestoreRenderState x4, tremble 0x8A2088, tree batches x5). None touch the story sites or Keaton's; take them over unchanged at the merge (rebuild t14).
