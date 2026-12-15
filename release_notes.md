**REQUIRED TESTS FOR v1.5.1 TEST 55f** (Test 55f players can only play online with other Test 55f players - everyone needs to update)

The official version is **v1.5.01** - use that for normal games. This test build is v1.5.01 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder). Test 40 brought in Keaton's new save fixes, and they are in this build too.

New in v1.5.1 Test 55f (just run the new installer over Test 55d or earlier - nothing to uninstall first):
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

From Test 54:
- The javelin troop is back: the Javelineers. The game has always had a "Javelineer" soldier that the developers cut before finishing it - an action file and a few javelin animations (raising the javelin over the shoulder, the ready stance, a stab), but no throw, no javelin and no troop. It is now a working human troop:
  - skirmishers: range 3500 (Sand-Stalkers 5000, Archers 7000), hard-hitting throws (30; Archers 20, Longbows 26), faster than Archers (140), but lightly armoured (110% damage from melee, arrows and charges); Archer health;
  - 20 soldiers (5x4); requirements Melee 3 and Ranged 8; on the human promotion tree under the Catapult; Fire at Will;
  - they throw javelins about as tall as themselves, which fly at the enemy like arrows do; when enemies reach them they draw a sword, like Archers, and go back to their javelins afterwards;
  - in the Barracks their weapon list offers spears - both spear looks become javelin looks - and they wear the Archer's armour looks.
- Fix for the Heavy Maulers (Test 53): the hammer look bought in the Barracks was not shown - every Mauler carried the first hammer look. They now carry the look you bought.
- Map Forge: the Javelineers can be picked in the Invasion wave editor (Bows group).

Tests for Test 54:
T54-1. Find the Javelineers on the human promotion tree (under the Catapult) and promote a troop to it. Do the name, icon, description and requirements (Melee 3, Ranged 8) look right?
T54-2. Take Javelineers into battle and let them throw. Does the throw look right? Does the javelin leave the hand at the right moment and fly point-first at the enemy? Do they have a new javelin in hand afterwards?
T54-3. Let enemies reach them. Do they draw a sword and fight, and go back to javelins afterwards? Any soldiers frozen, invisible, stuck in a pose or holding nothing?
T54-4. In the Barracks, buy both spear looks for Javelineers. Do they carry the matching javelin in battle? Try the armour looks too.
T54-5. Fight Javelineers against archers, infantry and cavalry. Do they hit hard up close but go down quickly when caught?
T54-6. Heavy Maulers: buy different hammer looks in the Barracks. Does the troop carry the look you bought in battle?
T54-7. Play Archers, Longbows, Elf Rangers and Sand-Stalkers as normal. Do they still shoot arrows (not javelins) and behave as before?
The Test 53 tests below still apply.

