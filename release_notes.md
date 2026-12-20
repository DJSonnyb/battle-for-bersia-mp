**REQUIRED TESTS FOR v1.5.1 TEST 64i** (Test 64i players can only play online with other Test 64i players - everyone needs to update)

The official version is **v1.5.01** - use that for normal games. This test build is v1.5.01 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder). Test 40 brought in Keaton's new save fixes, and they are in this build too.

New in v1.5.1 Test 64i (just run the new installer over Test 64h, 64g or 64f - nothing to uninstall first). The Crusaders installer, launcher 1.0.9 and the Map Forge are unchanged:
- **Crash fix - Troop Battle / Hero Battle** (thanks Nokinsu for running the crash-hunt builds): in Tests 64g and 64h the game closed with no crash file the moment Troop Battle or Hero Battle was clicked. Those menus reload the troop tables, and the Scorpion Catapult's description was a few letters longer than the game has room for, which damaged the game's memory. The description is shorter now, and every troop text is now kept within the game's limits.
- Everything else is as in Test 64h (the Scorpion Catapult and everything else from Test 64g is still in).

Tests for Test 64i:
T64i-1. Click Troop Battle and Hero Battle: do the menus open without a crash? Can you host, join and play?
T64i-2. Look at the Scorpion Catapult's description (job change / troop info): does it read properly?
T64i-3. Everything in the Test 64h list below.

From Test 64h:
- **Crash fix - removing walls with a trigger** (thanks Nokinsu for the map and crash files): a trigger that removes a castle wall or gate ("Delete the prop") crashed the game on the next frame, because the game kept drawing the removed piece. Removed walls and gates are now gone for good.
- **The gap left behind can be walked through:** walls and gates block the ground round themselves, and that block stayed after a wall was removed. A removed wall now clears its ground the way a collapsed wall does, and a removed gate the way an open gate does.
- Everything else is as in Test 64g.

Tests for Test 64h:
T64h-1. Play Nokinsu's Wall Maria map (or any map with a trigger that removes walls or gates): when the trigger fires, do the walls disappear with no crash? Can troops walk through the gap?
T64h-2. Maps where walls are knocked down (siege) or gates open and close: anything different from before?
T64h-3. Everything in the Test 64g list below.

From Test 64g:
- **New troop - Scorpion Catapult** (orc side): a giant scorpion with an orc catapult lashed to its back and an orc working the winch.
  - 2 scorpions per troop. It throws the Catapult's boulders from long range (1500 - 10000), bursting over a wide area. The boulders are thrown low so they pass under the scorpion's tail.
  - Up close it fights with the Scorpion's own claws and sting, and it has the Scorpion's movement, sounds and voices.
  - Arrows barely scratch it (25% damage) and it takes half damage in melee, but fire (250%), ice (180%) and explosives (270%) hurt it badly.
  - Abilities: Shock Wave (like the Scorpion) and Fire at Will.
  - Job change: Melee 6, Teamwork 9 and Taming 6. Scorpions can become Scorpion Catapults and back.
  - Its own icon, job picture and Barracks picture (showing both scorpions). Its banners and shields take your team colour.
- **Scorpion's new look:** a smoother, more detailed body and a new, more detailed texture in its usual colours. The Scorpion Catapult has a black-and-gold version.
- **Orc job tree:** the Orc Sapper moves up between the Orc Infantry and the Ghoul, the Scorpion takes the Sapper's old place, and the Scorpion Catapult sits in the Scorpion's old place, between the Scorpion and the Swamp Mammoth.
- **Job tree navigation (all trees):** lines to the newer troops were dead keys - for example Down from the Elf Warriors did nothing, so you had to go round through the elementals to reach the Arein High Knights. Those lines now work both ways, and where there is no line the cursor goes to the nearest job in the direction you press.
- **Spellswords:** Elemental Assault can now be used (it showed an X even with an element learned).
- **Fire at Will** for the Dwarf Battle Tank and the Dwarven Cannoneers.
- **Tank shells:** both shells of a volley now land on the same spot (each picked its own random spot in the enemy troop, so they split apart in flight).
- **Kendal's Templar Plate:** his weapons are back in his hands (they floated away from him or went through him, whatever the weapon combination).
- **Dwarven Cannoneers in the Barracks:** the platform under their preview is back in the right place (it was in the top-left corner).
- **Crash fix - solo Invasion after an online Randomiser game** (thanks CrimsonSpark for the log and crash file): the solo game kept the online game's Randomiser wave copies and crashed when a wave called a troop its map doesn't have. Every battle now starts clean, and a wave that names a missing troop skips it instead of crashing.
- **Randomiser:** now includes all the newer troops - Elf Ranger, Sand-Stalkers, Heavy Maulers, Javelineers, Spellswords, Sergeant Spearmen, Arein High Knights, Dwarf Battle Tank, Dwarven Cannoneers and Scorpion Catapult. Roguelike Hero's reserve troops can be any of them too.
- **Map Forge:** the newer troops (Elf Ranger onwards, including the Scorpion Catapult) can now be added to Invasion waves. They were in the lists but could not be added.
- Everything else is as in Test 64f.

