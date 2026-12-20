# Co-op Story variant (USER idea 2026-11-29) - research

Goal: two players play a campaign from mission 1 like single player. Host = the campaign's hero (owns the normal save,
world map, dialogue). Player 2 has their own army, gold and pub purchases in a co-op run file, gets Pub + Barracks between
missions, and both set their troops on the briefing screen. Host only continues the run; if P2 leaves, both save and resume later.

## Game flow (main loop 0x69E4B0, state = flow +0x7C, jump table 0x69F270, flow_watch logs every change)
Single-player campaign (netlog 91d86220, a solo campaign session):
  06 -> 24 (world map init) -> 26 (world map) -> 27 -> 1F -> 2C -> 2D -> 2E   (event / story / briefing chain)
  2E -> 24 back to the world map, or 2E -> 15 (Game Main init = mission loading) -> 16 -> 18 (SP battle)
  18 -> 19 -> 15 -> 18 (mission part change, "load next mission") ... 18 -> 23 (campaign results) -> 24 (world map)
Network battles: 04 -> 15 -> 16 -> 17 (Live battle) -> 20 / 1A ...; co-op from the lobby 3E -> 17 -> 20 -> 21 -> 23 -> 3E.

- State 0x16 picks the battle state: 0x6A3F90 = flow object [0xA75180] +0x52 (the Live flag) -> 0x17 Live, else 0x18 SP.
- 0x17 (frame 0x69BC40) and 0x18 (frame 0x69BDE0) run the same battle; 0x17 adds the network pump (0x6A49A0, 0x7564F0,
  0x6A3F70/0x6A3F80/0x7566E0). Result codes: SP 6/7/0xB/0xD/0x13 -> 0x23 campaign results; Live only maps 0x10 -> 0x23.
  (v62/v1.5 co-op hooks already turn the mission-end actions into result 8 when 0xAE1BFE + co-op map id >= 100.)
- State 0x23 (0x69EB84): if Live (+0x52) -> MP results path (0x69EDC0); else the campaign path: end code from the battle
  manager [0xA62334] (0x47C770) -> world map 0x24 / next part 0x15 / ending states 0x38 / 0x3B, campaign save
  (0x71B280 = cs_save) on the way.
- The Live flag also changes troop set-up (skills from stage records vs single-player job skills, 0x56B9C9 / 0x55D495)
  and 0xAE1BFE strips leader item stats in MP battles - story mode must keep campaign item stats.

## Conclusion
Feasible in principle: the campaign path and the network battle share the loading state (0x15) and the battle code;
only the flag at +0x52 (and our own MP flags) decide Live vs single player, at state 0x16 and again at 0x23.
Plan: host runs the real campaign; at mission start (2E -> 15) switch the network battle on (as solo / network co-op
does), P2 loads the same stage through the existing co-op path with the host's deployed records (ls_army exchange);
at the battle end switch the Live flag and MP flags off before state 0x23 so the campaign's own results, save and world
map run on the host. P2 goes to a waiting screen (Barracks exists outside battle; Pub / shop + gold to build) and saves
its run file (like MultiplayerArmies.sav).

## Unknowns to test, in order
1. Solo (one PC): campaign mission started from the world map with the network battle switched on -> plays as state 0x17,
   ends, campaign results + save + world map work, next mission works.
2. Two PCs: P2 joins a "Co-op Story" session, loads the host's mission (stage id from the host; campaign variants of a
   mission must match), host's campaign troops + P2's run army, no desync; host back to the world map, P2 to its screen.
3. P2 between missions: Barracks, Pub / shop with P2's own gold (P2's reward = host's mission reward?).
4. Run file (run id + next mission), save / resume checks in the lobby.

## Player 2's Pub / Barracks follow player 2's faction (USER 2026-11-29)
If the host plays a human hero and player 2 brings e.g. Regnier, player 2 needs the dark faction's pub (mercenaries, items)
and barracks, not the host's. P2's screens are built from P2's run data: Barracks already offers the jobs of the army's race
(MP barracks). Pub: find how the game picks a campaign's pub stock (per campaign / chapter / mission); proposed rule = P2's
faction pub at the same stage of progress (host halfway through Ellen -> dark pub stock from halfway through Regnier),
fallback = a fixed per-faction mercenary / item list unlocking as the host's run progresses.

## Lobby and menus (USER 2026-11-30)
- A separate lobby game type, e.g. "Co-op Story" (the existing co-op mission mode stays as it is). It only offers the FIRST
  mission of each character's campaign; both players start there from the lobby (the lobby already sets up the network
  mission info the loading screen needs - the solo StoryTest=1 crash was exactly that missing).
- After each mission: host -> campaign results, save, world map; player 2 -> matching screen (world map view / Pub + Barracks).
  The host starts the next mission from the world map and player 2 is pulled into it (briefing screen for both).
- Continuing a saved run: a third entry on the MP menu next to Hero Battle and Troop Battle, e.g. "Continue Co-op Story":
  the host picks the run's save file; player 2 needs the matching run file (run id) to join. Details to be decided.
- Solo test results: story 1 (StoryTest=1, Live flag before loading) crashed on the loading screen (0x435820 -> flow +0x84
  network mission info is null, 0x437270). Story 2 (StoryTest=2) switches the flag on after loading at 0x69E624.