From Test 53:
- New human troop: the Heavy Maulers - hammer unit from Hironeiden, trained by Rupert (thanks Admiral Iddy for the idea). Knights in full plate who fight with Rupert's own moves and a war hammer:
  - they use the moves Rupert uses when the computer controls him (as an ally in Ellen's campaign): his three-blow combo ending in the big smash, his quick flurry, his stance, blocks and taunt. The lunges move them forward like they move Rupert, and the big smash can throw enemy soldiers into the air;
  - their hammer is a little smaller than Rupert's, and their blows reach as far as the hammer does;
  - very strong in melee: attack 25 per soldier (Knights 13, Ogres 30), 800 health per soldier (15 soldiers, the same total health as an Ogre troop), 70% damage taken in melee (like the Ogres);
  - 90% damage from arrows (Knights take 72%), the usual human weakness to lightning, a bit slower than Knights;
  - 15 soldiers (3 lines of 5); requirement Melee 18; on the human promotion tree in the top row, left of the Infantry (above the Spearmen); no spells;
  - weapons: in the Barracks their weapon list offers Rupert's hammers in all five of his hammer looks (no swords), and they wear the full plate armour looks;
  - new ability War Cry (a blue Enrage): costs 400 SP, heals the troop 15% and gives +10% damage for 15 seconds. Using it again while the cry is still going heals but does not make it last longer.
- Fix for the Sand-Stalkers (Test 52): the game's archer code always built archer soldiers as human archers, so the Sand-Stalkers' soldiers were most likely humans instead of orcs. They are orc archers now.
- Behind the scenes, to make room for more new troops in future: the game's icon sheet is twice as big, and new troops get their own soldier slots instead of borrowing unused ones. The unused javelin soldier slot is back as it was, for a later restore.
- Map Forge: the Heavy Maulers can be picked in the Invasion wave editor (Foot group).

Tests for Test 53:
T53-1. Find the Heavy Maulers on the human promotion tree and promote a troop to it. Do the name, hammer icon, description and requirement (Melee 18) look right?
T53-2. Take Heavy Maulers into battle. Does every soldier hold a hammer (never a sword)? Do they look right standing, walking, running, attacking, blocking, getting hit and dying? Any soldiers frozen, invisible or stuck in a pose?
T53-3. Let them fight. Do the hammer blows connect with the enemy (not hitting the air)? How do the lunges look - do the soldiers drift far out of formation?
T53-4. In the Barracks, open the Heavy Maulers' weapon list. Are only hammers offered, and do they show their pictures and names? Buy different hammer looks - does the troop carry that look in battle? Try the full plate armour looks too.
T53-5. Use War Cry in and out of melee. Does the blue icon show (and a grey one when you can't use it)? Does the troop heal and play the war cry? Try using it again straight away - does it still cost SP and heal?
T53-6. Fight Heavy Maulers against Knights, Ogres and archers. Do they feel strong in melee but still worth shooting at?
T53-7. Take Sand-Stalkers into battle again. Are they orcs now (orc bodies and heads, orc looks from the Barracks)?
T53-8. Play your other human troops (Infantry, Knights, Archers, Cavalry...) and heroes as normal. Anything different about how they move or fight?
The Test 52 tests below still apply.

From Test 52:
- New orc troop: the Sand-Stalkers - orc archers of Hexter. Orcs on their own skeleton, using the Longbowman's bow animations, with the Dark Elf bow. A dual troop: tough enough to hold a melee, able to shoot, but weaker archers than the human and Dark Elf ones:
  - same damage taken as the Orc Heavy Infantry, except tougher in melee (80% damage taken) and weak to arrows (115%, Orc Heavy takes 72%) - they should lose a shoot-out with other archers;
  - 25 soldiers (5x5) with Orc Heavy health; arrow attack 17 (Archers 20, Dark Elf Archers 19), range 5000 (Archers 7000, Dark Elf Archers 6000);
  - when enemies close in they swap the bow for an orc axe, like the Orc Sappers do, and pick the bow back up afterwards;
  - requirements Melee 9 and Ranged 10; on the orc promotion tree under the Orc H.Rider; abilities Enrage, Fire Arrow and Fire at Will;
  - they wear the orc looks in the Barracks and take team colours like the other orcs.
- Map Forge: the Sand-Stalkers can be picked in the Invasion wave editor (Bows group).

Tests for Test 52:
T52-1. Find the Sand-Stalkers on the orc promotion tree (under the Orc H.Rider) and promote a troop to it. Do the name, icon, description and requirements (Melee 9, Ranged 10) look right?
T52-2. Take Sand-Stalkers into battle. Do they look right standing, walking, running, drawing and shooting? Do the arrows leave from the bow (not from the ground or above their heads)?
T52-3. Let enemies reach them in melee. Do they swap to the axe and fight, and go back to the bow afterwards? Any soldiers frozen, invisible or stuck in a pose?
T52-4. Get them hit, knocked down and killed. Do those moves and the orc sounds look and sound right?
T52-5. In the Barracks, try the orc looks on Sand-Stalkers. Does the preview picture show, and do they wear the look in battle? With team colours on, do they take their colour?
T52-6. Fight them against human or Dark Elf archers, then against infantry. Do they lose the archer duel but hold up well in melee? Try Enrage, Fire Arrow and Fire at Will.
T52-7. Play your other orc troops (Infantry, Axemen, Heavy, Sappers, Riders) as normal. Anything different about how they move or fight?
The Test 51 tests below still apply.

From Test 51:
- New human troop: the Elf Ranger - elven archers of Arein. Based on the Longbow (same 16 soldiers, health, attack and range) but:
  - tougher against arrows (70% damage taken), earth magic (75%), lightning (normal, Longbows take 120%) and ice (normal, Longbows take 250%);
  - weak up close: 130% damage from melee and 150% from frontal attacks, so a cavalry charge hurts them a lot;
  - requirements Melee 5 and Ranged 20; on the human promotion tree under the Ballista; they get Fire at Will like the other archers.
  They use the Dark Elf archer animations with the Arein elf body, and carry the elven longbow.
- Elf looks in the Barracks: Golden Braid Elf, Leaf Clasp Elf and Antler Crown Elf, for the Elf Ranger and for the Elf Warrior.
- Team colours on the elves: with team colours on, the green cloth of the Elf Ranger and the Elf Warrior now takes the team colour - all 12 lobby colours. Without team colours it stays green. The Arein elves in the campaign keep their own green.
- Map Forge: the Elf Ranger can be picked in the Invasion wave editor (Bows group).

Tests for Test 51:
T51-1. Find the Elf Ranger on the human promotion tree (under the Ballista) and promote a troop to it. Do the name, icon, description and requirements (Melee 5, Ranged 20) look right?
T51-2. Take Elf Rangers into battle. Do they look right while shooting, running, switching to swords, being knocked down and dying? Are any soldiers invisible, or shown as Dark Elves?
T51-3. In the Barracks, try the three elf looks on Elf Rangers and on Elf Warriors. Does the preview picture show, and does the troop wear the look in battle?
T51-4. In a lobby with team colours, play Elf Rangers and Elf Warriors in different colours (including black, white, turquoise, orange, pink and grey). Does the cloth take each colour?
T51-5. Charge Elf Rangers with cavalry, and shoot at them with archers. Do they go down fast to the charge and hold up well against the arrows?
The Test 50d tests (on its release page) still apply.

Notes and tests for Test 50d and earlier are on those test builds' own pages: https://github.com/DJSonnyb/battle-for-bersia-mp/releases

Installing this test build replaces your current version; to go back, run the launcher and install v1.5.01.
