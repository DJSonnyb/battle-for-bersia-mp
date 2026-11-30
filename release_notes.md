**REQUIRED TESTS FOR v1.5.1 TEST 4** (everyone in a game must be on v1.5.1 Test 4)

The official version is **v1.5.01** - use that for normal games. This test build is v1.5.01 plus:

New in v1.5.1 Test 4:
- Extra desync logging for co-op (Morene 2 goes out of sync a few seconds in).

C1. Play Morene 2 in co-op (two players). If it goes OUT OF SYNC, send KUF_netlog.txt from BOTH players straight after the battle.

From Test 3:
- Dwarf voices reworked after Admiral Iddy's feedback: a bit louder, slightly compressed and less bright so they sit with the game's own voices, and "spread out" (open formation) no longer starts late.

From Test 2:
- Games with 3 or more players no longer go out of sync when the connection between two players breaks. Their orders now get through via the other players, and a player who really has gone is dropped at the same moment on every PC.

From Test 1:
- Dwarf troops speak with their own voices (recorded by Admiral Iddy) instead of the Heavy Infantry voices.

N1. Play a game with 3 or more players (Versus or Invasion), ideally including someone whose connection has been dropping out. Does it stay in sync? If the battle pauses for a few seconds and then carries on, that's the fix working - please send everyone's KUF_netlog.txt (look for lines starting "relay:").
N2. Have one player quit or close the game mid-battle. Do the others carry on together without going out of sync?

D1. Make an army with a Dwarf troop and play a battle (any mode). Select the Dwarves and give them orders: move, attack, stop, retreat and the three formations. Do they answer with the new lines?
D2. Fight with them until they report being attacked, take heavy losses, and win a fight. Do those lines play?
D2b. Victory lines: wipe out an enemy troop with the Dwarves and win a battle. Does a Dwarf victory line play? Does a Heavy Infantry troop say its victory line in the same situation?
D3. Do the new voices fit in with the other troops' voices? Too loud, too quiet, or too clean (the game's own voices sound a bit rougher)? Tell us which lines stood out.
D4. Check other troops still sound as before.
If the Dwarves are silent, send KUF_netlog.txt.

Installing this test build replaces your current version; to go back, run the launcher and install v1.5.01.