- Story 3 (USER 2026-11-30, solo, Ellen 2 from the world map): PASSED. Loaded as single player, Live flag on at the battle
  pick (0x69E624), played as state 0x17 to the end (16k turns, no crash; pause menu 0x37 -> 0x17 fix needed), end code 8 ->
  flag off -> 0x18 -> 0x20 -> 0x21 -> 0x23 -> world map 0x24/0x26. Success screen, gold/EXP, campaign save + reload and
  Ellen 3 all normal. Known: cut-scene camera wrong in a Live battle without the co-op setup (expected; real mode starts
  through the lobby's co-op path). Unknown 1 answered; next = two players (unknown 2).

## Seamless design (USER 2026-11-30: player 2 mirrors everything the host sees, except their own Pub / Barracks)
Findings:
- Campaign state = game data object [0xA75ED0] (0x290 bytes, ctor 0x71A130, reset 0x71A230). Saving serialises it into a
  memory stream (0x751340, up to 0x20000 bytes) with 0x71A3E0(stream); loading reads it back with 0x71A540(stream), then
  post-load steps 0x71B1D0 / 0x71CF30 / 0x71C140 / 0x59CEF0 / 0x71C2C0. -> the host can send its campaign state (<128 KB, like
  a custom map download) and player 2 loads it in memory only, never touching player 2's own save files.
- Flow states are handler functions on the flow object [0xA75180] (+0x7C state, +0x80 title-menu choice: 0 New Game -> 0x15,
  1 Continue -> 0x24, 5 Multiplayer -> 0x3E). World map 0x24 (0x6A2CA0) / 0x26 (0x6A2CF0) / 0x27 (0x6A2D90); story and
  briefing chain 0x1F (0x69C8D0) / 0x2C (0x6A3500) / 0x2D (0x6A3540) / 0x2E (0x6A3580).
- Battles: co-op stages are the campaign's own stage files ('0000' Ellen 1 ...), loaded Live with player 2's slot. The Live
  loading needs the network mission info at flow +0x84 (the story-1 crash) - set by the lobby; Co-op Story sets it from the
  campaign's next stage.
Plan (mirror = same data + same screens, driven by the host):
1. Lobby: game type "Co-op Story"; Start = host: New Game path (title choice 0), player 2: mirror mode; both load the first
   mission as a co-op battle (existing co-op path).
2. Battle end: host -> campaign results / save / world map (tested). Host sends its campaign state; player 2 loads it and
   enters the same screen. From then on the host sends every screen change (flow state + its parameters: chosen mission,
   story scene / dialogue page, cursor) and player 2 follows; player 2's own input is off except opening its Pub / Barracks.
3. Host starts a mission: both go to the briefing and load it as a co-op battle (stage id from the campaign).
Missions with no co-op table entry (P2 slot not set up yet) need one before they can be played this way.
- (USER 2026-11-30) Player 2 brings their own hero and army from their MP army selection (as in co-op now), not a campaign
  hero; their Pub / Barracks / Battle Order on the briefing screen work on that MP army, and its EXP is kept in their run.
- (USER 2026-11-30) Player 2 starts each run with only their hero; troops come from hiring officers (Pub) during the run.
  Exception: match the campaign's own start - e.g. Walter starts with 3 troops. Read each campaign's starting troop count
  from its first mission's stage file (the host's troops there) and give player 2 that many from their MP army.
- (USER / Iddy 2026-11-30) Every campaign seems to start the same way: intro cut-scene + mission 1, then the world map.
  So a Co-op Story run = the existing co-op start of the hero's mission 1, then the host's campaign (set up like New Game for
  that hero) takes over at the battle end.
- (USER 2026-11-30) Crusaders full runs later: port the campaign flow from the user's Crusaders PC files (as the missions and music were), after the Heroes campaigns work.

## Story 4 logs (Iddy, 2026-12-01, solo, StoryTest=2) - all three paths worked, no crash
- New Game: title 0x07 -> 0x08 (slot / hero screen; G+6A8 save name "SAVE GAME n", G+7F0 slot number) -> 0x09 sets the
  campaign: G+000 / G+004 (Walter 2 / 4, Ellen 0 / 0) and G+124 the first stage ("4000" Walter 1, "0000" Ellen 1) ->
  0x04 -> (Walter only: 0x05 -> 0x06, intro) -> 0x15 load -> 0x18 battle (single player; StoryTest only switches
  world-map missions to Live).