Tests for Test 64g:
T64g-1. Scorpion Catapult in the Barracks: train Scorpions to Melee 6, Teamwork 9 and Taming 6 - can they become Scorpion Catapults, and change back? Do the icon, job picture and Barracks picture (two scorpions) look right?
T64g-2. Scorpion Catapult in battle (solo and online): does it set up (the orc winds the arm back), throw, reload and keep throwing? Do the boulders clear the tail and hit? Does the damage feel right? Does it pack up and move when ordered?
T64g-3. Charge it with infantry: does it fight with claws and sting, with the Scorpion's sounds? Does the tail ever pass through the catapult or the banners?
T64g-4. Shock Wave: do both scorpions turn to the target, stomp, and does the shock wave hit?
T64g-5. Play it in a few team colours: do the banners and shields take your colour?
T64g-6. Normal Scorpions (multiplayer and campaign) in the new look: any odd shading, holes or stretched parts while walking, attacking or dying?
T64g-7. Job trees (human, dark elf, orc): can you reach every job with the arrow keys, and does each press go where you expect? Is the new orc layout right?
T64g-8. Spellswords: can you use Elemental Assault with an element learned? If it still shows an X, please send KUF_netlog.txt.
T64g-9. Tank and Cannoneers: does Fire at Will work? Do the tank's two shells land together?
T64g-10. Kendal in his Templar Plate with each weapon combination: are the weapons in his hands?
T64g-11. Play a solo Invasion straight after an online Randomiser game: no crash? Randomiser games with the newer troops in the waves: anything odd? Please send KUF_netlog.txt.
T64g-12. Map Forge: add some of the newer troops to a wave, export the map and play it.
T64g-13. Everything in the Test 64f list below.

