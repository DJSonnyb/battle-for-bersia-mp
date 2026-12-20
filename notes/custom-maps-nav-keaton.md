# Custom maps, .nav generation and Keaton's findings (saved 2026-11-19)

## Agreed build plan
- Test 22: co-op fixes, music rotation, custom-job equipment, lobby colours (team mates share any colour; purple/brown icons).
- Test 23: custom maps slot + lobby auto-download of map files between players + file check before battle;
  six new team colours (notes/new-team-colours.md); .nav generation in the editor; Bersia_Map_Forge.html on the GitHub test page.
- Testers use the standalone tools/map-editor/Bersia_Map_Forge.html (the artifact page can't save for people outside the account).

## What really blocks troops (Keaton, confirmed against the code)
- The .map cell grid (chunk 2) never blocks movement. 0x40 is read only by the troop-AI attack check (FUN_00574bb0) and
  Set Fire targeting (FUN_0047bb00); 0x38 obstacles give collision/bounce (trees, props); 0x07 slow levels + slope give drag
  (speed factor clamp 0.2..1.2, never zero). Keaton: "initial resistance, then you can walk through".
- Only the .nav mesh stops troops (they can't leave it, slide along open edges), plus the 3000-unit map edge and the troop's
  allowed rectangle. Most Live maps have no .nav -> troops can walk through walls/cliffs there.
- Docs say the PC game never loads .nav from Data\Mission\Live (only 4_Colonock, 4_ToukenCliff, 6_DryGlade, 6_Nymphbarren ship one)
  -> the mod must point the loader (FUN_005985c0, called from FUN_00595010) at the Live folder.
- ACT_BLOCK_AREA (63) / ACT_OPEN_AREA (64): used by no shipped stage file (scanned all 209); BLOCK_AREA fills flipped rows. Skip.

## Castle walls (Keaton)
- Wall cells = 0x60 (0x20 special/large collision + 0x40), a 0x40 surround strip; both cleared when the wall breaks.
- Base .nav covers the wall area with small dense triangles; K2CastleWall cuts nav cells within 1200 units at battle start and
  restores them when broken -> placed castle walls (401, 425, 430, 434 + broken 402/426/431) become real breakable walls.
- Wall HP: ACT_SET_WALL_HP (144) by prop instance id (used 30x: 0080, 2000, 2040, 3060).
- Map chunks per Keaton: 00 height/tiles, 01 props, 02 collision (0x80 forest), 03 exposure/canopy, 04 water/river, 05 fuel.
  (Our code check: arrow/wyvern forest penalty uses the 0x80 bit, x0.8 shooter / x0.5 target; chunk 3 is loaded but no reader
  found. Editor keeps 3 and 5 in step with forest anyway.)

## Editor work for Test 23
1. .nav generator: walkable cells minus Block paint and solid props; conforming triangulation (shared edges must match corner to
   corner or the game won't link cells, FUN_00799c80 / FUN_0059d2d0); dense near castle walls; target a few hundred triangles.
2. Placing a castle wall stamps 0x60 footprint + 0x40 strip, rotated, footprint from the player's PropAttrMap.DAT.
3. "Wall HP" box per placed wall -> ACT_SET_WALL_HP in the stage triggers.
4. Warn when heights change under an existing river (chunk 4/14 kept as-is; no river making yet).
5. Ask Keaton to check the first generated .nav with her parser.

## Keaton's 255-troop engine edit (not released yet)
- Makes 255 troops on a map run without lag; she is still fixing volume (sound) problems. User will ask her to share when ready.
- Before adding: lockstep safety (any change to troop updates must be identical on both PCs; render/sound-only changes are safe),
  her list of changed addresses/bytes to check against our hooks, and fit with our sound code (music rotation, snd fixes).
- Ties in with: 5-player slowdown, Insanity/bigger waves, editor limits (stage troop warning at 230, max troops at once 230).
- After co-op is stable.

## Bridges 480 / 484 (KeatonKuF 2026-12-01)
They crash the game as they are: their prop class loads the bridge class. To use them, their class must be ID_PROP_MISC
(prop data file) or the mod must treat them as misc props when they load. Hidden in Map Forge again (published 2026-12-01).
USER: no separate test build for this - fold it into a later build when convenient.

## Crusaders decompilation (received 2026-12-02)
- /home/claude/decomp/kufc/c: decompiled C of KUF Crusaders' exe, 14 361 functions sorted by subsystem (INDEX.csv: address, class, name, file).
- /home/claude/decomp/kufc/catalog: functions-catalog.csv (name + one-line meaning), callgraph.csv, vtables.csv, rtti-classes.json, strings.csv.
- Crusaders addresses differ from Heroes.exe; match by class/function names and strings. A Heroes decomp is due from the same person.

## Heroes decompilation (received 2026-12-02 14:07)
- /home/claude/decomp/kufh/c + /home/claude/decomp/kufh/catalog. Addresses match Heroes.exe 1:1 (checked 0x53B130, 0x55DA70,
  0x6AD1C0, 0x799C80, 0x4BD700). Look a function up by address in catalog/functions-catalog.csv, read c/<archive_path>.

## Shadow's C++ SDK drop (received 2026-12-02 17:51)
- /home/claude/decomp/kufh-symbolized-cpp-and-db/sdk/src: decomp as C++ per class, every call shown with its name
  (e.g. `K2Troop::SetActive /* 0x0055da70 */(1)`). index/kufh_symbols.sqlite: functions (+ fts5 search), classes (1 296),
  fields (352, mostly field_XXXX), calls (103 112 caller->callee). Same for Crusaders under kufc-*.
- /home/claude/decomp/kufh-sdk-qol-tools: SDK headers (include/kufh, structs + named vtables, fields mostly unnamed),
  QoL dinput8.dll proxy (IAT hooks only; retail_accurate_mode=true by default = off), Python tools: kuf_dat_tool.py (data
  archives), kuf_smfx_tool.py (.smfx meshes / .saf animations -> glTF/OBJ), Blender importer/exporter.
- Possible overlap with our patches if his DLL ever detours RenderEngine_LoadMesh 0x87CD60 (we patch 0x87CEC9/0x87CF30/0x87D646)
  or CStrFileLoader::LoadFileSync 0x88FB50 - not in the current source (only listed targets).

## In-game editor dropped (2026-12-02, user decision) - Map Forge is the only map editor
Full record, reasons and how to pick it up again: notes/ingame-editor-plan.md on branch map-editor (worktree /home/claude/edwt).

## Invasion AI and walls (v1.5.1 test 19, 2026-12-04)
- Wave lines' AI number = TROOP_AI_DEF ID in the stage's AI file (StageConfig+0x19C; Live Invasion stages: Data\AI\AI2_Ruin.txt). Spawn: Act_Invasion_Cnt_End 0x54A840 -> CopyTroopAiData.
- AI2_Ruin ID 1 (general infantry): ENGAGE_MERCIFULLY3 5000, ENGAGE 9999 worst ranged, ENGAGE_MERCIFULLY3 8000 (sight), ENGAGE_SCOUTER 4000, ENGAGE 999999. Each troop's AI runs every 6 updates (K2EngageManager round-robin slots).
- ENGAGE/ENGAGE_SCOUTER = attack order (route planned). The steering modes (follow 10% step 0x575AE0, engage 10 000 along the line 0x5752B0, cavalry charge 5 000 past 0x574BB0, cavalry archer 0x573240) order a point on the straight line: with a wall in between, the snapped goal flips sides every AI turn = troops spinning. Test 19: wall on the line (NavMeshTraceSegment2D 0x79A160) -> move to the real target instead.
- Map Forge: lone 0x20 cells (never in shipped maps) -> 0x10 soft obstacle.

## Test 21 (2026-12-04, Nokinsu / Swipez IceStorm Randomiser logs + dumps)
- Wave-5 crash (both PCs): dump 14dcedd1 = K2SapperTroop/K2SapperUnit (RTTI of the vtables 0x9912D0 / 0x991398) crashing in
  CStrAniSampledKeyFrame::SamplePosition 0x8937E3 from its view's SetAnimState. IceStorm has no sapper kinds and neither army had one
  -> a Randomiser Orc Sapper (28, T_TYPE_SAPPER 11). 28 left out of inv_rpool (10/11 already out since TEST52).
- Guards: IceStorm's enemy has 13 troops in no wave line (Ruin 30). inv_waveids reads the script (action 185 params 0-9) and the
  Randomiser gives them a kind from inv_gpool (0 1 13 14 16 18 29 40). CORRECTION: they have +0x26 STARTDISABLE = 0 and nothing
  enables them, so in the shipped maps they never appear - the golem/wraith report is about wave troops and is still open
  (test 21 logs elementals in ls_stuck).
- stg record +0x51 (race category -> troop +0x18F0) is stored in the file, not derived on load: stg_setjob sets it (Invasion only).
- Shutdown crash 66ba5f98: GameMain::ReleaseSubsystems 0x69AF30 deletes CGame+0x84 while it is still our static 0xAEF480 -> asm sm_del.
- Custom-map download also sends <name>.dds (minimap was white on the joiner).
- ls_stuck now also lists elementals 43-54 and sapper kinds with AI flag (+0x51) and position.

## Map Forge: troop kinds built in (2026-12-04, Nokinsu: "choose my own troop types and not borrow from different maps")
- tools/map-editor/make_troopkinds.py -> troopkinds.js: one .stg record per job (57 kinds), most common set-up in the game's
  missions; kinds no mission uses (11 15 17 37 39 47-54 56-60) made like stg_setjob does (soldier table 0xA4A120 / jobs_gen ch,
  TroopInfo formation, troop type, race). Leader 0 / look 255, level 1, area 0xFF.
- Waves page: + troop and Turn it into list "New troop: <colour group>"; "Start the waves from scratch" removes all groups and their
  enemy troops, keeps one empty group for wave 1. copyTroopKind keeps the arrival area (+0xA0). Test: e2e9.js.

## Nav round castle walls (deep dive 2026-12-05, Nokinsu: troops stuck at the broken walls, going left and right)
- Only prop class 7 (K2CastleWall: 401 425 430 434) and class 8 (K2CastleGate: 403 424 429 433) remove nav triangles round
  themselves at the start (TerrainSpatial_RemoveItemsInRadius 0x595BF0: triangle centre within 1200) and put them back on
  collapse / open (0x595A70). Collapse also clears a 12x28 (11x28 for type 0) 125-unit attr grid round the wall.
  Broken walls 402 426 431 are class 28 (plain K2Prop): no nav cut, no restore.
- Map Forge used to make every Block cell within 1300 of any wall prop walkable on the mesh (broken walls too, and 1300 > the
  1200 cut) -> Nokinsu's broken-wall gap had a dense mesh over solid Block, troops were routed into it and pushed back.
- Now: Block opened only round intact walls / gates, within 1000, and any mesh triangle over that Block must have its centre
  within 1150 of the wall (removed by the game at the start). Round every wall kind (broken too) the 3-cell margin is 1 cell,
  so gaps in castle walls stay passages.
- Game: test 22 guards GetTroopState 0x4260B0 (null -> 0) and K2TacticsInterface 0x478B54 (no player troop -> skip), the
  0x4260BA / 0x422F6D crashes (P2 with no troops, Co-op Story test 16 era; also 2026-10-14..26).

## Kendal 14 / 15 co-op (test 23, 2026-12-06, Beedle)

- Kendal 14 (E1115): the 13 Encablossa respawn triggers (CON_STATE_HP_PERCENT(troop, 0, ==) -> delay, ACT_RENEW_TROOP,
  ACT_SET_AI) have no ACT_RESET_TRIGGER, so every troop comes back once - the same in Crusaders' own K2Trigger::Update
  (0x493ED0). Two armies empty the field with 200+ s of the 800 s count left. Test 23 (network co-op, k14_loop in eq.c): each
  of those triggers gets CON_VAR(2, 0, ==) and ACT_RESET_TRIGGER, so they keep coming until the count ends (var 2 = flee).
  The four Spitters (35-38) still come once, as in the original.
- Kendal 15 (E1116): a run-for-it mission in the original data. Brood troops 4-9 have DIRECTATTACK 300 and 13/14/19-22 have 400
  (job default 18). Melee damage is a share of the defender's max HP (FUN_004a0e50: atk x n / 60 x HPmax / 10000), so the
  players' level (30 -> 62/64 in co-op) does not protect them: 300-400 is 17-22x a normal hit whatever the level. Co-op only
  adds +7 enemy levels (60 -> 67: HP, not damage). No recent AI change runs in co-op (all nav/engage hooks are gated
  !coop_net()). Spitter skills Lightning 13 + Ice 13 match their AI (Blizzard, Changing Weather). Crusaders' TROOP_DEF parser
  stores DIRECTATTACK in the same slot (9th stat float), so the 300/400 were in Crusaders too.
- Lobby numbering: Kendal 14 = E1115 (hold the walls, 800 s count), Kendal 15 = E1116 (run to the city), Kendal 16 = E1120,
  Kendal 17 = E1130 (the final: destroy the Encablossa stalks, "산삼뿌리", job 42).
- Kendal 17 / Regnier 14 (E1130 / X3130) co-op levels were wrong: 30 stalks at level 6/10 counted in the enemy median (10 / 14),
  so the players' army went to 12 / 16 against level-33 Encablossa Spitters (original: players 33). Test 23: job 42 is left out
  of the median (med_enemy and the inline one) and is not raised to hero + 3. New: army 35, hero 37, Encablossa 40.
  No other Crusaders co-op mission's median changes.