- Mission end: 0x18 -> 0x20 -> 0x21 -> 0x23 -> 0x24 -> 0x26 world map (G+124 "WorldmapField_4" / "_0", G+26C "\Worldmap\").
- Save: 0x26 -> 0x27 (G+6B0 save name, G+7F0 slot) ; exit -> 0x07 title.
- Continue / Load: 0x07 -> 0x08 -> 0x09 (G+434 = the save folder path, e.g. ...\Documents\KUF2 Heroes\SAVE GAME 9\) ->
  0x04 -> 0x24 -> 0x26 world map, campaign restored.
- So a Co-op Story start for the host = the New Game path with G+000 / G+004 / G+124 set for the chosen hero; the
  co-op battle replaces 0x15 -> 0x18 for mission 1; then 0x23 -> world map as above.

## Co-op Story test 1 (2026-12-01, branch coop-story from v1.5.1 test 7) - host plays the real campaign
- Lobby: co-op map list ends with "Co-op Story" (id 100+COOP_N). Host's Start sends nothing; the launch is diverted at state 0x3E
  (0xAE1BF2 = 1) to the title (7): New Game / Continue / hero choice / world map / briefing / saves are the game's own.
- Host's campaign loads a mission (0x15 entered from 0x04 / 0x06 / 0x2E / 0x19 / 0x23): stage G+0x124 looked up in the co-op
  table. Found + a player 2 in the lobby: the Start packet (KS) for that co-op id goes to player 2 (normal co-op launch on their
  side), the host sets md_body's flags and setmap's mission record (0xAEEC00 -> 0x7253F0) itself - no co-op army (keeps the
  campaign's). Not found / nobody there: the host plays the mission alone.
- Battle end code at 0x17: ls_end, flags off, lobby joinable again, state -> 0x18 (campaign results / save / world map).
- Player 2 after the battle: normal co-op results, leaves the lobby (mp_wb) -> rejoins the host's lobby for the next mission.
- Open questions for the test: does the host get the campaign army or the stage's mission army in a network load (logs:
  "sent my army", placements); results / save / world map after a network battle; player 2's lag (army exchange waits 60 s).
- Rework before any test (Dr.dray's decomp index, 2026-12-01: 0x69B390 = battle load): with flow +0x54 the loader's first block
  sets the campaign from the MP profile's hero (0x6AA430), the stage from the MP map record and G+0x704; its second block places
  the MP army (snap_stub already skips it in network battles), runs armyfix (needed) and sets G+0x10 from the MP profile. And
  0x6A0D70 only sets a New Game's campaign from mission 1's hero while +0x52 is OFF. So: +0x54 on with the first block read as off
  (cs_k54 at 0x69B4FF) and G+0x10 skipped (cs_beb0 at 0x69B6DC); +0x52 / 0xA7511C only at the battle pick (cs_pick at 0x69E624,
  as Story 3). No +0x84, no AEF462 (campaign music), no setmap record.
- Test 1 = first missions only. Mission 2+: the host's campaign army (G, 0x6B43D0 with +0x55) vs player 2's PC building the host's
  side from the mission's default army - needs the host-army sync first (next test). Host's mission troops still get the co-op
  level / skill raises (eq.c, same on both PCs) - to revisit for the campaign.
- Direct start (codex interface.md 5.2 + Kuf2HeroTitle.cpp, 2026-12-01): lobby entries "Co-op Story: <hero>" (7) + "Co-op Story:
  Continue". A hero entry does the chapter select's New Game at the diverted 0x3E: G.0x6AA3F0(campaign), G.0x6AA4E0("%04d" first
  stage, 0x6A8380() folder, 2, false), G.0x6AB510(0) (C_ flag), G.0x6A4AC0(1) (G+0x32E), flow +0x80 = 0 -> state 4 -> mission 1.
  Table 0x0099CFE0: Ellen 0/0000, Rupert 1/1000, Leinhart 3/3000, Walter 4/4000, Urukubarr 2/2000, Morene 5/5000, Cirith 6/6000.
  Continue keeps the title route (host picks the save).
- Codex: pause = app +0x50 via FUN_00426160 only in the battle loop (pause_hook makes it 0 in network battles) - pause cannot
  freeze one PC's units; troop state 8 = victory cheer; AI runs in 6 round-robin groups.

## Seamless co-op campaign - spec (USER 2026-12-02)
- Player 2's progress is his own and saved separately (troops, gold, levels) and carries over between sessions.
- Player 2 brings his own hero choice (not a copy of the host's hero): e.g. host Ellen, P2 Gerald.
- The host controls the world map: selecting missions, entering castles. P2's screen mirrors it.
- Castles: P2 gets the real campaign Pub / Barracks for HIS roster (not the MP Barracks).
- Host picks the next mission -> P2 is pulled to that mission's briefing screen; host presses Start -> P2 starts too, from his briefing.
- Stays connected between missions (test 6: P2 keeps the story lobby).
Phases:
1. Mission 2+: send the host's campaign army to P2 (P2 builds the host's side from the stage default today -> desync).
2. P2 co-op profile: own roster/hero/gold, saved to its own file; P2's battle army = that roster (not the MP army).
3. World map mirror: P2 loads the host's campaign world map view-only; host's moves / castle entries / mission pick sent over.
4. Briefing pull + start from the briefing; castles: P2's own Pub / Barracks on his profile.
- (USER 2026-12-02) Continue: the host must be able to load any campaign save and go straight to the world map with player 2 kept
  together (lobby entry "Co-op Story: Continue" should open the game's Load screen directly, not just drop to the title).
Revised plan after test 11 (P2's progress must be a CAMPAIGN roster, test 11's MP-army file is the wrong format):
  A. Continue -> Load screen from the lobby; world map with the lobby kept.
  B. P2 sees the host's world map: host writes its world-map snapshot (FUN_005a34e0, as on leaving the map) on arriving at the map,
     sends it; P2 loads it view-only (controls off), army position kept up to date.
  C. P2's own campaign roster + gold/EXP in its own save, swapped into the snapshot P2 loads (part 5, 487-byte records; G+0x0C/0x10).
  D. Castles: P2 follows the host in, real Pub/Barracks on his roster. E. Briefing pull-in + P2's roster into the battle (KR-style).

## Test 12 / 13 (2026-12-02)
- Test 12 (stage 1, Continue): "Co-op Story: Continue" in the lobby -> title -> the title's own Load screen opens by itself
  (menu manager vf+8 (4, 0x11, 0x22A, -1, 0, 0, 0, 1), as K2MenuTitleMenu 0x7289E5) once title sub-state 3 is up. Save picked ->
  title result 3 -> state 4 (+0x80 = 1) -> that save's world map, lobby kept. cs_ng stays set, so state 4 from 9 is not taken as a New Game.
- Test 13 (stage 2, world map view): host on entering 0x26 calls the snapshot writer 0x5A4CC0 and sends Documents\KUF2 Heroes\kuf.sav
  as 'KG' pieces (3 KB; campaign G+4, C_ flag G+0x6FC). 'KW' was taken (lockstep re-request). Host pumps the network on the map:
  answers 'KV' (P2 asks every 5 s while in a story lobby without a map), drops the rest.
  P2 in the story lobby (title sub-state 5): writes the snapshot to its own kuf.sav, 0x6AA3F0(campaign), 0x6AB510(C_), 0x6A4AC0(0)
  (G+0x32E fresh-map off), G+0x435 = 0 (no slot), 0xA73545 = 0, title +4 = 3, state 9 -> 4 -> 0x24; +0x88 = 1 at 4/0x24/0x25 (roster
  replaced from the snapshot). On the map: chat_until blocks pad and keys (view only); 'KS' -> net_go and map end code 5
  (wm+0x14) with AE1BF4 = 1 / AEF461 = 0 -> title -> lobby (open_lobby_keep) -> lobby_active sees net_go -> co-op launch.
  'KR' (host's army records) taken on the map too. A new 'KG' on the map -> back to the lobby, which re-enters with the new map.
- Not yet: the army marker following the host's moves, castles (stage 4), briefing (stage 5), P2's own roster (stage 3).

## Tests 16-19 (2026-12-02)
- 16: test 11's CoopStoryArmies.sav swap switched off (P2 sent 0 troops -> crash 0x4260BA/0x422F6D). Confirmed working (Ellen 3 co-op, 13 min, 0 desyncs).
- 17: ability heals packed per troop (pid 0xFFFB, 40 bytes: who, amount, 256-bit soldier mask, merged with the bundle's last
  order); Curatio overflowed the 1400-byte bundle (2005 x "order dropped"). Also needed on v1.5-dev (normal co-op has the bug).
- 18: host resends the snapshot 1 s after its army's point (*(wm+0x38))[0] changes; P2 reloads in place: end code 3 -> 0x28 ->
  0x24 (G+0x32E cleared again at 0x24, +0x88 = 1).
- 19 (stage 3, Iddy chose B): CoopStoryArmy.sav = 'KCS1', gold, EXP, roster (count + n x 487). Made from the lobby's chosen MP
  army (profile 0x4372D0 +0x1DC + 0x3C*[0xAE1D7C] + 0x30, 0x6B3020 with a C thiscall memory stream, vt slot 3 = write). Spliced
  into the snapshot at 0x15C (part 5) before P2's kuf.sav is written; gold/EXP into G+0x0C/0x10 at 0x24; saved back (0x6AAF60)
  when P2's map closes or reloads. P2's input is on while K2WorldMap+0x74 >= 0 (in a castle).
- KTEXT nearly full after 19 (0x26BD2 of 0x27000): cs_rdiag removed. Next code must free space first.
- Open: P2's army in battle still from the MP army (stage 5 needs the story roster -> network army); P2 earns no story gold/EXP
  yet; keep scenes on P2 may run PlayGame; P2 can save a campaign slot from a castle.
- 23: story missions keep P2's levels (ls_army cs_story: no level scaling / job upgrade). .kjb VirtualSize 0x38000 (KTEXT < 0x2F000).
- 24: P2's network army from the story army: cs_sa_army (ls_army, before ls_army_n[ls_my]): roster record -> 0x725D20 troop ->
  0x726560 (read stream, vt slot 2) -> 0x6B45A0(B, troop, rec copy of the first deployed record). Hero, 3 normal, 1 support, enabled.
- 25: story pause-menu exit: cs_wb turns battle end code 5 into 7 (bm+0x14), cs_exit7 -> bloopA returns 7 -> 0x23 -> world map.
- 26: P2 EXP: G+0x10 at 0x17 entry vs 0x23 entry -> story army EXP; G+0x10 put back (MP army untouched). Host gold delta
  (G+0x0C at cs_mission vs world-map arrival) -> 'KY' -> P2 story gold.
- 27: briefing pull-in. Host 0x2C (co-op mission) -> 'KB' + mission name. P2 on the map: 0x6AA4E0(G, name, 0x6A8380(), 2, 0), map
  exit 1 -> 0x27 -> 0x1F -> 0x2C/0x2D (his own briefing with his roster; roster ids normalised hero 0, others 1..). Host Start
  ('KS' in 0x2D) -> briefing world [0xA75108]+0x14 = 1 -> 0x2E loads the stage + 0x6B2120 -> at 0x15 the player-0 records'
  WORLDMAPID (+0x5A, int8) are kept as his picks, +0xE90 dropped, -> title -> lobby launch; cs_sa_army takes the picks. P2's own
  Start: picks kept, back to the map (0x24). Host leaves the briefing (new map 'KG') -> P2's briefing code 7 -> map.

## Crusaders campaigns in Co-op Story (USER 2026-12-02: "take what you need from it for when we add the crusaders campaigns")
- Reference: Crusaders decompilation in /home/claude/decomp/kufc (c/INDEX.csv + catalog/functions-catalog.csv).
  156 functions in game/campaign-worldmap: K2WorldMap, K2WorldMapInterface (HandleCommand/Update), K2WorldMapCastle,
  KufBriefing, WorldMap_OnArriveAtNode, SaveSlotHeader_Reset; save/roster code under game/core and ui-menus.
- Use it to see how the Crusaders world map, briefing, save slots and roster differ from Heroes before extending cs_view /
  cs_sa_* / the briefing pull-in (tests 12-28) to the Crusaders campaigns. Crusaders addresses do not match Heroes.exe:
  match by class/function names and strings; the Heroes decomp (due) gives the Heroes side.

## Test 28 exit path checked against the Heroes decomp (2026-12-02)
- CGame::UpdateStateMachine 0x69E4B0, state 0x17 (Live loop 0x69BC40): 1/8/0xF/0x1A->0x20, 3->0x19, 2->stay, 5->0x1A, 0x11->0x1B,
  0x12->0x1C, 0x10->0x23; no case for 7 (the test 27 freeze). Single-player loop state 0x18 (0x69BDE0): 6/7/0xB/0xD/0x13 -> 0x23.
- State 0x23 router: G+0x52 (Live flag, CGame::GetFlag52 0x437420) off and battle world set: campaign id (0x4C7F10) != -1 ->
  end code (bm+0x14): 8 -> +0x88=0 -> 0x24, 0xF -> +0x88=1 -> 0x24, 7 -> 0x6A4A00(0), +0x88=1 -> 0x24 (world map), 6 -> 0x24 (won),
  5 -> title, 3 -> 0x15 reload. Flag on: 0x11->0x13, 0x12->0x10, 8/0xF/0x10->0x13, else stays (would loop).
- Test 28: cs_wb sets code 7 and cs_off clears G+0x52; bloopA returns 0x10 -> 0x23 -> campaign branch -> code 7 -> world map. Consistent.

## Test 29 (2026-12-02): merge of v1.5-dev (tests 9-11) into coop-story
- Stage cache +0xE90 (checked in the Heroes decomp): LoadStageScriptBridge 0x6B8F00 allocates the stage script (0x280 bytes +
  records); GameMain::InitStage 0x69B390 frees it itself after building the world (ReleaseStageScript 0x6B8FD0, "DeleteScript").
  cs_rr_take (host) and the P2 0x15 pick-up zero +0xE90 so InitStage loads the stage again -> the briefing's copy is never freed
  (a few hundred KB per mission). Calling 0x6B8FD0(gx) there instead would free it; left as is for now because nothing proves no
  other object still points into the briefing's stage at that moment, and the leak is small. Revisit with a long-session test.

## Test 31 (2026-12-03): live world map, direct mission start, quicker Continue
- USER: "a live world map ... a true mirror shared between both players"; Continue looks odd (title menu, then the save list);
  player 2 "briefly sent to menu before being pulled into the mission".
- World map = points joined by roads (WorldMapManager [0xA62338]): vector<Entry7C> of points at +0x40 (id +0, x +4, z +0xC,
  open +0x61, neighbours vector<Entry8> +0x68), current point +0x38, destination +0x3C, state +0x28 (0 idle, 1 walking,
  5 arriving -> +0x38 = +0x3C, OnArriveAtNode 0x5A7520; 2 -> EnterLocation 0x5A6C50; 6 leaving a location -> 0x5A6E10 sets
  +0x74 = -1), location screen +0x74 (-1 out, 0 location menu, 1..6 facilities), step +0x98/+0x9C (12, x3 hurried by 0x5A2C60).
  MoveToAdjacentNode 0x5A2B30 (thiscall, node) / FindNodeById 0x5A2360 (thiscall, id) / SetState 0x5A2320.
- Host: 'KJ' (from, to) when a walk starts, 'KH' when hurried, 'KN' (point) on arrival; no snapshot after moves any more.
- Player 2: queue, same calls on his map when idle and out of locations; hurries while moves wait; his own walks cancelled
  (state 0); out of step / not at the host's arrival point 4 s later -> 'KV' -> snapshot reload (the old way, as a repair).
- Not mirrored yet: leaving a castle/location - player 2 leaves it himself, then his army catches up.
- Player 2's mission start: from his briefing (0x15 with net_go) straight to state 0x3E with AE1BF2 = 1 -> sw_hook md_body -> 0x15
  (the lobby launch's own switch), G put back first (cs_vw_restore). No title / lobby on the way.
- Continue: the Load screen opens 2 ticks after the title menu is up (was 15).

## Test 32 (2026-12-06): Swipes on Ellen 3 - P2's battle order, gear, levels
- USER test 31: world map, briefing, mission start and Continue all worked. Swipes (P2): Regnier level 99 (his story army was
  copied from his MP army, 9 troops), "regnier was not first but his archers were", D.Elf Archers with orc shields.
- Cause of order + gear: cs_sa_army fills each record from a copy of the MP HERO record; 0x6B45A0 only ever sets +0x25 (hero)
  and writes only the item slots the troop has. So the archers' record kept +0x25 = 1 (0x6B4960 -> role 0 -> a second hero:
  battle p4 t0 = job 18, two job-36 hero companions) and Regnier's gear in their empty slots (log: archer slots 2-5 =
  Regnier's types 81/20/22/32). Fix: +0x25 / +0x27 = 0, +0x5C and +0x1A0 item blocks = 0xFF (empty, as in the .stg files),
  officer count 0 for non-heroes, before the converter.
- Levels (USER chose "match host, then grow"): cs_sa_level at the roster swap (cs_vw_write): a 'KCS1' army (new, or made before
  test 32) is lowered once - hero to the host's hero level, others to the host's best role-3 troop - by scaling skill points
  (level = sum of points), spent EXP with them, HP/SP via 0x6AA2B0 (thiscall G); read/written with 0x726560 / 0x726270 in
  place; then 'KCS2' (done) and saved. Higher host levels later do not raise P2's army: it grows on its own.

## Test 33 (2026-12-06): stale host start
- Swipez (P2) joined the host's new story lobby and launched Ellen 1 alone at once (host still in the lobby), dropped after 60 s,
  twice. His log: after the host quit Ellen 3, a host 'KS' put him map -> title -> lobby (3970125) but no launch followed; net_go
  stayed 1. Joining the new lobby (on_enter reads its map/mode: Ellen 1 co-op) -> lobby_active saw net_go -> launch.
  (The host had run a quick Versus battle in between; his log was lost to a restart.)
- Fix: net_go cleared on lobby join (on_enter) and leave (net_leave); a start not taken within 20 s is dropped (flow_watch).

## Test 34 (2026-12-06): New Game makes a new story army
- Swipez, fresh Ellen campaign: picked Gerald, came in as Regnier (CoopStoryArmy.sav is one file, kept across campaigns).
- Host: the story start 'KS' from a New Game (prev state 0x04 / 0x06) sets pk[15] |= 0x80 (story starts never have spectators).
  P2 (cs_ks): cs_sa_fresh -> cs_sa_get skips the file and makes the army again from the chosen MP army (old one replaced).
- A 'KCS1' (not yet matched) army in battle (cs_sa_army): records above the mission's co-op level (coop_army_lv / coop_tgt_lv)
  are lowered to it, skills scaled (sk_scale) - done on P2 before sending, so both PCs place the same records. The first world
  map then matches it to the host for good ('KCS2').
- Open (Swipez): Ellen 1, the orc officer's red HP bar under him shows for P1, not for P2 (BattleHud::DrawUnitOverheadBars
  0x45D1F0 lists records only when the HUD's leader matches the current one - to check).

## Test 35 (2026-12-06)
- Test 34 New Game: P2 came in as Gerald level 29 (his MP level): with the file load skipped, cs_sa was never allocated, so
  cs_sa_get returned 0 and the MP army went in unchanged. cs_sa is now allocated before the army is made.
- Enemy HP bars for P2 (also normal co-op, same fix as v1.5.1 test 25): 0x4D0F39 HasEntry30(enemy troop, this PC's hero troop)
  in K2LocalPlayer::RebuildTroopStatusCache -> hb_eng: also passes when the hero troop has the enemy in its own engaged list or
  as its target (+0x1504). Swipez: bar showed while only he fought the orc rider, gone once Ellen engaged it.

## Test 36 (2026-12-06)
- Test 35 worked for the New Game army (Gerald level 5 in Ellen 1, 57 EXP earned). After Ellen 1 player 2 crashed when the host's
  world map arrived: cs_sa_level -> 0x6AA2B0 -> 0x6B04C0 with the troop table G+0x5A0 = 0 (released after the network battle).
  HP recompute only when G+0x5A0 and +0x5A4 are set; the hero's SP (+0x6C, the one roster value the battle uses) computed here
  (min(2300, (level-1)*30+350), as 0x6AA1C0).

## Test 37 (2026-12-06): HP-bar diagnostics
- Test 35's hb_eng did not bring player 2's bar back (Swipez, Ellen 1 orc rider). hb_eng now logs ("hp bar check"), once a second,
  up to 200 lines, while an enemy troop's leader has the hero-hit flag (+0x38 part +0x11): whether its engaged list has my hero
  troop, mine has it, it is my target (+0x1504). No lines at all = the check is never reached (flag +0x4C / 0x4D0D90 earlier tests).

## Test 38 (2026-12-06): player 2's troops kept out of the host's roster
- Ellen 1-2 with Swipez (test 37): fine until the host's Barracks after Ellen 2 - Ellen gone, two Gerald units. Player 2's battle
  troops carried his story roster ids (WORLDMAPID +0x5A from 0x6B45A0: hero 0, others 1..); the host's end-of-battle merge
  SyncUnitRecordsFromCommandSources 0x6B2370 (skipped in Live mode, so host only) adds/updates the campaign roster from every
  troop it walks with an id >= 0. Player 2's placed troops now get +0x5A = -1 (both PCs, cs_story). Their ids could also have
  matched mission scripts that address the host's roster troops by id.
- HP-bar log (test 37, Ellen 1 orc rider, player 2): "its list has mine 1, my list has it 1" every time - the engagement check
  passes, so the bar's state is set; if it still does not show, the drawing side (BattleHud::DrawUnitOverheadBars 0x45D1F0:
  HUD leader +0x48C == current leader, 2000-unit range) is next.
- Player 2's results screen (state 21) stayed 73 s after Ellen 2 (host 9 s) - waits for his button press? To ask.

## Test 39 (2026-12-06): player 2's result screen closes with the host's
- USER (Ellen 2): player 2 was away at the result screen, the host went on; when player 2 pressed A much later his world map ran
  (sound, log) but stayed hidden behind the loading screen. Player 2 reads no network messages in state 0x21, so the host's
  world map ('KG', sent at the host's 0x26) waited, then arrived twice with his own 'KV' ask.
- USER's idea: the host's A closes both result screens. Host: 'KD' on Steam P2P channel 1 at "result screen done" (cs_kd_send).
  Player 2: 0x69EB16 (state 0x21's Live loop call) -> res_loop -> cs_res_loop: while the loop answers 2 (stay), channel 1 is read
  4x a second; 'KD' -> answer 1 (= a button press) -> 0x23. Channel 1 emptied at battle start (0x17). Channel 0 untouched.
- HP bar for player 2: still not shown although the engagement check passes (test 37 log) - the drawing side is next
  (BattleHud::DrawUnitOverheadBars 0x45D1F0); parked as cosmetic for now.

## Test 40 (2026-12-06): heals packed per troop (also v1.5.1 test 27)
- Swipez: Curatio only healed Gerald back to 70-80%. Host log Ellen 2: 494 x "order dropped (bundle full, 40 bytes)", 99 in one
  turn - one 0xFFFB order per soldier because each soldier is healed by its own amount. Now pid 0xFFFA: troop + 3 bytes per soldier
  (index, amount in whole HP rounded up), extended in place while it is the bundle's last order (ls_hlast).

## Test 41 - P2's enemy HP bar (2026-12-06)
- Dr.dray's pack (5-6 Dec) has K2LocalPlayer 0x4D0D90 rebuilt: a troop's bar is set from the leader part's +0x11 "hit by a hero"
  flag AND the engaged check, and the rebuild clears the flag (0x4CF5C0(0)) as it reads it.
- lp_build_c rebuilt slot 0 first, then P2: on P2's PC slot 0 consumed the flag whenever P1's hero was engaged, so P2's record never
  saw a hit. Now the HUD player (bm+0x2C) is rebuilt first. Drawing side 0x45D1F0 no longer suspected.
- Same test: network-sync audit from Dr.dray's pack (K2LeaderUnit 0x4C9680 asks for "the player"):
  - 0x5AE350 / 0x426070 = this PC's human. Unit AI used it: officer AI 0x4CAD60 (charges "the player's" hero), leader 0x4C92D0 /
    0x4C9680 (bodyguard swap), officer special 0x4CA920, flag bearer 0x4A49E0 -> lp_unit_c: nearest living human hero (network only).
  - Troop AI conditions SHOWN_ON_THE_MAP (7) / NOENEMY_ON_THE_MAP (10) at 0x5714EF / 0x5715D5 -> lobby player 1's side.
  - Game RNG 0x437F90 (~550 sites, mostly FX): logic draws (charge knock-back 0x503BB7/CA, hero knock-down 0x4E9442, 0x4F3176) now
    own generator seeded per turn and counted in the flight recorder; per-PC draws (camera 0x495116.., 0x498839/47, voice 0x476D2C,
    danger meter 0x4D1F38) private generator. Single player unchanged.
  - Checked and left: hero-side "is local" tests (rumble, HUD, feedback), troop sites gated by the Live flag, archer warning, commands.

## Crusaders campaigns in Co-op Story - plan (2026-12-07, USER: before the merge)
Crusaders campaign index (kufc DAT_00745208): 0 H Gerald (WMBLOCKINFO_HN), 1 V Lucretia (VL), 2 E Kendal (EL), 3 X Regnier (HT);
field script name by kufc GetCampaignWorldmapFieldName 0x54D940 ("WorldmapField_H/V/E/X"). Heroes chapters 0-6 use suffix _<n>
(table 0x99CFE0, cleared mask G+0x698, WMBLOCKINFO_<n>.DAT in Data/Map, WorldmapField_<n> / WorldmapCastle%04d_<n> / Worldmap_<n>).
Have: Worldmap_E/H/V/X.map + .dds, WorldmapField_E/H/V/X.stg, WorldmapCastle0001-0010_E/H/V/X.stg (Mission.rar), all missions,
text (ENG.zip incl. TextTable_Pub_E/H/V/X), voice, sound, AI, sets, cameras. MISSING: WMBLOCKINFO_HN/VL/EL/HT.DAT (world-map
points and roads; Crusaders data\map) - asked the USER.
Steps: 1 world-map files as Heroes chapters 7-10 (installer writes converted copies under Heroes names; crusconv extended to
world-map scripts and their trigger codes; WMBLOCKINFO format check against Heroes); 2 chapter table / save / cleared mask /
C_ mode for 7-10 (exe); 3 each campaign's start (army, gold, hero) from kufc's new-campaign code; 4 text ids (point names,
castles, pub) moved clear of Heroes'; 5 story chain incl. ACT_LOAD_MISSION (E1120 -> E1130) and endings; 6 Co-op Story lobby
entries + P2 pull-in as for Heroes; 7 Crusaders installer; 8 test one campaign end to end first.
Order (USER 2026-12-07, easiest first): Gerald (H, 11 missions, the starting campaign) -> Lucretia (V) -> Kendal (E) / Regnier (X).
First check: crusconv already converts WorldmapField_H.stg (72 triggers, all world-map actions named, nothing dropped; text table
9040; map worldMap_h.map, set w_h(01)000245.set, sky World_H01.SMF). Gerald needs WMBLOCKINFO_HN.DAT from the USER.
2026-12-07 USER sent Crusaders Movie.zip (a/b/c.avi, credit01/02.avi, Kuf01.avi, backsky02.avi) and Interface.zip (loose files:
fonts, K2UVList*.txt incl. K2UVListWorld.txt, Interface_Worldmap_Live.txt, menu id headers) - kept in /home/claude/crusdata.
Still missing: WMBLOCKINFO_HN/VL/EL/HT.DAT (Crusaders data\map, or packed in data1-5.Dat - kufc loads data1..5.Dat).
2026-12-07 USER sent Crusaders Map.zip -> /home/claude/crusdata/Map. WMBLOCKINFO_HN/VL/EL/HT.DAT are the Heroes format ('WMBI',
v102), all parse to the end: HN 15 points (castles Esse 1 / stage 1, Hironeiden 5 / stage 5, human base 10008 / stage 8; battle
labels 20..170 = H0020..H0170), VL 15, EL 20, HT 17; castle types all ones Heroes supports. Point name text ids 1801.. clash with
Heroes' SystemTextTable0000 1800-1942 -> Crusaders point names need their own ids / table.

## Co-op Story 46 (2026-12-07): Gerald's campaign (Crusaders) - first build
- Heroes.exe keeps the Crusaders campaigns as chapters 7-10: table 0xA4C268 {index, race, char} 7 Gerald (0, 32), 8 Lucretia
  (1, 43), 9 Kendal (2, 37), 10 Regnier (3, 34); hero sysvoice W_PLR_GERALD.. (0x6A1xxx switch); loading-picture counts
  0xA42004[7..10] = 3,3,3,5. Every world-map file is named from the chapter: WorldmapField_7.stg, WorldmapCastle%04d_7.stg,
  Data\Map\WMBLOCKINFO_7.DAT, Data\Voice\<L>\9007 (world map, 9000+n) / 9207 (briefing, 9200+n), UserTextTable9307 (pub, 9300+n).
  The world-map script actions Crusaders uses (ACT_WORLD_SET_PUB_MERCENARIES, SET_TRAINING_MISSION, ...) are all in Heroes.
- Files (crusconv/campaign.py H -> cruscamp/, + convert.py H0200): field + 10 castles (header: Worldmap_H.map, Crusaders world
  cameras as C_WorldMapDefault(_).cam / C_worldmapUser.cam, C_w_h(01)000245.set, sky cloud02.smfx, Heroes K2TroopAI.txt), text
  table 9040 kept (no Heroes 9040; voice cues are in the text lines, "9040_2000", bank = 9007 = Worldmap_H.xsb/.xwb renamed),
  place names 1801-1830 (Heroes' own place-name ids, system table) -> 8801-8830 appended to UserTextTable9040 (ids 2000-8999 are
  read from the stage's user table, 0x808AA0), 11 briefings H0020..H0190 (tables 10000+N as missions: 9240 -> 19240, 20 -> 10020
  - Heroes loads UserTextTable%04d, so 20 would be Ellen's 0020; set 000015.set (missing in Crusaders too) -> (10)000227.set,
  sky -> cloud10.smf), pub TextTable_Pub_H -> 9307, ending H0200 (+ map/text/voice). 45 new installer entries, no Heroes file
  replaced; installer self-test: all 461 entries rebuilt from crusroot and SHA-checked.
- Exe: lobby "Story: Gerald" (CS_N 9, Continue last); New Game = campaign 7, first stage "H0000" (already a co-op mission);
  if WorldmapField_7.stg is missing the host goes to the title instead (log line).
- KNOWN GAP (all story campaigns, Heroes too): the endings are chained with ACT_LOAD_MISSION (H0170 -> H0200, 0080 -> 0090 ...)
  and ACT_ALL_MISSION_COMPLETE; in a story battle (0xAE1BFE + map id >= 100) the co-op hooks turn them into a plain win, so the
  ending mission / credits do not play yet. To do before anyone reaches a campaign's last mission.
- Not checked in game yet: world-map music (Crusaders cue "World Map 2 V2.wav" through ACT_WORLD_PLAY_BGM), loading picture
  skill07_xx.dds, C_ mode after the ending (chapter 7 -> side 1 = dark map).