From Test 64f:
- **Tank shells:** the tank now fires the Bomber Wing's cannonball (smoke trail and fiery burst) instead of mortar shells, and both barrels fire on the same arc (before, each shell got its own random angle, so the two flew off differently). Blast size and damage are unchanged.
- **Tank in melee:** heroes' blows no longer turn the tank round or shove it across the field. It still takes the damage. It still turns to face what it is attacking.
- **Elf Rangers in the Barracks / troop screens** now show as Elf Rangers, not as Dark Elf Archers.
- **Leader troop and Paladins:** a leader troop that has been made Paladins can now change back to Infantry, Heavy Infantry or Knights without resetting the troop (the job's skill requirements still apply).
- **Javelineers** no longer have the archers' ability (Fire at Will) - they have no troop abilities.
- **Netlog:** the tank / Cannoneer lines now last the whole battle (they were used up early).
- Everything else is as in Test 64d.

Tests for Test 64f:
T64f-1. Tank: do its shells look like the Bomber Wing's, fly on one arc together and hit the target? Is the damage about right?
T64f-2. Tank in melee: hit it with a hero - does it stay put and not spin round? Does it still fight back?
T64f-3. Cannoneers: do they aim and fire (several volleys)? We have not seen them fire yet - please send KUF_netlog.txt from the game folder after a battle with them, whatever happens.
T64f-4. Open an Elf Ranger troop in the Barracks: do the soldiers in the preview look like Elf Rangers?
T64f-5. Make a leader troop Paladins, then change it back to Knights: is it allowed, and are its level and skills kept?
T64f-6. Javelineers: no abilities listed?
T64f-7. Kendal with his War Hammer: fixed in Test 64g (see T64g-10).
T64f-8. Everything in the Test 64d list below.

From Test 64d:
- **Tank and Dwarven Cannoneers now fire:** they set up, but the game never counted them as "planted" in their firing spot, so every reload and fire order was ignored and they kept setting up over and over (the Cannoneers taking the cannon off their backs again and again). They now plant when set up, reload, aim and fire, and are freed again when they pack up. The real Mortar troop is unchanged.
- Thanks to ArchNeo for the netlog that showed this.
- Everything else is as in Test 64c.

Tests for Test 64d:
T64d-1. Tank: does it face the enemy, fire both shells, reload and fire again? Do the shells hit and do damage?
T64d-2. Cannoneers: do they draw the cannon once, aim, fire, reload and keep firing (no more repeated drawing)?
T64d-3. At close range and in melee: do the tank and the Cannoneers still spin? Do the Cannoneers fight with their axes?
T64d-4. Order them to move while firing: do they pack up and follow?
T64d-5. If anything above goes wrong, please send KUF_netlog.txt from the game folder after the battle.
T64d-6. Everything in the Test 64c list below.

From Test 64c:
- **Dwarven Cannoneers stay on their firing spot:** their draw motion moved each soldier off his firing spot, so they kept walking back and drawing again (the fast "digging" loop). They now stay on the spot. (They still didn't fire - fixed in Test 64d.)
- **Tank and Cannoneers face the enemy:** they used the Mortar's side-on firing stance, so they turned sideways to shoot. They now face their target.
- **Tank turning:** it turned instantly (it had the catapult's turn rate), which looked odd in melee. It now turns at a steady pace.
- **Barracks preview:** the tank shows one tank (not twelve) and the Cannoneers show their 8 soldiers.
- **Kendal's second look (the KUF2 look):** the armour has its shine back (it looked washed out next to his first look), and the side banners and the three streamers on his helmet now swing and flow as he moves, like a tabard, instead of being stuck in place.
- **Tank firing - help wanted:** if the tank still doesn't fire, please send your KUF_netlog.txt after the battle (it is in the game folder). This build writes extra lines about the tank and the Cannoneers to it, which will show what goes wrong.
- **Map Forge - map sizes:** the game only plays maps of 200 x 200, 320 x 320 and 520 x 520, and with Battle for Bersia (Test 40 and later) any size from 640 up to 1000. A 400 x 400 map has no minimap and crashes the game when a trigger removes a prop, so 400 x 400 is gone from New map. A map of an unplayable size now shows a warning when opened, with a "Resize to..." button that adds ground on the north and east edges (as Block, so nobody walks there - paint it open if you want the room) and keeps every prop, troop, area and wave where it was. Then export the map again.
- Everything else is as in Test 64b.

Tests for Test 64c:
T64c-1. Cannoneers: do they deploy, aim and fire at the enemy in front of them, reload, and fire again? Do their shells hit? Do they pack up and move when ordered?
T64c-2. Charge the Cannoneers with infantry: do they fight with their axes only (no cannon in their hands in melee)?
T64c-3. Tank: does it face the enemy and fire? Does it turn at a sensible speed in melee? Does it play the catapult / ballista move sound? If it doesn't fire, send KUF_netlog.txt.
T64c-4. Barracks: does the tank show one tank and the Cannoneers 8 soldiers?
T64c-5. Kendal's KUF2 look: does the armour shine like his first look? Do the side banners and helmet streamers move naturally in battle (running, attacking, standing) without passing through his body?
T64c-6. Kendal's first look: is it exactly as before?
T64c-7. Map Forge: open a map of an odd size (e.g. 400 x 400), use "Resize to 520 x 520", export, and play it: does the minimap show, and do prop-removing triggers work without a crash?
T64c-8. Everything in the Test 64b list below.

From Test 64b:
- **Dwarven Cannoneers, drawing the cannon:** the cannon no longer passes through their back and hood as they swing it off the shoulder - it stays on their back until their hands reach it.
- **Dwarven Cannoneers, packing up:** they now lift the cannon over the shoulder and set it back on their back (before, their hands were empty and the cannon simply appeared on their back).
- Everything else is as in Test 64.

Tests for Test 64b:
T64b-1. Watch a Cannoneers troop deploy and pack up several times (also when ordered to move or charged mid-fire): do they hold the cannon the whole time, with no cannon passing through their bodies?
T64b-2. Everything in the Test 64 list below.

From Test 64:
- **New troop - Dwarven Cannoneers:** dwarves armed with the dwarf officer's hand cannon. A separate job, like the Dwarves (job change needs Melee 8, Gunpowder 10 and Teamwork 6).
  - 8 soldiers (half a Mortar troop), but each shot is a double-strength explosive shell, so the troop's damage over time is about the same as a Mortar's.
  - They fire almost flat, straight at the enemy in front of them, not in a high arc. Their range is short (well below the archers').
  - Gunpowder raises their shell damage; Teamwork makes them reload faster.
  - They carry the cannon slung across their back, draw it to fire, and switch to the dwarves' one-handed axes in close combat - where they are weak.
  - They use Iddy's dwarf voice lines, like the Dwarf troop.
- **Cannon looks for the Cannoneers:** their second equipment page now lists the Dwarven Cannon plus six new looks - Bronze, Black and Gold, Runed, Verdigris, Long Dwarven Cannon and Dwarven Blunderbuss. The chosen look shows both in their hands and on their backs. Cosmetic only.
- Everything else is as in Test 63b.

Tests for Test 64:
T64-1. Make a Dwarven Cannoneers troop and use it in battle (solo and online): do they draw the cannon, fire, reload and pack it away properly? Does every soldier fire?
T64-2. Damage and range: do their shells hit where they aim, and does the damage feel about right next to a Mortar troop? Is the range too short or too long?
T64-3. Charge them with infantry: do they switch to their axes and fight? Do they go back to the cannon afterwards?
T64-4. Level up Teamwork: does the reload get faster?
T64-5. Try each cannon look in the Barracks: does its picture show, and does the same look appear in their hands and on their backs in battle (and for the other players online)?
T64-6. Voices: do the Cannoneers use the dwarf voice lines?
T64-7. Everything in the Test 63b list below.

From Test 63b:
- **Dwarf troop voices louder:** the Dwarves' voice lines were quieter than Thane's. They now play at the same level as Thane's lines.
- Everything else is as in Test 63.

Tests for Test 63b:
T63b-1. Play with a Dwarf troop and Thane together: do the Dwarves' lines (select, move, attack, victory...) now sound about as loud as Thane's?
T63b-2. Everything in the Test 63 list below.

From Test 63:
- **Dwarf Battle Tank fires from both barrels:** each shot now fires two shells, one from each cannon. Each shell does half the damage, so a full volley does the same damage as before, split over two blasts.
- **Dwarf Battle Tank engine sound:** it now rumbles as it moves, with the catapult's movement sound (before, it moved silently).
- **Dwarf Battle Tank destruction:** when it is destroyed it blows apart - an explosion with the catapult's break-up sound and flying scrap, the front-left wheel is blown off, and the hull crashes down onto the broken corner with the barrels drooping. The wreck stays on the field, burning and smoking.
- Everything else is as in Test 62.

Tests for Test 63:
T63-1. Fire the tank at near and far targets: do you see two shells, one from each barrel? Does any shell disappear in mid-air?
T63-2. Does the tank's damage feel about the same as in Test 62?
T63-3. Does the tank make its engine sound while moving, and go quiet when it stops?
T63-4. Destroy a tank: does the wheel fly off and the hull collapse, and does the wreck keep burning? Any slowdown with several burning wrecks on the field?
T63-5. Everything in the Test 62 list below.

From Test 62:
- **Kendal's new look - "Kendal's Templar Plate":** a second armour for Kendal, based on his Kingdom Under Fire II design - full gothic plate with a tall spiked helm, sculpted pauldrons, side banners and crest streamers. Pick it on Kendal's armour page in the Barracks; take it off to go back to his classic look. It is cosmetic only, like the other looks.
  - The front tabard shows your team colour, in all 12 colours.
  - It has its own Barracks picture, portrait and item picture.
- **Two new weapons for Kendal:** "Kendal's Templar Mace" (right-hand weapon page) and "Kendal's Templar Warhammer" (left-hand page), also from his Kingdom Under Fire II design. They are cosmetic only and work with either look.
- Everything else is as in Test 61f.

Tests for Test 62:
T62-1. Equip Kendal's Templar Plate in the Barracks and play a battle (solo and online): does Kendal appear in the new armour, and do the other players see it too? Take it off again: is he back to his classic look?
T62-2. Try his attacks and special skills: any stretched or broken parts, or weapons not in his hands? (Known: the victory / cut-scene moves where he lifts his face plate were made for his classic helmet - with the new armour they look different. That is expected, not a bug.)
T62-3. Play in a few different team colours (including black, white, turquoise, orange, pink and grey): does his tabard show your colour?
T62-4. Equip the Templar Mace and Templar Warhammer: do they show in his hands in battle, with either look?
T62-5. Everything in the Test 61f list below.

From Test 61f:
- **Dwarf Battle Tank no longer spins in place:** it turned at the catapult's very slow speed, and the aiming code kept restarting the turn, so it never faced the target and never fired. It now turns like a foot soldier (about a half-turn per second), the way the Mortar aims.
- **Dwarf Battle Tank's new look:** worn, battle-used armour - darker grime in the seams, rust runs, mud splashed up the lower hull and skirt, scratched and chipped plates, and less of the flat shine that flared white on the panels.
- **Thane, less stunlock** (thanks Beedle and Iddy): he gets back up faster after being knocked down (about 1.7 s to 1.2 s) or knocked into the air (2.5 s to 1.85 s), and his flinch and stagger from ordinary hits are shorter. His attack wind-ups are a little quicker (up to the first blow only - the blows themselves are unchanged).
- **Thane's charged Y slam now jumps:** when you let go of Y he leaps up and comes down with the smash. His normal combo finisher is unchanged.
- **Seamless co-op story: the host's troops keep their own story levels.** Before, the host's hero could be raised to the co-op level and that level was then saved into his campaign army (for example from 10 to 25, then 35). Player 2 already kept his own levels.
- **Invasion reward troops removed again** (online Invasion): the maps' parked support troops are no longer handed to players for kills, and the "Reward earned" messages are gone. With 6 players it made Invasion too easy and filled the screen.
- Everything else is as in Test 61d.

Tests for Test 61f:
T61f-1. Dwarf Battle Tank: give it targets near and far, in front and behind - does it turn to face them and fire, and keep firing as targets move?
T61f-2. Does the tank's new worn look show in battle (all team colours), and does anything look wrong or too dark?
T61f-3. Thane: does he still get stunlocked by groups of enemies? Do the quicker wind-ups and the jumping Y slam look and feel right, and does the slam still hit where he lands?
T61f-4. Seamless co-op story: the host's hero and troops should keep their story levels from mission to mission. Please send the host's KUF_netlog.txt - lines starting "co-op story: the host's own troops keep their story levels" show it working.
T61f-5. Online Invasion (IceStorm, Ruin): no extra troops should join your army from kills, and no "Reward earned" messages.
T61f-6. Everything in the Test 61d, 61c, 61b and 61 lists below.

From Test 61d:
- **The cause of the Randomiser crash, fixed at the source:** the Sand-Stalkers are orcs on the human archers' unit type, and the game could swap them to a human soldier's model data when they changed weapons. An orc body with human animations crashed the game the moment it was knocked back by a big hit (Storm Riders, Wyverns, traps). Sand-Stalkers now always swap to orc equivalents. Test 61c's safety net stays in too.
- Everything else is as in Test 61c.

Tests for Test 61d:
T61d-1. Invasion Randomiser with Sand-Stalkers in your army, against Storm Riders / Wyverns / traps: do they get knocked back and fight on normally - no crash, no frozen or odd poses? Please send KUF_netlog.txt: lines starting "Sand-Stalker model switch" or "animation guard" tell us what happened.
T61d-2. Everything in the Test 61c, 61b and 61 lists below.

From Test 61c:
- **Crash fix: Invasion Randomiser games crashing for everyone at once** (6 players on IceStorm at wave 7, 3 players on Ruin). A unit was told to play a "big hit" animation its body does not have, and the game crashed looking it up. The game now notices this and has the unit stand instead, and writes a line to the log ("animation guard") naming the body involved, so the unit behind it can be found and fixed properly.
- **Crash fix: the tactical map** could crash when the troop it was following was gone.
- Everything else is as in Test 61b.

Tests for Test 61c:
T61c-1. Invasion Randomiser with 3 to 6 players (IceStorm and Ruin), past wave 7, with Storm Riders, Wyverns and traps flying about - any crash? Please send everyone's KUF_netlog.txt even if it does not crash: search it for "animation guard" - those lines tell us which unit needs its animations fixed.
T61c-2. Open the tactical map after one of your troops has been wiped out - any crash?
T61c-3. Everything in the Test 61b and Test 61 lists below.

From Test 61b:
- **Crash fix: the game could crash when leaving a battle** (back to the menus or the Barracks). It came in with Test 60's Worn Battle Harness look, not the tank: the game kept that look's model in a spot it also uses by mistake when it unloads weapon models, so after a few battles it threw the model away while it was still in use. The look has moved to a safe spot, and the game now skips that mistaken unload altogether. Thanks to everyone who sent logs and the crash file.
- **Dwarf Battle Tank in the Barracks:** the tank's own Barracks picture now shows - the Barracks showed a mortar man with a sword and shield instead.
- Everything else is as in Test 61.

Tests for Test 61b:
T61b-1. Play several battles in a row (solo and online, with and without Dwarves in the Worn Battle Harness or Slayer looks), going back to the menus and the Barracks in between - any crash when a battle ends?
T61b-2. Barracks: does the Dwarf Battle Tank show the tank picture? Do the Dwarves' Battle Harness, Slayer, Thane and Worn Battle Harness looks still show in battle and in the Barracks?
T61b-3. Everything in the Test 61 list below.

From Test 61:
- **New troop: Dwarf Battle Tank** (human side) - a sealed, armour-plated dwarven war machine on iron wheels, with twin cannons, a spiked skirt and a flag carrying the winged emblem of the Battaloon and Bomber Wing. It is a single-unit troop that takes a normal troop slot, and is available in multiplayer, custom battles and the single-player job tree.
  - **How to get it:** it is an upgrade of the **Mortar** - Melee 12, Ranged 12 and Gunpowder 15. In the job tree it sits under the Catapult.
  - **Its shot:** the cannons fire nearly straight ahead; the shell drops onto the target and explodes with splash damage over a wider area than the Mortar's.
  - **Its armour:** melee, ranged and charge attacks do no damage to it, and the spikes hurt troops that fight it in melee. But it takes heavy damage from Lightning and extra damage from Explosive attacks (like the Swamp Mammoth).
  - It has its own icon, job picture and Barracks picture, and the Map Forge has it in its troop lists.
- **Job tree layout:** the Elf Ranger now sits next to the Archer (between the Archer and the Sapper), the Javelineers under the Ballista, and the Dwarf Battle Tank under the Catapult. New lines: Infantry - Heavy Maulers, Spearmen - Sergeants, Elf Warriors - Arein High Knights, Longbow - Elf Ranger, and Archer - Elf Ranger - Sapper. The lines only show the way up - a job change still depends on the skill levels, as before.
- Everything else is as in Test 60.

Tests for Test 61:
T61-1. Barracks: train Mortars to Melee 12, Ranged 12 and Gunpowder 15 - can they become a Dwarf Battle Tank? Do its icon, job picture and Barracks picture look right?
T61-2. Battle: does the shot come straight out of the barrels and drop onto the target with an explosion? Does it hit hills or walls before it reaches the target?
T61-3. Movement: do the wheels turn at the right speed for how fast it moves? How do turning, the firing recoil and its death look?
T61-4. Damage: send melee troops and archers at it - does it take no damage, and do the melee troops slowly lose men to the spikes? Then try Lightning magic and Explosive attacks on it - does it go down fast?
T61-5. Single player: does the tank show in the job tree and work in story missions? Is there a soldier or captain walking beside it who shouldn't be there?
T61-6. Job tree: are the new places and lines right, with no lines crossing?
T61-7. ONLINE match (everyone on Test 61) with tanks on both sides: does it stay in sync with no crashes?

From Test 60:
- **Slayer look remade** (Dwarves): a new head with a tall flame mohawk, heavy brow, big nose, pierced ears, bushy brows and moustache, and a long beard of braids with gold beads; a new bare, muscled torso with tanned skin, tattoos and freckles; more detailed hands; the loincloth's back flaps now hang over the leather skirt.
- **Thane: new face** under his helm - new eyes, nose and brow, with a short full beard, moustache and two side braids. His helm and armour are unchanged, apart from a fine grain on the gold plate so it is less clean and shiny.
- **New Dwarves look: Worn Battle Harness** - the Battle Harness with worn, darker metal, tarnished brass and a long dark beard falling over the chest plate. It is a new armour item for Dwarves in the Barracks (thanks to Admiral Iddy for the idea - the Battle Harness looked too clean).
- **Battle Harness and Worn Battle Harness:** smoother gauntlet hands with steel plates.
- **Dwarves with hammers and axes** (plain, Battle Harness, Worn, Slayer): both hands now grip the haft - the axes and hammers no longer go through the body, and the hands are no longer high up on the weapon head (thanks to Admiral Iddy).
- **Sergeant Spearmen:** the short spear now sits in the fist.
- **Sand-Stalkers:** the bow is turned while they stand, walk and run, so it no longer goes through their legs.
- Everything else is as in Test 59.

Tests for Test 60:
T60-1. Dwarves with hammers and axes (plain, Battle Harness, Worn Battle Harness, Slayer) and Thane: are both hands on the haft? Anything going through the body when they stand, walk or fight?
T60-2. Sergeant Spearmen and Sand-Stalkers: is the spear in the fist? Does the bow still go through the legs?
T60-3. Slayer: how does he look in battle and in the Barracks? Any dark or black squares around the hair (mohawk, beard, brows)? With several Slayer troops on screen, does the game slow down?
T60-4. Thane: how does his new face look? Does any of the beard show through his helm?
T60-5. Worn Battle Harness: equip it on Dwarves in the Barracks - does it show in battle, online and solo? Any dark squares around the long beard, and does the beard move with him?
T60-6. ONLINE match (everyone on Test 60) with these looks: does it stay in sync with no crashes?

From Test 59:
- The Crusaders installer was updated in Test 59 - if you haven't run it since then, run it again and pick 1 (or 3) to get the Crusaders campaigns.
- **Co-op Story** (first public test): play a whole campaign with a friend. In a Co-op lobby, the map list now goes on after the co-op missions with "Story:" entries - Ellen, Rupert, Leinhart, Walter, Urukubarr, Morene, Cirith, Gerald, Lucretia, Kendal, Regnier, and Continue.
  - The host picks a hero for a New Game of that campaign, or "Story: Continue" to carry on from one of their own saves. The host runs the campaign as in single player: world map, castles, pub, briefings, saving.
  - Player 2 follows the host's world map (watch only), picks their troops in the briefing, and joins every co-op mission of the campaign with their own story army. That army starts as a copy of their multiplayer army, then levels up on its own and is kept on their PC (Documents\KUF2 Heroes\CoopStoryArmy.sav).
  - Player 2's pub offers troops from their own side when their hero is from the other side of the war.
  - A campaign mission that isn't a co-op mission is played by the host alone.
  - Not yet: the campaign endings - finishing a campaign's last mission counts as a normal win for now.
- **Crusaders campaigns in Co-op Story** (Gerald, Lucretia, Kendal, Regnier): the Crusaders installer now also adds each campaign's world map, castles, place names, briefings, pub text, world-map and briefing voices, and the four ending missions (plus Regnier's world-map mission X3008). All of it is taken from your own Crusaders install, like the missions. **Both players need the new Crusaders installer** for these.
- **Solo Invasion: your allied armies fight.** In an Invasion played alone, the copies of your army in the other player slots used to stand still all battle. They now attack the waves the way the waves' own troops fight (thanks to Admiral Iddy for testing it). Online games are unchanged.
- Everything else is as in Test 58i.

Tests for Test 59:
T59-1. Normal games (Versus, Co-op, Invasion and the other modes) online and solo: anything different from Test 58i?
T59-2. Co-op Story with a Heroes hero (e.g. Story: Ellen): New Game, the host's world map on player 2's screen, briefing, the first few missions together. Then save, leave, and try Story: Continue.
T59-3. Co-op Story with each Crusaders campaign (both players run the new Crusaders installer first): Story: Gerald / Lucretia / Kendal / Regnier - does the world map load with its place names, castles, pub and voices? Do the briefings and the first missions work?
T59-4. Solo Invasion with different troop types in your army: do your allied copies attack the waves? Any that still stand still?

From Test 58i:
- Thane: Frontal now really shows in his Learn list. Test 58h added it, but the game only shows a troop the non-magic skills its current job uses, and none of Thane's troop jobs on the way to the Dwarves uses Frontal. Holy and Frontal are still either / or.

Tests for Test 58i:
T58i-1. Thane: is Frontal in his Learn list? Learn it, then change his troop to Dwarves.

From Test 58h:
- Arein High Knights: the armour you pick in the Barracks (Soldier / Captain / High Elf) now shows - they always came out in the blue Soldier armour, online and solo.
- Look items now count on either armour page - the troop's or its officer's (troop page first). Battle Harness / Slayer Dwarves and the Elf Warriors' looks put on the officer page did nothing before.
- Thane: Frontal (and Holy) added to his Learn list (Frontal still hidden by the game - fixed in Test 58i).

Tests for Test 58h:
T58h-1. High Knights in each Arein armour, Dwarves in Battle Harness / Slayer, Elf Warriors in their new armour - online and solo: right look?

From Test 58g:
- Barracks (custom / multiplayer armies): changing a troop's job, or resetting it with X, now takes ALL its equipment off - nothing equipped, plain look. In battle a troop with nothing equipped uses its job's own equipment. Equip a look item afterwards if you want a different look. A hero's own weapons stay on when the hero's troop changes job (before, they were swapped for the job's defaults).
- New troops (Dwarves, Elf Warriors, etc.) with nothing equipped stay that way - their default items are no longer put back on.

Tests for Test 58g:
T58g-1. Barracks: give a troop a weapon / shield / look item, then change its job - is everything taken off? Same with X (reset to level 1)?
T58g-2. Change the job of a hero's own troop (e.g. Thane Holy -> Frontal, Dwarves): does the hero keep his weapons?
T58g-3. Troops with nothing equipped in battle (online and solo): normal weapons and looks?
T58g-4. Everything from Test 58f below (looks in solo games).

From Test 58f:
- Second go at the new looks in solo games (Test 58d's fix didn't take): solo now takes each troop's look from the right army - 58d could pick up a troop with the same number from one of your other armies. If the looks still don't show, KUF_netlog.txt now also says which army it used and the look each troop has in the Barracks.

Tests for Test 58f:
T58f-1. SOLO Invasion or solo Versus with Dwarves in the Slayer or Battle Harness look and Elf Warriors in their new armour: do the looks show? If not, please send KUF_netlog.txt (in the game folder, next to Heroes.exe).
T58f-2. The same army online: still as before?

From Test 58d:
- First fix for the new looks in solo games (solo took your army from a copy saved before the chosen look was applied) - it didn't take, see Test 58f. Thanks to ArchNeo for the logs.

From Test 58c:
- KUF_netlog.txt lists your own army's troops in every battle with the look each one is given (logging only).

From Test 58b:
- Thane: his name now shows in the Barracks troop list too (it still said "Text Not Found" there in Test 58).
- Thane can now learn Frontal so his troop can become Dwarves. Holy and Frontal are still either / or: if he already knows one, the game tells you which to delete first.
- Changing a troop's job in the Barracks now really resets its equipment to the new troop's defaults, in custom battles and solo too (Test 58's fix only worked once an online battle had started). Gear from the old job no longer stays on - e.g. High Knights carrying a shield in the off hand.
- Elf Warriors in the new light-elf and Arein armour looks now have Barracks previews.
- Barracks previews of all the new troops and looks are redrawn from a camera looking down on them, as the game's own pictures are - feet on the ground and facing forward, no longer leaning back. The Arein High Knights' previews are a little smaller.

Tests for Test 58b:
T58b-1. Barracks: does Thane's name show in the troop list? Can he learn Frontal (after deleting Holy) and lead Dwarves?
T58b-2. Barracks: change a troop's job (e.g. a troop with a shield into High Knights) - is the old gear gone? Try it in a custom battle army and a multiplayer army.
T58b-3. Barracks previews: do the new troops (Sergeants, Javelineers, Maulers, Spellswords, Sand-Stalkers, Elf Rangers, Elf Warriors, Dwarves, Thane, High Knights) look grounded and the right size next to the game's own troops? Do the Elf Warriors' new looks show? Do the Elf Rangers' Arein looks show?
T58b-4. SOLO battle (solo Invasion or solo Versus) with Dwarves in the Battle Harness look and Elf Warriors in Arein armour: do the looks show? Whether they do or not, please send KUF_netlog.txt (in the game folder, next to Heroes.exe) straight after that battle.

From Test 58:
Thanks to Admiral Iddy for the test video behind most of these:

Thane:
- His name now shows in battle and in the Barracks list (it said "Infantry" / "Text Not Found"), and the army picker shows his own portrait.
- His own voice: new recorded lines for selecting him, orders, formations and victory, like the other heroes (he used the dwarf troop's lines before).
- Skills: Holy and Frontal are now either / or. Learn Holy to lead Paladins, or Frontal to lead Dwarves - his own troop can be Dwarves again (they need Frontal).
- His war hammers look grittier, closer to Rupert's.
- Less hammer clipping: Thane and the Dwarves holding hammers or axes (including the Battle Harness and Slayer looks) now hold their weapon further forward, so the haft no longer runs through their body.

Arein High Knights:
- Their own voice lines (they borrowed the human Knights' before).
- Two of their special combo moves had the greatsword passing through their own head and body - the sword hand is now turned so the blade clears them. A third special move had them mime a bow shot with an arrow in hand; it is now one of Gerald's sword combos.

Dwarves:
- New ability War Cry: the troop roars a battle cry (the dwarf victory cheer), heals 15% of its HP and deals 10% more damage for 15 seconds. Using it again while the cry lasts heals but does not lengthen it. Gives Thane's Dwarves healing and a damage boost in place of magic.

Elf Rangers:
- 16 soldiers (8 x 2) instead of 25 - they were far too strong.
- Magic is now Fire, Lightning, Ice and Earth only (no Holy or Curse). A troop that knows Holy must delete the Holy skill before it can change into Elf Rangers - the game tells you so.

Other fixes:
- Changing a troop's job in the multiplayer Barracks now resets its equipment to the new troop's defaults, so no gear from the old job is carried over.
- Elf Warriors' Arein armour looks now show in solo battles.
- Barracks previews of all the new troops and looks are redrawn at the game's own camera angle, centred and upright (they looked like they were lying back).
- Sand-Stalkers' heads no longer tilt sideways.

Crusaders installer (BattleForBersiaMP_Crusaders_Installer.bat) and launcher 1.0.9:
- The installer now has two separate parts: the Crusaders co-op missions (with the Crusaders music), and the Crusaders voices. Install either or both, and remove either on its own - so you can keep the missions and still have the original Heroes voices.
- The voices part now covers Kendal, Regnier and Lucretia as well as Gerald: their troop orders (select, move, attack, formations) use their Crusaders voices.
- Launcher 1.0.9: More menu > "Use Crusaders voices for Gerald, Kendal, Regnier, Lucretia" and "Remove Crusaders voices (back to the Heroes voices)", next to the missions options. Running the installer by hand asks 1 (missions), 2 (voices) or 3 (both).
- Already installed the Crusaders missions before? Nothing changes - Gerald keeps his Crusaders voice until you remove the voices.

Tests for Test 58:
T58-1. Thane: does his name show in battle and in the Barracks, and his portrait in the army picker? Do his new voice lines play when you select and order him? Learn Holy, then Frontal (only one at a time) - can his troop become Dwarves with Frontal?
T58-2. Thane and hammer / axe Dwarves (plain, Battle Harness, Slayer): any hammer or haft still going through the body when they stand, walk or fight?
T58-3. Arein High Knights: do their new voice lines play (select, orders, under attack, victory)? Watch them fight for a while - any sword through the head or body, or an arrow in hand?
T58-4. Dwarves: use War Cry - do they cheer, heal and hit harder for 15 seconds?
T58-5. Elf Rangers: 16 soldiers? Only Fire, Lightning, Ice and Earth to learn? Try changing a Longbow troop that knows Holy into Elf Rangers - are you told to delete Holy first?
T58-6. Multiplayer Barracks: change a troop's job - is its equipment reset to the new troop's defaults? Do the previews look upright and centred?
T58-7. Solo battle with Elf Warriors in Arein armour - does the armour show?
T58-8. Crusaders installer / launcher 1.0.9: install the missions only, then the voices only, then remove the voices - do Gerald, Kendal, Regnier and Lucretia switch between their Crusaders and Heroes voices, and do the missions stay?
T58-9. ONLINE match (everyone on Test 58) with Thane, High Knights, Dwarves and Elf Rangers: does it stay in sync with no crashes?

From Test 57b:
- Fixed a crash in the single-player campaign when one of the new troops (Javelineers, Sergeant Spearmen, Spellswords, Elf Warriors, Arein High Knights and the others) had a battle report to show - e.g. "Javelineers: ...". The new troops now use their base troop's battle reports (thanks to Admiral Iddy for the crash report).

Tests for Test 57b:
T57b-1. Single-player campaign with new troops in your army: play a full battle - no crash when they fight, take losses or rout, and their reports show.
