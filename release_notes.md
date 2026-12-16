**REQUIRED TESTS FOR v1.5.1 TEST 55g** (Test 55g players can only play online with other Test 55g players - everyone needs to update)

The official version is **v1.5.01** - use that for normal games. This test build is v1.5.01 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder). Test 40 brought in Keaton's new save fixes, and they are in this build too.

New in v1.5.1 Test 55g (just run the new installer over Test 55f or earlier - nothing to uninstall first). Thanks to Admiral Iddy for the test video:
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

From Test 55f:
- Test 55f is Test 55e under a new name: the launcher took any installer ending in "e_Install.bat" for the Encablossa edition, so it never offered Test 55e. Nothing else changed.
- Launcher 1.0.8: "Check for updates" could crash the launcher when a release had very long notes (Iddy's launcher crash). The news panel now shows the latest notes and a "Read more on GitHub" link for the rest. The launcher offers the update itself.
- Crash fix: Test 55d could crash as soon as the game started (Iddy's crash). The game has room for 72 troop types and the Dwarves with Rupert's weapons were the 73rd, so they spilled over into other game data. The game now makes room for extra troop types. A second, similar overflow in battle loading (a list with room for only 69 unit characters) was also fixed - it could cause random crashes when loading a battle with the new troops.

Tests for Test 55f:
T55f-1. Start the game (especially if 55d crashed for you on launch). Does it reach the menu?
T55f-2. Play a battle with the new troops (Dwarves with Rupert's hammers / Mauler axes, Sergeant Spearmen, Spellswords, Heavy Maulers). Does it load and play without crashing?
The Test 55d, 55b and 55 tests below still apply.

From Test 55d:
- Installer fix: the Test 55 and 55b installers stopped with "Data\FX\HealingTreeB.fxb is not the Steam version ... no original backup was found" and changed nothing, so nobody could update. That file is new in Test 55 (the blue Tree of Healing); the installer now adds new files properly.
- Barracks and troop screens now show the soldiers of the new troops. Until now only the troop's leader was shown for the Javelineers, Sand-Stalkers, Heavy Maulers, Spellswords and Sergeant Spearmen, because the game had no soldier formation for them. Each now shows its own soldiers in the armour look you picked, holding their own weapons (javelins, hammers, short spears and big shields, bows, twin swords). Elf Rangers show their light-elf looks with bows. Dwarves carrying Rupert's weapons show the dwarves' formation.
- Also contains the Test 55b Ogre crash fix below (55b itself could not be installed).

Tests for Test 55d:
T55d-1. Run the installer over your current version. Does it finish without the HealingTreeB.fxb message?
T55d-2. Open the troop screen / Barracks for Javelineers, Sand-Stalkers, Heavy Maulers, Spellswords, Sergeant Spearmen and Elf Rangers. Are the soldiers shown (not just the leader), in the right look and size, with the right weapons? Do the troop portraits still look right?
T55d-3. Check other troops' screens (Infantry, Archers, Dark Elf Archers, Dwarves, Ogres). Do they look as before?
The Test 55b and 55 tests below still apply.

From Test 55b:
- Crash fix: the game crashed whenever a troop of Ogre soldiers was built - for example Invasion waves or maps with Ogre troops (Swipes' two crashes today). This was in Tests 51 to 55. Ogre troops load normally again, each soldier still in one of the three Ogre colours.

Tests for Test 55b:
T55b-1. Play Invasion on Nokinsu's map (and any map with Ogre troops, yours or the enemy's). Does it load and play without crashing? Do the Ogres still come in their different colours?
The Test 55 tests below still apply.

From Test 55:
- New human troop: the Sergeant Spearmen - shield and short-spear infantry of Hironeiden (thanks Admiral Iddy for the idea):
  - they hit lighter than swordsmen (melee 8, Infantry 10) but last much longer: 85% damage taken in melee, 60% from arrows and only 40% from the front (Infantry 100 / 80 / 100); 400 health per soldier, speed 115;
  - bonus against big targets: x1.5 melee damage against cavalry and cavalry archers, flyers, scorpions, the Battaloon, mammoths, the big Encablossa, elementals and Ogres - and their set spears stop charging cavalry from shrugging them off (normally foot soldiers barely hurt running or charging cavalry);
  - no formation - they fight like normal infantry;
  - three attacks: an overhand thrust from above the shoulder, an underhand thrust from the hip (hits twice and pushes back) and a slash;
  - 25 soldiers (5x5); requirements Melee 8 and Frontal 5; top left of the human promotion tree;
  - short spears about as tall as the soldier, and big shields: two great round shields, a kite shield, five hero shields (lion, steel, jewelled, crested heater, heater) and Walter's four paladin shields, all scaled up. Infantry and Heavy Infantry armour looks.
- New dark elf troop: the Spellswords - dark elves with Lucretia's moves (the ones she uses when the computer controls her) and her two swords:
  - very fast (speed 160) with quick dual-sword combos, but lighter blows than Dark Fighters;
  - better resistance to fire, ice, lightning, holy and curse (75% damage taken, Dark Fighters 90%) and earth (200%, Dark Fighters 250%);
  - new ability Elemental Assault: a stronger Elemental Boost (+75% instead of +50%) using the troop's best element; they also keep Tree of Healing, and computer-controlled Spellswords use Elemental Assault where Dark Elf troops would use Elemental Boost;
  - 20 soldiers (5x4); requirements Melee 12 plus 5 in any element (fire, lightning, ice, earth or curse); on the dark elf promotion tree under the Dark Elf Guard;
  - they can wear all the Dark Fighter and Dark Knight armour looks.
- Elf Rangers: their abilities are now Elemental Boost, Tree of Healing and Fire at Will (a mirror of the Dark Elf Archers), and their Tree of Healing glows blue instead of red. The Dark Elves' tree is still red.
- Heavy Maulers (thanks Admiral Iddy): besides Rupert's hammers, their Barracks weapon list now offers axes too - the Knight's two-handed axe and two long-handled dwarven axes (single and double blade), scaled up to hammer size. They work like a halberd unit.
- Dwarves: their Barracks weapon list now also offers Rupert's five hammers and the three Mauler axes (sized for a dwarf). A Dwarf troop carrying one of these uses Rupert's moves - combo, heavy smash, flurry, leap - holding the weapon in the left hand like Rupert. With their own dwarf axes they fight as before. Stats are unchanged.
- Map Forge: the Spellswords and the Sergeant Spearmen can be picked in the Invasion wave editor (Foot group).

Tests for Test 55:
T55-1. Find the Sergeant Spearmen (top left of the human tree) and the Spellswords (dark elf tree, under the Dark Elf Guard) and promote a troop to each. Do the names, icons, pictures, descriptions and requirements look right? Does the Spellsword requirement accept any element at 5?
T55-2. Take Sergeant Spearmen into battle. Do the three attacks look right? Does the spear ever go through the shield? Any soldiers frozen, invisible, stuck in a pose or holding nothing?
T55-3. Fight Sergeant Spearmen against cavalry (charging and standing), scorpions, Ogres and infantry. Do they beat cavalry and big targets but lose to swordsmen in a straight fight?
T55-4. In the Barracks, buy the different shields and spears for Sergeant Spearmen. Do they show their pictures and names, and does the troop carry the one you bought?
T55-5. Take Spellswords into battle. Do Lucretia's moves look right on them (no janky jumps or dashes)? Use Elemental Assault and Tree of Healing. Do computer-controlled Spellswords use Elemental Assault?
T55-6. Elf Rangers: use Elemental Boost and Tree of Healing. Is their tree blue? Is the Dark Elf Archers' tree still red?
T55-7. Heavy Maulers: buy each of the three axes. Do they show their pictures and names, and does the troop carry the axe you bought?
T55-8. Dwarves: buy one of Rupert's hammers or a Mauler axe for a Dwarf troop. In battle do they use Rupert's moves with the weapon in the left hand? Do their combos finish and the leap work? Then swap back to a dwarf axe - do they fight as normal dwarves again?
T55-9. Play your other troops and heroes as normal (Infantry, Knights, Dark Fighters, Dwarves without the new weapons, Lucretia, Rupert). Anything different?
The Test 54 tests below still apply.

Older test notes (Test 54 and earlier) are on the earlier test releases.
