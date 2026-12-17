**REQUIRED TESTS FOR v1.5.1 TEST 57b** (Test 57b players can only play online with other Test 57b players - everyone needs to update)

The official version is **v1.5.01** - use that for normal games. This test build is v1.5.01 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder). Test 40 brought in Keaton's new save fixes, and they are in this build too.

New in v1.5.1 Test 57b (just run the new installer over Test 57 or earlier - nothing to uninstall first):
- Fixed a crash in the single-player campaign when one of the new troops (Javelineers, Sergeant Spearmen, Spellswords, Elf Warriors, Arein High Knights and the others) had a battle report to show - e.g. "Javelineers: ...". The new troops now use their base troop's battle reports (thanks to Admiral Iddy for the crash report).

Tests for Test 57b:
T57b-1. Single-player campaign with new troops in your army: play a full battle - no crash when they fight, take losses or rout, and their reports show.

From Test 57:
- Weapon looks now show in solo games on multiplayer maps (solo Invasion, solo Versus / Missions). In those games your own army lost the gear chosen in the Barracks when the battle started, so troops fought with their default weapons - for example Dwarves given Rupert's hammers fought with normal dwarf gear and without Rupert's moves (thanks to Admiral Iddy for spotting it). Your army now keeps its chosen weapons, shields and looks, as it already did online. Equipment stays cosmetic only.

Tests for Test 57:
T57-1. Solo Invasion (or solo Versus) with Barracks weapon choices: Dwarves with Rupert's hammers or the long axes, Thane's War Hammers, the High Knights' swords, the Sergeants' shields. Do they show in battle, and do the hammer Dwarves use Rupert's moves?
T57-2. The same troops online: still as before?

From Test 56:

New troop - Arein High Knights:
- Elite male elf knights in new Arein armour, fighting with Gerald's own moves: his sword combos, dashes and finishers.
- Human job tree, directly under the Elf Warrior. Needs Melee 18 + Earth 8.
- Based on the Knight, but 16 soldiers (4 x 4), 600 HP each (+30 per level). Faster than Knights, harder hitting, and tougher against melee and arrows. Like all elves they are weak to lightning and resist earth.
- Abilities: Elemental Boost and the blue Tree of Healing.
- Weapons: the new Arein Greatsword (default), or Gerald's Sword and his other three blades - all chosen in the Barracks.
- Three looks in the armour slot: Arein Soldier Armor, Arein Captain Armor and Arein High Elf Armor. Each has a team-coloured cape.

New hero - Thane (human side, after Rupert in the hero list):
- A dwarf lord in gold armour with an open helm. He uses Rupert's full moveset and stats, with Admiral Iddy's dwarf voice lines.
- Y is now a charged jump smash: hold Y to charge (up to about 3 seconds). The longer the charge, the wider the shockwave and the more damage it does.
- Weapons: Thane's War Hammer (silver and gold) or Thane's Black War Hammer, plus Rupert's other hammers and the dwarves' two-handed axes.
- His own troop can be Dwarves, so he can lead an all-dwarf army. A new army led by Thane gets a full army like Rupert's.

New looks (armour slot in the Barracks):
- Dwarves: Battle Harness (great helm, steel chest plate, pauldrons and a lamellar skirt), Slayer (bare-chested with a mohawk and a team-coloured loincloth), and the game's Horned Helm and Winged Helm dwarves.
- Elf Archers and Elf Warriors: Arein Soldier Armor, Arein Captain Armor and Arein High Elf Armor, each with a team-coloured cape (the High Elf look has a robe at the back instead).
- New Barracks pictures and item pictures for all of these, and painted portraits for the dwarf looks and Thane.

Fixes:
- Weapons of the new troops (Sergeant Spearmen's spears and shields, the Dwarves' hammers and axes) shared their model numbers with the game's corpse and far-away models. Dead or distant units could show our weapons, or our weapons could show as corpses. They now have their own numbers; armies saved earlier are converted automatically.

Map Forge: Arein High Knights added to the Foot troops.

Tests for Test 56:
T56-1. Arein High Knights: can an Elf Warrior or Knight change into them? Check the job tree spot, both sword choices and the three armour looks in the Barracks. In battle: do they use Gerald's moves with the sword in hand, does the cape follow them, and do Elemental Boost and the blue Tree of Healing work?
T56-2. Thane: pick him in a match. Hold Y for a short and a full charge - does the jump smash get bigger? Can his own troop be Dwarves? Do both War Hammers and the axes show in the Barracks and in battle? Do his voice lines play?
T56-3. The new looks: equip Battle Harness, Slayer, Horned Helm and Winged Helm on Dwarves, and the three Arein armours on Elf Archers and Elf Warriors. Do they show in battle, with your team colour? Any clipping when they move or fight?
T56-4. Battles with lots of deaths (any troops): do corpses and far-away units look normal now?
T56-5. ONLINE match (everyone on Test 56) with the new troops, looks and Thane: does it stay in sync with no crashes?

From Test 55g (thanks to Admiral Iddy for the test video):
- Elf Rangers now shoot. They held their bows and never fired, because the troop was set up as a human archer troop while its soldiers are elves. They now use the Dark Elf Archers' troop type. Longbows can still change into Elf Rangers.
- Elf Rangers have their own voices: the Dark Elf Archer's acknowledgements, with your side's reporter for battle reports.
- Elf Rangers no longer overlap: they kept the Longbow's spacing, but elves are bigger. They now stand as far apart as Dark Elf Archers. Still 16 soldiers.
- Heavy Maulers are now 16 soldiers in 4 rows of 4 (was 15, which left a gap at the back).
- Javelineers: the javelin now points forward and slightly up from the draw to the release, instead of tipping down into an overhand dagger grip.
- Barracks previews of the new troops are drawn at the right size. They were drawn up to three times too big and spilled over the slots beside them, which made them look as if they were lying down.
- Spellswords: the skill requirement now reads "Any Element" (it showed "e a").
- Orc troops can now learn Ranged, so Sand-Stalkers can be chosen.
- New description pictures for the Heavy Maulers, Sergeant Spearmen, Spellswords, Javelineers and Elf Rangers.
- Campaign: a troop whose soldier look fails to load now shows its default look instead of invisible soldiers.
- Extra logging for two open problems: a campaign that stops on the loading screen with the new troops, and Dwarves with Rupert's weapons. KUF_netlog.txt (next to Heroes.exe) now records which loading step failed, the game's own error messages, and each troop's gear as a battle loads.

Tests for Test 55g:
T55g-1. Elf Rangers: do they shoot (normal attacks and Fire at Will)? Do they use the elf voices? Do they still overlap?
T55g-2. Sand-Stalkers: can an orc leader learn Ranged and pick them? Do they shoot, switch to their axes in melee and back, and use orc voices?
T55g-3. Javelineers: does the throw look right now?
T55g-4. Heavy Maulers: 16 soldiers in even rows of 4?
T55g-5. Barracks / troop screens for the new troops: are the soldiers the right size and standing up? Does the Spellswords' requirement read "Any Element"?
T55g-6. Campaign with the new troops: does the battle load? If it stops on the loading screen, please send KUF_netlog.txt straight afterwards.
T55g-7. ONLINE match with Dwarves carrying Rupert's hammers / Mauler axes: do they show and use those weapons? (They are not expected to in solo matches.) Please send KUF_netlog.txt afterwards.

Older notes (Test 55f and earlier): release_notes_history.md in the repository.
