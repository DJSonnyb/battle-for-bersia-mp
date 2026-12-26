**REQUIRED TESTS FOR v1.6.1 TEST 39** (Test 39 players can only play online with other Test 39 players - everyone needs to update)

The official version is **v1.6** - use that for normal games. This test build is v1.6 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder).

New in v1.6.1 Test 39 (just run the new installer over Test 38, any older test or v1.6 - nothing to uninstall first). A small one: items in the seamless story, and a new launcher (1.3.0) that makes testing and reporting much easier. The Map Forge and the Crusaders installer are unchanged:

**Which file do I need?**
- **You have Test 34 to 38: BattleForBersiaMP_v1.6.2-test39_Update.bat (66 MB).** It only holds what is new.
- Anything older: BattleForBersiaMP_v1.6.2-test39_Install.bat (612 MB), once.
- The launcher picks the right one for you (1.0.11 or later).

**Launcher 1.3.0**
- **What to test**: the first page shows the few things that matter in this test. Press Works or Problem when you have tried one.
- **Report**: one button makes one file with everything needed (the netlogs of your last five game starts, settings, versions, your PC, the newest crash dump) and copies it. Go to Discord, press Ctrl+V, done. Nothing is sent by itself.
- Something went wrong in a multiplayer game? Then every player of that game please sends one.

**Fixed**
- **Items in the seamless co-op story**: HP, attack, critical and element bonuses of your items did nothing there. They now work as in the campaign, for both players. Versus, Invasion and the normal co-op missions stay as they are: equipment is only for looks there.

**Logs**
- Starting the game again no longer wipes the log of the game before. The last four are kept beside it (KUF_netlog_1.txt to KUF_netlog_4.txt).

Tests for Test 39:
T39-1. Seamless story with an item that adds HP or attack: is the bonus there in the battle, for the host and for player 2?
T39-2. Launcher: press "Something went wrong? Send a report", make one and paste it into Discord with Ctrl+V. Does it arrive as a file?
T39-3. Everything in the Test 38 list below.

Test 38 changes:

**Which file do I need?**
- **You have Test 34, 35, 36 or 37: BattleForBersiaMP_v1.6.2-test38_Update.bat (66 MB).** It only holds what is new.
- Anything older: BattleForBersiaMP_v1.6.2-test38_Install.bat (612 MB), once.
- The launcher picks the right one for you (1.0.11 or later).

**Fixed**
- **Hard freeze for both players with the Unicorn Knights, Unicorn Archers and Raptor Riders** (Beedle): it came when a rider got up after being knocked down.
- **Out of sync in Leinhart 1** and other co-op missions with Urukubarr (Beedle).
- **Walter 1 in co-op** (Swipez, Vichy): the mission could end before the last villagers came out, and some lines played right at the start that do not belong there.
- **Conversations that ran into each other** in story and Crusaders missions: lines were cut off or skipped. In online battles a conversation is now finished before the next one starts.
- **Half a second of delay on every order** in story missions started from a New Game. It now uses the real connection time, like every other battle.
- **Vibration, music volume and other options that came back after every mission** (Vichy).

**Seamless story: fairer levels**
- Player 2's troops fought far above their real level, because their equipment was counted twice (a level 24 hero fought as 47). They now fight at their own level, and at most one level above the host's.
- Enemies follow the host's real level when he is still low. Ellen 1 for example: host 3, player 2 4, orcs 6 (they were 3, 6 and 8).
- Player 2 keeps the levels and EXP in his own story army. The limit only counts in the battle.

**DirectX 12**
- The game no longer runs ahead of the graphics card, which should take away the extra delay some of you felt compared to DirectX 9. This one needs your feedback.

Tests for Test 38:
T38-1. Unicorn Knights, Unicorn Archers or Raptor Riders: let them be knocked down often (charges, explosions, big creatures). Any freeze?
T38-2. Leinhart 1 in co-op story, to the end. Any "out of sync" message? If so, please send the netlogs of both players.
T38-3. Walter 1 in co-op, to the end. Do the conversations fit, one after the other? Does the mission wait for all three groups of fleeing villagers?
T38-4. One of Gerald's Crusaders missions in co-op: are lines still cut off, or does a mission still end too early? Please note which mission and send the netlogs.
T38-5. New Game, Ellen 1 in co-op: do orders react faster than in Test 37? Are the levels about right, too easy or too hard? Then the same with a story you are already further into.
T38-6. The same mission once with DirectX 9 and once with DirectX 12. Does DirectX 12 still feel slower? Did the frame rate change? Please send both netlogs.
T38-7. Switch vibration off and change the music volume, play a co-op mission, look again. Then close the game, start it and look once more. If they are back after a restart, please send the netlog.
T38-8. Everything in the Test 37, Test 36 and Test 35 lists below.

Test 37 changes:

**Which file do I need?**
- **You have Test 34, 35 or 36: BattleForBersiaMP_v1.6.2-test37_Update.bat (66 MB).** It only holds what is new.
- Anything older: BattleForBersiaMP_v1.6.2-test37_Install.bat (612 MB), once.
- The launcher picks the right one for you (1.0.11 or later).

**Five new troops**
- **Storm Lords** (human, after the Storm Riders): the elite of the storm riders, a support troop like them. Needs Melee 15, Frontal 12, Riding 15. Four looks.
- **Dark Warblades** (dark elf, after the Dark Elf Guard): 12 heavy swordsmen with great swords. Needs Melee 14, Frontal 8. Two looks and five swords.
- **Vellond Javelins** (dark elf, under the Dark Elf Archers): 20 javelin throwers who also fight with the javelin up close. Needs Melee 6, Ranged 8. Six looks.
- **Ice Enchanters** (human tree, light elves): 12 casters who throw ice shards that can freeze soldiers for a moment. Needs Melee 3, Ice 15. Three looks.
- **Storm Enchanters** (human tree, light elves): 12 casters whose lightning strikes at once and can jump to a second troop nearby. Needs Melee 3, Lightning 15. Three looks.
- About the enchanters: how much their magic hurts depends on how weak the target is to ice or lightning, not on its armour against arrows. They are strong at a distance and weak in melee. If they are caught, some of them bring the staff down for a small Frost Nova or Storm Call. The symbol over a troop that is casting is a small staff instead of the bow.
- To make room, the Unicorn Archers moved to the right on the human job tree.

**Balance**
- **Elf Rangers do less damage**: a little less normally, about a fifth less with Elemental Boost in single player and about a third less with it in online battles.

**Looks**
- Archers and Longbowmen: the arrow now lies over the bow hand instead of going through the knuckles.
- Cinematic look: the other curses and Silence are redrawn too (violet smoke instead of black shapes).
- Barracks: the second looks of the Unicorn Knights (Gilded Lancer Mail) and Unicorn Archers (Huntress Leathers) were missing from the shop. They are there now.

**Joining games**
- **Launcher: "Join"** next to an open public game. It starts the game and takes you to that lobby. Both of you need the same version.
- **Title menu**: shows who is hosting a public game, with map, mode and players.

Tests for Test 37:
T37-1. Update from Test 34, 35 or 36 with the small file or the launcher. Did it finish without problems?
T37-2. Get each of the five new troops in the Barracks and take them into a battle. Do the looks, team colours, weapons and voices fit? Screenshots help.
T37-3. Ice and Storm Enchanters: watch a volley close up. Does the magic build up on the staff and leave from its gem? Does the shard or lightning land where the target is? Any drop in frame rate with several of these troops?
T37-4. Let the enchanters get caught in melee. Do the bursts look right, and are the troops too strong or too weak?
T37-5. Vellond Javelins: throw at foot soldiers, riders and something in the air, then fight up close.
T37-6. Elf Rangers against the troops they used to wipe out, with and without Elemental Boost. About right now?
T37-7. Launcher: press Join on somebody's open game. Do you arrive in the lobby with your army?
T37-8. Play one longer online battle with the new troops on both sides. Any "out of sync" message? If so, please send the netlogs of everyone.
T37-9. Everything in the Test 36, Test 35 and Test 34 lists below.

Test 36 changes:

**Which file do I need?**
- **You have Test 35 or Test 34: BattleForBersiaMP_v1.6.2-test36_Update.bat (11 MB).** It now only holds what is new.
- Anything older: BattleForBersiaMP_v1.6.2-test36_Install.bat (575 MB), once.
- The launcher picks the right one for you (1.0.11 or later).

**Players online**
- **In the game**: the title menu shows how many players are online and how many are in battle, in a lobby, in the Barracks or playing solo.
- **Join Game** also lists battles in progress, in grey below the open games. You can't join those.
- **In the launcher**: the window is wider and shows the players, the open games and the battles in progress, with map, mode, weather and how long the battle has been going. Press Refresh for the latest list.
- Private games show no map or mode.
- **You can hide yourself**: launcher > Settings > "Show me in Players online".
- Only players with Test 36 or later are listed. Open lobbies of older versions still show as games in the launcher.
- While the launcher asks for the list, Steam shows you in the game for a few seconds. That is normal.

Repair in the launcher now always downloads the full installer and puts every file back.

Tests for Test 36:
T36-1. Update from Test 35 or Test 34 with the small file or the launcher. Did it finish without problems?
T36-2. Look at the title menu with friends online. Is the number right, and is the text easy to read at your screen size? A screenshot helps.
T36-3. While a battle is running, open Join Game on another PC. Is the battle listed in grey, and gone (or open again) after it has ended?
T36-4. Host a private game. Does it show without map and mode?
T36-5. Open the launcher. Does the list appear, and does it match what everyone is doing? Does LAUNCH GAME still work right after opening it?
T36-6. Turn "Show me in Players online" off and restart the game. Are you gone from the lists of the others?
T36-7. Everything in the Test 35, Test 34 and Test 33 lists below.

Test 35 changes:

**Which file do I need?**
- **You have Test 34: BattleForBersiaMP_v1.6.2-test35_Update.bat (185 MB).** The large pictures of Test 34 have not changed.
- You don't have Test 34: BattleForBersiaMP_v1.6.2-test35_Install.bat (575 MB), once.
- The launcher picks the right one for you (1.0.11 or later).

**Spells redrawn (Cinematic look)**
- **Lightning**: thin branching bolts with a blue glow, for the chain lightning and the big strike from the sky.
- **Ice**: clear broken pieces of ice and frosted ice spears.
- **Blizzard**: a whirl of single snowflakes instead of a grey cloud.
- **Meteor**: glowing rock with cracks, and finer flames.
- **Vine**: roots of old bark with moss and a few leaves.
- **Curse spells**: violet smoke instead of a black blot.

**Extra Blood (Cinematic look)**
- Hits throw drops, leave marks on the ground that spread and dry, and splash soldiers and their weapons.
- **You can turn it off**: "Extra Blood" on the Multiplayer Options page, or in the launcher under Settings. Off means the game's own blood, as in Test 34.
- It is your own choice and does not affect anyone else in the battle.

All of this only changes the picture. Damage, ranges and timing are the same as before.

Tests for Test 35:
T35-1. Update from Test 34 with the small file or the launcher. Did it finish without problems?
T35-2. Turn on Cinematic (F8) and cast the big spells: Blizzard, Lightning, Meteor, Vine and the curses. Does each one look right from start to end? A short video helps.
T35-3. Fight a long battle with Extra Blood on. Does it look right, can you still tell the team colours apart, and is your frame rate as good as before?
T35-4. Turn Extra Blood off on the Multiplayer Options page, then on again in the launcher. Does the game follow both?
T35-5. Fight on snow and in rain with Extra Blood on. Do the marks look right?
T35-6. DirectX 12: play a battle with lots of spells and Extra Blood on. Does it stay stable? Please send your netlog either way.
T35-7. Everything in the Test 34, Test 33 and Test 32 lists below.

Test 34 changes:

**Which file do I need?**
- **BattleForBersiaMP_v1.6.2-test34_Install.bat (567 MB): everyone needs this one the first time.** It is large because it holds all the new pictures.
- BattleForBersiaMP_v1.6.2-test34_Update.bat (178 MB): only for PCs that already have the Test 34 pictures. From the next test on, this small file is all you need. If you run it too early it says so and changes nothing.
- The launcher picks the right one for you (launcher 1.0.11; older launchers always take the large one).

**The whole Cinematic look has been finished (press F8 in a battle until it says Cinematic)**
- **Water**: rivers and lakes flow, mirror the banks, soldiers and sky, show their bed where they are shallow, and get rings in the rain.
- **Ground**: sharp grass, soil, sand, cobbles and snow close to the camera, with no more hard squares.
- **Grass**: real blades that move in the wind and bend under soldiers.
- **Trees, reeds and bushes**: new ones, of the same kind and size, swaying in the wind.
- **Sky**: moving clouds in the colours of each battlefield.
- **Walls, cliffs, ruins, camps and castles**: finer stone with real depth.
- **Soldiers, heroes and mounts**: rounder shapes, real eyes (Gerald and others had none), finer faces, hair, skin and muscles, and armour and weapons that shine like metal. All 12 team colours still work.
- **Effects**: softer smoke and dust, better flames and spells, and blood that stays red.
- **Battle display, menus, portraits, cards, world map and story book**: all sharper.
- It only changes the picture. Fights, sight and hits are the same, and players with and without it can play together.
- With F8 on any other setting the game looks as it did before.
- It asks more of your graphics card than Test 33 did. If your frame rate drops, use Natural or Dark Fantasy, or turn it off. It still needs Anti-Aliasing turned off on the Graphics page.

**New lobby settings (Create Game page)**
- **Weather** and **Time of Day** are now chosen by the host, and everyone sees them in the lobby. Only what suits the map is offered: no rain on a snow map, only mist in the desert. They show in the Cinematic look. In solo games F7 and F6 still change them.
- **Draw Distance** is also set by the host for everyone, from 100% to 300%. In solo games your own setting on the Multiplayer Options page counts.
- **A higher draw distance now really shows more**: land, trees and bushes further away. Before, online battles always used 100%.
- The lobby shows whether the host runs DirectX 9 or 12, and marks players who use the other one.

Fixes:
- **DirectX 12: a crash during battles with spells and other effects** should be fixed. If you went back to DirectX 9 because of it, please try 12 again.
- Heroes keep the weapon and armour they were wearing after a visit to the Barracks (Cirith's went back to a sabre and scaled mail).
- If the game freezes in a battle, the netlog now writes down where it got stuck. We are still looking for the freeze with raptor riders, so please send that file if it happens.
- The installer needs much less memory, and checks everything before it changes your game. A damaged download changes nothing.

Thanks to Swipes and CrimsonSpark for the crash reports and logs.

Tests for Test 34:
T34-1. Install it with the large file or the launcher. Did it finish without problems, and how long did it take?
T34-2. Turn on Cinematic (F8) and play on a few maps, one with a river. Does everything look right, and is your frame rate still good? Please tell us your graphics card.
T34-3. Move the camera close to your hero and troops. Do any faces, hair, armour or weapons look wrong? A screenshot helps.
T34-4. Look at the menus, portraits, unit cards and battle display with Cinematic on. Is anything blurred, cut off or in the wrong place?
T34-5. Host a game with Weather, Time of Day and Draw Distance set. Does everyone see the same settings in the lobby and in the battle?
T34-6. Play online at 200% or 300% draw distance. Can you see further, and does the battle stay in sync?
T34-7. DirectX 12: play a few battles with lots of spells. Does it stay stable? Please send your netlog either way.
T34-8. Raptor riders: play a battle with them. If the game freezes, wait ten seconds before closing it, then send your netlog.
T34-9. Take a hero to the Barracks, change something, and play a battle. Does he or she still have the right weapon?
T34-10. Everything in the Test 33, Test 32 and Test 31 lists below.

Test 33 changes:

New look: Cinematic (press F8 in a battle)
- F8 now goes through four settings: off, Natural, Dark Fantasy and the new **Cinematic**. It is off until you turn it on.
- Cinematic gives soldiers, trees and buildings real shadows, and adds haze, sun rays, shine on metal and calmer colours.
- **F7 changes the weather**: as the battlefield is, Rain, Storm, Snow or Mist. The ground gets wet with puddles, or turns white.
- **F6 changes the time of day**: as the battlefield is, Evening or Night.
- **Fire, explosions and magic now light up the ground and soldiers around them.**
- Weather and time of day only work with Cinematic. They only change the picture: sight, fire and all the rules stay the same, and each player chooses their own.
- **You do not need DirectX 12.** All of these looks work on DirectX 9, which is the normal setting.
- Cinematic needs Anti-Aliasing turned off on the Graphics page (it smooths the edges itself) and a graphics card with shader model 3. If your PC cannot show it, F8 tells you so.
- It asks more of your graphics card. If your frame rate drops, use Natural or Dark Fantasy, or turn it off.

Co-op Story:
- **Player 2's officers now join the battle.** Officers set as sidekicks in the Barracks were left at home before.
- **Men hired in the Pub can lead troops straight away.** A man hired just before a mission could be left behind.
- The heroes' officers have health to match their hero's level, for both players.

DirectX 12 (optional, off unless you turn it on in the Graphics page):
- Fire, smoke, blood and spells no longer flicker or vanish early.
- It should use less memory while a battle loads, which may be why it sometimes crashed. Please try it and tell us.

Other:
- The netlog now shows how much memory the game has left, to help with crash reports.

Thanks to Beedle for the co-op story report and logs.

Tests for Test 33:
T33-1. Press F8 until it says Cinematic. Does it look right on different maps, and is your frame rate still good? Please tell us your graphics card.
T33-2. With Cinematic on, try every weather (F7) and time of day (F6). Can you still see your troops well enough at night?
T33-3. Fire, explosions and spells: do they light up the ground around them, and is it too strong or too weak?
T33-4. Co-op Story, player 2: set two officers as sidekicks in the Barracks. Are both with your hero in the next battle, and do their attacks work?
T33-5. Co-op Story, player 2: hire someone in the Pub, put his troop on a briefing slot and start the mission. Does he fight?
T33-6. Turn on DirectX 12 in the Graphics page, restart, and play a few battles. Do effects look right, and does it stay stable? Please send your netlog either way.
T33-7. Online with one player using Cinematic and one without: does the battle stay in sync?
T33-8. Everything in the Test 32, Test 31 and Test 30 lists below.

Test 32 changes:

New mounted troops:
- **Raptor Riders** (dark elf tree, under the Dark Elf Cavalry; needs Melee 10, Frontal 6, Riding 8). Their charge is lighter than the cavalry's, but they are much stronger once in the melee. The armoured raptor is a second look in the Barracks.
- **Unicorn Knights** (human tree, under the Heavy Cavalry; needs Melee 10, Frontal 10, Riding 10). Fast light elf lancers with a very strong charge. Arrows hurt them.
- **Unicorn Archers** (under the Unicorn Knights; needs Ranged 12, Riding 10). They shoot from the saddle at full gallop and lower their lances when caught in melee.
- The **Storm Rider** has moved on the human tree, next to the Bomber Wing.

New voices:
- **Own voice lines** for Elf Warriors, Dark Elf Guards, Sand-Stalkers, Heavy Maulers, Javelineers, Spellswords, Sergeant Spearmen, Dwarf Battle Tank, Dark Royal Knights, Raptor Riders, Unicorn Knights and Unicorn Archers. They no longer call themselves Knights or Infantry.
- **Glenn and Isabella** have their own lines for orders. Their combat grunts and shouts are still Gerald's and Lucretia's.
- Sand-Stalkers, Javelineers, Unicorn Archers and the Battle Tank now talk about the target area instead of a formation.

Isabella:
- **Her Y slam is now an area attack**: lightning falls from the sky and hits every enemy around her. It still costs 140 SP.
- **Ice Spear is easier to do**: B, Y, X now works as well as B, A, Y, X. B, Y is still Chilling Ice.

Dwarf Battle Tank:
- It can no longer be pushed around by troops. Lightning and explosives now do the heavy damage they were meant to, and it should have an engine sound when it drives.

Menus:
- **Twelve saved armies** instead of six.
- The Barracks pictures of the Battle Tank, Scorpion Catapult and Broodmother are no longer cut off.
- "Any Element" in the skill requirements shows the right name and icon.

New in Map Forge:
- **Hidden areas**: paint up to eight areas where troops cannot be seen from outside. They show again when an enemy comes close, or when they shoot or cast. The computer cannot see them either. You can also fill them in from the forest cover.
- The new troops can be placed on maps. Maps that use them, or hidden areas, need Test 32 to play.
- The **Undo and Redo buttons** now work (before, only Ctrl+Z and Ctrl+Y did).

Thanks to Keaton for the map file details, and to everyone who reported these.

Tests for Test 32:
T32-1. Raptor Riders, Unicorn Knights and Unicorn Archers: can you pick them on the job tree, do they look right in the Barracks, and do they ride, charge, fight and fall properly in battle?
T32-2. Unicorn Archers: do they shoot while moving, and use the lance when enemies reach them?
T32-3. The new voices: do they play when you select, move and attack, and are they as loud as the other troops?
T32-4. Shooting troops: do the wider and narrower buttons play the target area lines?
T32-5. Isabella: does the Y slam hit everyone around her, and can you see it clearly? Does B, Y, X do the Ice Spear?
T32-6. Battle Tank: does it hold its ground, do lightning and bombs hurt it, and can you hear it drive? If it is silent, please send your netlog.
T32-7. Save an army in slots 7 to 12, restart the game and load it again. Are your old six armies still there?
T32-8. Map Forge: paint a hidden area, export the map and play it. Are troops inside hidden until you get close or they attack?
T32-9. Online with two or more players: does a battle with the new troops stay in sync?
T32-10. Everything in the Test 31, Test 30 and Test 29 lists below.

Test 31 changes:
- **Crash fixed**: the game could crash when Dark Elf Archers or Elf Rangers were fighting hand to hand and their troop was told to shoot. It could happen in the campaign, solo and online, in Tests 27 to 30.
- **Dead soldiers stay dead**: dead Dwarves could still be hit by arrows, traps and blades, and played their death again each time. Their bodies also set off traps. The same could happen to Elf Warriors, Dark Elf Guards, Liches, Ogres, Encablossa and Arein High Knights when they were thrown, burnt or killed while moving.
- Dwarven Cannoneers can no longer be hit again while they fall, and a Dwarf Battle Tank that is blowing up no longer starts over when it is hit.

Thanks to Iddy for the crash report. Nothing else has changed since Test 30.

Tests for Test 31:
T31-1. Let Dark Elf Archers and Elf Rangers get caught in melee while they still have enemies to shoot at: does the battle carry on without a crash?
T31-2. Walter in Rupert's campaign mission where you rescue Snowstone: can you finish it now?
T31-3. Kill Dwarves with arrows, traps and a hero's attacks: do they fall once and stay down?
T31-4. Traps next to dead Dwarves: do they stay set until a living enemy walks in?
T31-5. The same with Ogres, Liches, Elf Warriors, Dark Elf Guards and Arein High Knights.
T31-6. Everything in the Test 30 and Test 29 lists below.

Test 30 changes:
- **Whole minimap on custom maps**: map makers can now turn the minimap's fog of war off. In Map Forge, tick **Show the whole minimap** (right side, under Sky and light) and export the map again. Every enemy on the field then shows on the minimap for all players. Traps and mines stay hidden, and troops that have not arrived yet do not show.
- It can also be switched during a battle with a trigger: **Minimap fog of war on or off**.
- Only custom maps can do this. The game's own maps, Invasion on Ruin and IceStorm, and co-op story are the same as before.

Thanks to CrimsonSpark for the idea. Nothing else has changed since Test 29.

Tests for Test 30:
T30-1. Tick "Show the whole minimap" on a custom map, export it and play it: is the dark fog gone, and do all enemies on the field show from the start?
T30-2. The same online: does every player see it, including one who got the map from the host?
T30-3. Can you pick an enemy on the minimap that is far away and send a troop to attack it?
T30-4. A custom map without the tick, and one of the game's own maps: is the fog there as usual?
T30-5. If you use triggers: does "Minimap fog of war on or off" switch it during the battle?
T30-6. Everything in the Test 29 list below.

Test 29 changes:
- **Enhanced Graphics (off by default)**: press **F8** in a battle to switch between off, **Natural** and **Dark Fantasy**. It adds soft shadows where things meet, smoother edges, glow and richer colours. It only changes what your own PC draws, so players with it on and off can play together. It is remembered for next time.
- **Houses rebuilt**: all seven houses (cottage, large house, Kallishire, Hironeiden, Esse, Ecclesia, orc hut) have new walls, roofs, doors, windows and chimneys, without the repeating textures.
- **Walls and towers fixed**: the Hironeiden and Esse corner walls join their towers, the lone Hironeiden and Esse towers no longer have a piece of wall stuck to them, the large wooden corner wall faces the right way, and the ends of the wall pieces are closed.
- **No more flickering props**: siege tower, archery range, supplies, wagon, battering ram, windmill, chapel and lookout tower had surfaces lying on each other.
- **Lobby colours**: the brown square was a little out of line, and the squares of the new team colours had a thicker frame than the others.
- **Regnier**: the portrait for his Demon Plate look is now the Kingdom Under Fire 2 artwork.
- Maps you have already made keep working: every prop has the same number, place and size as before.

New in Map Forge (download Bersia_Map_Forge.html again):
- **Check paths**: a new tool that shows where troops can walk: green is fine, purple is cut off, yellow is too close to Block. Click a start and a goal to test a route. It also lists troops, areas and tombstones nobody can reach. Tick "Where troops can walk" under Layers to keep the colours on while you work.
- **Size guides**: in the Prop tool, choose "Size guides" for a soldier, a foot troop, archers, cavalry, siege engines or a mammoth at true size. Green means they fit, red means they stand on Block. They are never part of the exported map.
- **Set height** now gives the ground the exact height at the first click. Shift-click takes a height from the map.
- **Prop search** finds words anywhere in the name and looks through all prop types at once.
- The prop lists stay where they are when you click a prop.

Thanks to Nokinsu for the whole prop list and the map editor ideas.

Tests for Test 29:
T29-1. Enhanced Graphics: press F8 in a battle and try both looks, on bright, dark and snow maps. Does anything look wrong, and how much does your frame rate drop? Please say which graphics card you have, and whether you use DX12 or any graphics wrapper.
T29-2. Houses, walls and towers: place them on a map and walk round them in the game. Are there any gaps, holes or flickering left?
T29-3. The other props from the list above: does anything still flicker, near or far away?
T29-4. Map Forge, Check paths: do the troops in the game walk where the editor says they can? If not, please send the map.
T29-5. Map Forge, size guides: do they match the size of the troops in the game?
T29-6. Map Forge, Set height, prop search and prop lists: do they work as you expect?
T29-7. Lobby: are all the team colour squares in line?
T29-8. Everything in the Test 28 list below.

Test 28 changes:
- **New hero portraits**: Glenn, Isabella and B.Regnier have new portraits that fill the frame and face right like the other heroes. Glenn's and B.Regnier's come from the Kingdom Under Fire 2 artwork. Thanks to Swipez for the idea. Nothing else has changed since Test 27.

Tests for Test 28:
T28-1. Hero selection: do the portraits of Glenn, Isabella and B.Regnier sit well in the frame and face right?
T28-2. Do the same portraits look right in the lobby, the army screens and in battle?
T28-3. Everything in the Test 27 list below.

Test 27 changes:
- **Freeze on loading fixed**: a battle could freeze on the loading screen when Sergeant Spearmen carried the Crested Heater Shield. That shield and the others like it now load properly. Thanks to Iddy for the log.
- **Longbowmen - English longbow**: a plain yew longbow a little taller than the man, with horn tips and a leather grip. Looks only: damage, range and speed are the same, and Archers keep their short bow. Thanks to Iddy for the idea.
- **Bowstrings move**: the strings of the Archers, Longbowmen and Sand-Stalkers now pull back with the arrow instead of staying stiff.
- **Javelineers**: Fire at Will is back, and they have a new ability, **Piercing Throw** - they form one line and throw flat and hard, hitting every enemy troop in front of them. It only reaches half as far as the archers' Direct Arrow and costs 400 SP.
- **Dwarf Battle Tank toned down**: it now fires one shot about every 5.5 seconds (it was about every 2.5), and each shot does around a third or less of the damage it did. The army screen still shows the old, higher attack number.
- **Sand-Stalkers - new animations**: they stand, walk and run like proper orcs, and have new moves for fetching, drawing, aiming and shooting.
- **Isabella cleaned up**: proper walk and run, she no longer throws her staff out when she is hit and recovers from hits a little faster, and her lightning, ice and weapon trails show better.

Tests for Test 27:
T27-1. Sergeant Spearmen: take them into battle with each shield, above all the Crested Heater Shield, solo and online. Does the battle load every time?
T27-2. Longbowmen: does the longbow show, bend and sit right in the hand? Do Archers still have the short bow? Can other players see it too?
T27-3. Archers, Longbowmen and Sand-Stalkers: does the string pull back with the arrow and spring back after the shot?
T27-4. Javelineers: does the ability menu (d-pad) open? Turn Fire at Will on and off. Use Piercing Throw near and far, solo and online. Is it too strong or too weak?
T27-5. Dwarf Battle Tank: does it fire about every 5 to 6 seconds? Is it still too strong, about right, or too weak now?
T27-6. Sand-Stalkers: watch them stand, march, run and shoot (high and level). Does anything still look off or go through the body?
T27-7. Isabella: walk, run, fight and get hit, in and out of battle. Do her moves and effects look right?
T27-8. Missing arrows: if you see a troop fire fewer arrows than it should, say which troop and send your log from that battle. The log now counts them.
T27-9. Everything in the Test 26 list below.

Test 26 changes (thanks to Shadow for the Kingdom Under Fire 2 model, animations and weapons used below):
- **New hero - B.Regnier**: Regnier as he is in Kingdom Under Fire 2, with his own body, his own moves and combos and a hood in your team colour. His stats, skills, army and voice are the same as the present Regnier, who is still there and unchanged. His power-up is the head-back roar from Heroes.
- **Six greatswords for B.Regnier**: Berserker's Greatsword, Demonclaw, Emberfang, Wyrmjaw, Kingsbane and Nightthorn. They only change how he looks.
- **60 fps in battle (experimental, off by default)**: press **F11** in a battle to turn it on, again to also show the frame rate, and again to turn it off. It is remembered for next time. It only changes what your own PC draws, so players with it on and off can play together. If your PC cannot keep up it drops back to 30 by itself. Sparks, weapon trails, health bars and the rest of the screen display still move at 30.
- **Sergeant Spearmen cleaned up**: they carry the spear upright on the march and level past the shield when they fight (it pointed backwards when they advanced). New overhand thrust, new shield shove and stab, and new blocks. The spear no longer goes through the shield when they stand, move, attack or block.
- **Javelineers cleaned up**: the javelin now sits in the hand (it floated just outside it). New throw with a proper wind-up, reaching over the shoulder for the next javelin, and new blocks and carrying.
- **Heavy Maulers cleaned up**: they carry the hammer on the shoulder when standing and marching. Their attacks are the same.
- Damage, reach and attack speed of all three troops are the same as before. Thanks to Iddy for asking for these.
- **Regnier's Demon Plate - team colours fixed**: red and brown both looked like the orange player. They are now properly red and brown.

Tests for Test 26:
T26-1. B.Regnier: pick him in the hero picker and play him solo and online. Do all his combos, his special and his power-up work? Does the sword sit right in his hands and stay out of the ground? Is he too strong or too weak next to the present Regnier?
T26-2. B.Regnier's six swords and his team colours: do other players see the same sword and the right colour?
T26-3. 60 fps, solo: press F11 in a battle. Is it smoother? Does anything flicker, jump, double up or run at the wrong speed? Please say what graphics card you have and what frame rate it shows.
T26-4. 60 fps, online: play a full match with it on for some players and off for others. Any lag, desync or crash? If something goes wrong, press F11 to turn it off and send your logs.
T26-5. Sergeant Spearmen, Javelineers and Heavy Maulers: watch them stand, march, run and fight in a full troop. Does anything still look off? Do the javelins leave the hand properly?
T26-6. Old saves: load an army that already had Regnier or any of these three troops. Is everything still there?
T26-7. Everything in the Test 25 list below.

Test 25 changes (**Map Forge updated** for Dark Royal Knights - download it again if you have not):
- **New troop - Dark Royal Knights** (D. Royal Knight): the next step up from the D.Knight on the job tree (Melee 15). Fast sword-and-shield Dark Elf infantry with their own moves, 4 x 4. They raise their crescent shield to block. Three extra looks: Royal Captain Plate, Black Crown Regalia and Jackal Guard Scale.
- **Elf Rangers reworked**: new bodies, a new longbow whose string really pulls back with the arrow on it, and new sword moves for close up. They no longer block with an empty arm. Four new looks: Ranger Leathers, Plumed Archer Garb, Frozen Veil Garb and Thunderbolt Plate. Their old looks are still there, now with the new bow. Damage, range and stats are the same.
- **Arein High Knights - three new looks**: Warden, Warden Veteran and Warden Captain Armor.
- **Arein High Knights - new face**: a proper elf head, ears and neck in the three Arein armours, and their greatsword now looks like steel.
- **Capes calmed down**: the capes of the Arein High Knights, Elf Warriors and Elf Rangers no longer whip about or flip over their heads. The robe on the Arein High Elf armour now hangs from the waist.

Tests for Test 25:
T25-1. Dark Royal Knights: can you get them from the D.Knight in the Barracks and take them into a battle, solo and online? Do the sword and shield sit right in their hands, and do they raise the shield to block?
T25-2. Elf Rangers: does the bow show, does the string pull back, and does the arrow leave the bow properly? Do they swap to the sword up close and back to the bow again?
T25-3. Try all the new looks (Dark Royal Knights, Elf Rangers, Wardens) in different team colours, including online. Is anything white, black, stretched or in the wrong team colour? Do other players see the same look?
T25-4. Arein armours: do the capes move naturally on High Knights, Elf Warriors and Elf Rangers when they run, attack, get hit and die?
T25-5. Old saves: load an army that already had Elf Rangers or High Knights. Are they still there, with the right looks and items?
T25-6. Big battles with several of the new troops: does the game still run smoothly?
T25-7. Everything in the Test 24 list below.

Test 24 changes:
- **Isabella - her ice now shows**: her Ice Spear (when she lands from her leap) was invisible but still hit everyone around her, so it looked like her attacks had huge hit boxes. The ice is now drawn, along with the opening burst of her Chilling Ice and the glow of her lightning. Damage and reach are the same. Thanks to Beedle for the report.
- **Dwarf Battle Tank - wheels**: the back wheels no longer poke through the hull, driving or in melee.
- **Dwarf Battle Tank - flag**: it now waves in the breeze, streams back when the tank drives, snaps when it fires and hangs limp on the wreck.
- **Dwarf Battle Tank - movement sound**: the tank was silent when it moved; it now has the Catapult's rolling sound.

Tests for Test 24:
T24-1. Isabella: do her leap landing, her aerial combo and her special. Do you see the ice and the lightning each time? Does what gets hit now match what you see?
T24-2. Dwarf Battle Tank: do you hear it when it moves, and does the sound stop when it stops? Is it too loud or too quiet next to other troops?
T24-3. Dwarf Battle Tank: watch it from behind when it drives, turns, fights up close and gets destroyed. Any wheel coming through the hull? Does the flag wave, and is it in your team colour?
T24-4. Everything in the Test 23 list below (co-op "Unknown" battles, the twelve new props, Map Forge previews).

Test 23 changes (**Map Forge updated 22 Dec** - download it again if you have not):
- **Co-op story - "Unknown" battles fixed**: when the host went into one of the "Unknown" battles on the campaign map, player 2 stayed behind on the map. Now both players go into the same battle, against the same enemies, in all seven Heroes campaigns. Thanks to Beedle for the logs.
- **Twelve new map props**, for maps made with Map Forge:
  - Village: windmill, chapel, haystacks, wooden fence
  - War camp: lookout tower, siege tower, covered battering ram, supply wagon, army supplies, archery range
  - Orc and wild: orc war totem, giant beast bones
  - They are scenery: solid, they cannot be broken, and nothing on them moves or attacks.
- **Map Forge - prop previews fixed**: with Game look on, the Battle for Bersia props (walls, towers, houses, spikes, boulders...) showed as simple shapes instead of their models. Thanks to Nokinsu for the report. To get them: install Test 23, open the new Map Forge and pick your Heroes Data folder once more. If a folder has no models for them, Map Forge now tells you.

Tests for Test 23:
T23-1. Co-op story, "Unknown" battles: go into a few of them on the campaign map. Do both players load into the same battle, see the same enemies and get back to the map together afterwards?
T23-2. After an "Unknown" battle, play the next normal story mission in co-op. Does it start and finish normally for both players?
T23-3. New props: put some on a map in Map Forge and play it. Do all twelve show with their proper textures (not white or black), sit on the ground and block troops? Does the game still run smoothly near them?
T23-4. Map Forge: after picking the Data folder again, do all the Battle for Bersia props show their models in the 3D view, and still do the next time you open it?
T23-5. Everything in the Test 22 list below.

Test 22 changes:
- **Scorpion Catapults - real catapult shots**: they now throw the game's own catapult boulder, with its dust trail. You see it loaded into the cup, thrown and replaced on the reload. Before, the shot was invisible with mortar smoke.
- **Scorpion Catapults - longer arm**: the throwing arm is twice as long, and the tail lifts out of its way while they are set up. New Barracks and job pictures to match.
- **Scorpion Catapults - toned down**: the blast now gets weaker the further you are from the middle of it (it did full damage right to the edge), and they fire about a third fewer shots. Damage at the centre and the size of the blast are the same.
- **Dwarf looks reworked**: the Slayer, Thane, Battle Harness and Worn Battle Harness looks have new beards and hair, armour plates and skirts with real thickness that move with the body, and tidier shoulders. The Slayer also has a new chest and tattoo.
- **Glenn - pistol grip**: his left hand now holds the pistol properly, with his fingers round the grip, for all ten pistols.
- **Isabella - pictures**: her Barracks picture and her portrait were missing; both now show.

Tests for Test 22:
T22-1. Scorpion Catapults: set up, fire and reload. Do you see the boulder in the cup, in the air and landing, with a dust trail? Does it look right for the other players online too?
T22-2. Scorpion Catapult balance: do the damage and firing speed feel fair now against a strong hero (Iddy's level 40 Regnier lasted 8-10 seconds before)? When a boulder bounces, does it hurt anyone a second time?
T22-3. Dwarf looks: put on each of the four and fight with an axe, a hammer and two-handed weapons. Anything stretched, floating or poking through?
T22-4. Glenn: does the pistol sit right in his hand when he stands, runs, shoots and spins, with different pistols on?
T22-5. Isabella: do her Barracks picture and portrait show in the Barracks and in army selection?
T22-6. Everything in the Test 21 list below.

Test 21 changes:
- **Scorpion Catapults - crash fixed**: any battle with a Scorpion Catapult troop in it crashed as it started, solo or online, in Tests 14 to 20. Thanks to Iddy for the crash file.
- **Scorpion Catapults - formation**: the two scorpions now stand side by side from the moment the battle starts.

Tests for Test 21:
T21-1. Take Scorpion Catapults into a battle, solo and online. Does it start and play through normally?
T21-2. Do the two scorpions stand side by side, and do they throw, use Shock Wave and fight up close properly?
T21-3. Everything in the Test 20 list below (Glenn and Isabella).

Test 20 changes:
- **Glenn and Isabella - animation tidy-up**: same moves, speeds and buttons, but cleaner.
  - Their feet no longer sink into the floor when they attack, get hit, get knocked down or get up.
  - Each swing in a combo now finishes before the next one starts.
  - Hits land on their real swings and shots only - some used to land while they were winding up or recovering.
- **Isabella - knocked into the air**: she no longer pops several metres up when she is knocked up; she goes up about as high as Lucretia, lands and gets up.
- **Damage**: with the extra hits gone, some of their combos do less than in Test 19 (Glenn's X2 and X4, most of Isabella's combos; Isabella's slash and rising cut does a little more). Nothing does less than Gerald's or Lucretia's version of the same attack. Glenn's X1 does the same damage, but its first hit lands about half a second later, on his first cut.

Tests for Test 20:
T20-1. Glenn and Isabella (solo and online): play through their combos. Do the hits land when the weapon does, and do they still carry them forward smoothly?
T20-2. Let an enemy hit them, stagger them, knock them into the air and knock them out. Do they stay on the ground properly, with no popping up or sinking in?
T20-3. Does their damage feel right next to the other heroes - too weak, too strong or about right? Does Glenn's X1 feel too slow to hit?
T20-4. Everything in the Test 19 list below (armies of 8 on custom maps).

Test 19 changes:
- **Armies of 8 on custom maps**: on custom maps (the "Custom:" maps made with Map Forge), each player brings their hero plus up to 7 troops of any kind - 8 units in all. Your Battle Order troops come first, then the rest of your army in army order. The Battle Order screen is unchanged.
- **Start spots**: if a custom map has fewer than 8 start spots for a player, the game adds the missing ones beside that player's last spot - so existing custom maps get the full 8 too.
- **Map Forge (21 Dec)**: each human player now shows "N of 8 start spots", with **+ start spot** and **- start spot** buttons, so you can place all 8 yourself.
- Invasion's own maps and the game's built-in maps are unchanged (hero + 3 troops + 1 support).

Tests for Test 19:
T19-1. Play a custom map online with a big army (more than 4 troops besides your hero): do you get your hero + up to 7 troops, Battle Order troops first? Do they all start on the map and take orders normally?
T19-2. The troop list and tactics controls with 8 units: can you select and command every troop? Anything cut off or wrong?
T19-3. Map Forge: add start spots for a player, export the map and play it - does each troop start on the spot you placed? On an older custom map with fewer spots, do the extra troops start beside the player's others?
T19-4. A built-in map and a normal Invasion map: still hero + 3 + 1 support, as before?
T19-5. Everything in the Test 18 list below (Glenn).

Test 18 changes:
- **Glenn - his full Gunslinger moveset**: every attack is now one of his complete Kingdom Under Fire 2 combos, played whole at his own speed, with his own footwork carrying him forward - no more cut-short combos.
  - **X combo**: X1 lunge, cuts and thrust; X2 rising cuts into overhead slashes; X3 Dual Shot (two pistol shots); X4 Low Slash finisher (leap, low slide, rising cut). Each extra X press adds his next strike.
  - **Strong attacks**: Weakness Stab (a lunging thrust), then a pistol shot; also a leaping attack that plants the blade, a Forward Slash charge, a spin and shot, and Stormy Blade (whirling cuts).
  - **Special - Aimed Shot**: he raises his pistol, steadies his aim and fires three shots.
  - Every pistol shot fires with the bang, muzzle flash and blast and hits enemies a few metres ahead; his sword hits land on his real strikes, with the same total damage as before.
  - His walking, running, hit reactions, block and knock-downs are unchanged.

Tests for Test 18:
T18-1. Glenn (solo and online): play through his X combo, pressing X again each time - does each press add his next strike, and do the combos carry him forward smoothly with no sudden jumps?
T18-2. His pistol moves (X3 Dual Shot, the strong follow-up, the spin and shot, the Aimed Shot special): does every shot fire with the flash, bang and blast, and hit enemies ahead of him? Is the pistol held and aimed properly?
T18-3. His strong attacks, leap, charge and Stormy Blade: do the hits land when his sword does, and does the damage feel right compared with Test 17?
T18-4. Everything in the Test 17 list below (Isabella).

Test 17 changes:
- **New hero - Isabella, the Dark Elf Spellsword**: a new hero for the Dark Elf side, with her own model, moves and combos from Kingdom Under Fire 2. She fights with a curved sword in one hand and a spell rod in the other, and moves with her own footwork - lunges, leaping strikes, an aerial attack and a forward dash. Her battle stats, army and class are Lucretia's (HP, defence, speed), and she can learn Fire, Lightning and Ice spells. Some of her combos end in a spell: Electric Shock, Ice Spear, Chilling Ice or Lightning Bolt.
- **Isabella's looks**: her default outfit is black leather with red trim lines - in battle the trim lines take your team colour (all 12 lobby colours). A second look, **Isabella's Steel Plate**, is in the Barracks: the same outfit in polished steel plate, with the shoulder plates in your team colour. Equipment is cosmetic in multiplayer, as for the other heroes.

Tests for Test 17:
T17-1. Isabella (solo and online): pick her, and play through her combos, leaps, aerial attack and dash. Do her moves carry her forward smoothly, with no sudden jumps, and does she hold the sword and rod properly?
T17-2. Do her combos hit enemies where her blade lands, and do the spell finishers (Electric Shock, Ice Spear, Chilling Ice, Lightning Bolt) fire and do damage?
T17-3. Team colours: play her with several lobby colours (including black, white, turquoise, orange, pink and grey). Do her trim lines (and the steel look's shoulder plates) show the right colour?
T17-4. Barracks: buy/equip Isabella's Steel Plate. Does her look change in the Barracks preview and in battle, and back again when you take it off? Are her portrait, Barracks picture and item picture right?
T17-5. Anything that looks wrong with her (getting hit, being knocked down, dying, her voice) - please send your KUF_netlog.txt.

Test 16 changes:
- **Broodmother - tail sweep hits everything in its path**: her tail sweep (her answer to enemies behind her) only hit at five spots where the tail tip passed, so most soldiers inside the arc - between her body and the tip, and in the gaps - were never touched. It now hits along the tail's whole path, each soldier once, and still knocks them into the air.
- **Broodmother vs Swamp Mammoth**: the Broodmother can now engage a Swamp Mammoth in melee and hurt it - she deals half her normal melee damage to it. No other troop's melee changes: the Mammoth still can't be engaged in melee by anything else.

Tests for Test 16:
T16-1. Broodmother: let enemy infantry get behind her. Does the tail sweep knock down the soldiers inside its arc (close to her body as well as out at the tip)?
T16-2. Broodmother vs Swamp Mammoth (solo and online): order her to attack a Mammoth. Does she walk up and fight it in melee, and does the Mammoth's health go down? Other melee troops should still not engage it.
T16-3. Anything else that looks wrong in battle with a Broodmother or a Mammoth - please send your KUF_netlog.txt.

v1.6.1 Test 15 (21 Dec): The Crusaders installer is unchanged. **Map Forge** (21 Dec): the minimap it saves now looks like the base game's - real ground textures (with Game look on), woods drawn as tree tops, hills shaded, and the water shown (untick "Show the water on the minimap" to leave it out). "Preview minimap..." in the Map panel shows it before you export. **Launcher 1.0.10** (21 Dec): a **KUF Community Discord** button on the home page, under the news box - click it to join the community Discord. The launcher offers the update itself the next time it opens.

Test 15 changes:
- **Glenn - momentum**: his attacks used to swing on the spot. Now his sword swings, shoulder charge and dash carry him forward with his own footwork (about 4 metres over the full X combo), with no sudden jumps. Getting staggered or knocked back pushes him back as it does Gerald.
- **Glenn - strong combo pistol shot fires**: the pistol shot at the end of his strong combo did nothing (only the X+A shot fired). It now fires a real shot with the muzzle flash, gunshot and blast, and hits enemies up to about 4 metres ahead.
- **Glenn - swords sit in his hand**: his 9 extra swords from the Barracks now sit in his hand exactly like his own sword - handle through his fist, guard clear of his knuckles - in every move. Before, their handles sat beside his fingers.
- **Glenn - pistols held properly**: all 10 of his pistols are now held the way the KUF2 Gunslinger holds them - his fingers wrapped high round the grip under the hammer, the butt under his little finger, the barrel along his forearm (on some pistols a slight upward angle). Before, the grip went sideways through his hand.

Tests for Test 15:
T15-1. Glenn (solo and online): do his sword combos, shoulder charge and dash attacks carry him forward smoothly, without him jumping forward in a single frame? Do his feet look planted while he moves?
T15-2. Glenn's strong combo: does the pistol shot at the end now fire, with the flash and blast, and hit enemies a few steps away? Does the X+A shot still work?
T15-3. Try several of Glenn's swords and pistols from the Barracks: does each sit right in his hand when standing, attacking and shooting? Does the muzzle flash come from the end of the barrel? Are the item pictures still right?
T15-4. Everything in the Test 14 list below.

From Test 14:
- **Scorpion Catapults stand side by side**: the two Scorpions stood one behind the other, so close that the back one's head was inside the front one. They now stand next to each other with room between them, when firing and in melee.
- **Scorpion Catapult idle while firing - smoother**: between throws the Scorpions twitched each time their idle animation started over. It now loops smoothly.
- **Scorpion Catapult - Fire at Will**: it was in their ability list but never showed up, because it needed the Ranged skill, which Scorpions didn't have. Fire at Will no longer needs any skill (every troop that has it is a ranged troop anyway).
- **Scorpion Catapult needs Ranged**: its requirements are now Melee 6, Ranged 6 and Taming 6 (Ranged replaces Teamwork). Orc troops can learn Ranged.
- **Co-op Story pays gold again**: every co-op story mission paid 0 gold, so you couldn't hire mercenaries or buy equipment (thanks Beedle). The host now gets the mission's gold as in a single-player campaign, and player 2 gets the same amount.
- **Glenn - first fixes after testing**:
  - **X combo**: one press of X is now a whole sword strike (lunge, rising slash and thrust) instead of just the lunge; keep pressing for his four-slash flurry.
  - **Getting hit**: his flinch and stagger are much smaller - no more throwing his arms and sword up every time he's hit.
  - **Pistol**: his pistol shots now hit enemies up to about 4 metres ahead, with a muzzle flash, a gunshot and a small blast where the shot lands.
  - **Pistol grip**: the pistol now sits properly in his hand - barrel along his arm, grip in his palm (all his pistols).
  - **Barracks picture**: the troop screen showed only a bit of his sword; it now shows Glenn.
  - **Colour**: richer colours, closer to Kingdom Under Fire 2.

Tests for Test 14:
T14-1. Scorpion Catapults (solo and online): do the two stand side by side when they set up and fire, without overlapping? Do they still fight properly in melee and walk normally?
T14-2. Watch them between throws: is the twitching gone?
T14-3. Is Fire at Will in the Scorpion Catapult's ability list now, and does it make them throw at enemies in range on their own? Do archers, Longbow, Mortars, the tank and the Cannoneers still have it?
T14-4. Job tree: does the Scorpion Catapult now ask for Melee 6, Ranged 6, Taming 6, and can an orc troop with those become one?
T14-5. Glenn (solo and online): press X once - a full sword strike? Keep pressing - the flurry? Use his pistol moves on enemies a few steps away - do they get hit, with a flash and a blast? Does the pistol sit right in his hand? Do his hit reactions look calmer? Is he shown properly in the Barracks troop screen?
T14-6. Co-op Story: finish a mission - do both players get gold (check before and after), and can you hire mercenaries / buy equipment with it?
T14-7. Everything in the Test 13 list below.

From Test 13:
- **Glenn - a new hero** (thanks Shadow for the model, animations and weapons): Glenn from Kingdom Under Fire 2, playable in the multiplayer hero picker (right after Gerald). He has his own body, coat in team colours and his own KUF2 moves at their own speed - sword combos, pistol shots, dash and leap attacks. Under the hood he is built on Gerald: Gerald's stats, skills, hits and damage, Gerald's army when you make a new one, and Gerald's voice for now.
- **Glenn's weapons in the Barracks**: his sword page has his own sword plus 9 more KUF2 swords; his second page has his own pistol plus 9 more KUF2 pistols (after Gerald's accessories). Only looks - no stats change.
- **Invasion crash with the Scorpion Catapult - fixed**: ordering the Scorpion Catapult's Shock Wave on a target that was out of range closed the game on every PC once the troop walked into range. It now stomps as it should.

Tests for Test 13:
T13-1. Pick Glenn (solo and online): does he show in the picker, the Barracks picture and portrait, and in battle? Do his moves, sword trail, pistol shots, hits, getting knocked down / getting up and death look right? Does his coat take your team colour?
T13-2. Try a few of Glenn's swords and pistols from the Barracks: does each show in his hand in battle (sword right hand, pistol left hand)? Is the picture in the item list right? Does Gerald still look and play the same as before?
T13-3. Scorpion Catapult in Invasion (and versus): order Shock Wave on enemies far away - does it walk up and stomp without crashing?
T13-4. Everything in the Test 12 list below.

From Test 12:
- **Regnier's Berserker Blade** (thanks Shadow for the model): a sword from Kingdom Under Fire 2 on Regnier's weapon page in the Barracks, after his own swords. It is only a look - his moves, attacks and stats are the same. E.Regnier keeps his own sword.
- **Thornback Scorpion** (thanks Shadow for the model): the Scorpion from Kingdom Under Fire 2 as a new look for the Scorpion troop - a weathered, thorny shell on the same body, moves and size. Scorpions now have an armour page in the Barracks with two choices: "Classic Scorpion" (the look you know) and "Thornback Scorpion". Only a look - no stats change.

Tests for Test 12:
T12-1. Give Regnier the Berserker Blade (both his looks): does it show in his hand in the Barracks picture and in battle, and swing properly with his attacks?
T12-2. Give a Scorpion troop "Thornback Scorpion" (solo and online): does it show in battle, walk, attack and die without parts stretching or floating? Switch back to "Classic Scorpion" - does the old look come back? Do the Scorpion Catapult and the Broodmother still look right next to it?
T12-3. Everything in the Test 11 list below.

From Test 11:
- **Sergeant Spearmen stuck on the loading screen - fixed**: the cause was the Sergeants' second spear look, not Walter's shields. Its battle model used a model number the game keeps for the sky, so when the spear loaded first the sky couldn't, and the battle never started. The spear now has a number of its own. Armies you already made are fine - nothing to redo.

Tests for Test 11:
T11-1. Sergeant Spearmen with each spear look and each shield (Walter's too), solo and online: does the battle load, and do the spear, the shield and the sky all show?
T11-2. Everything in the Test 10 list below.

From Test 10:
- **Battle that closes the game after the loading screen** (Sergeant Spearmen with a spear look and Walter's Dragon Shield): while loading the troops, the game asked for a model file with no name, the battle failed to load, and the game then kept trying to go back to the title screen until it closed (on some builds it crashed instead). A model the game can't name is now left out, so the battle should load - and either way the game's log (KUF_netlog.txt) now writes down exactly which model or file it was ("load guard:" lines), so we can fix the cause.
- If a battle still fails to load, the game now stops there (it stays on the loading screen, as it does without the mod) instead of looping on the title screen or crashing - close it and send the KUF_netlog.txt.

Tests for Test 10:
T10-1. Sergeant Spearmen with Walter's shields (all four) and the spear looks, in different armour looks (Sallet Helm too) - solo and online. Does the battle load? Do the shields and spears show? Please send the KUF_netlog.txt from these games even if all goes well, and tell us if any shield or spear is missing in battle.
T10-2. Everything in the Test 9 list below.

From Test 9:
- **Invisible Broodmother - real fix** (thanks ArchNeo): the game's Scorpion class always built its soldiers as the ordinary Scorpion, whatever troop they belonged to - so the Broodmother was secretly a plain Scorpion whose model the battle never loaded, which left it invisible. It is now built as the Broodmother, with its own model, animations and size.
- **Spellswords' Elemental Assault fixed**: the game's targeting check did not know the ability and always answered "not allowed", so the order was never given. It is now treated like Elemental Boost - pick it and it fires.

Tests for Test 9:
T9-1. Broodmother in battle (solo and online): can you see it - one giant scorpion with its own animations? Does it fight and die properly, and is its size right next to other troops?
T9-2. Spellswords: use Elemental Assault (solo and online). Does it fire, spend 200 SP, and make their attacks hit harder with their element?
T9-3. Everything in the Test 8 list below.

From Test 8:
- **Broodmother troop size fix** (thanks ArchNeo): a Broodmother troop was built with 25 giant scorpions plus its leader instead of one, which is why its army size and health were huge. It is now one Broodmother per troop, as intended. Troops already in your armies are corrected when the game loads.
- The game's log (KUF_netlog.txt) now lists the abilities of each new-job troop at the start of an online battle, and Elemental Assault's settings for Spellswords - so if Elemental Assault still won't work for you, please send the log from that game and say what you saw (an X on the button, or it fires with no effect).

From Test 7:
- **Invisible Broodmother fix** (thanks ArchNeo for the report): in Test 6 the Broodmother could be invisible in battle - it could be hit and took damage, but its body was not drawn. If the battle's loading misses its model, the game now loads the model itself when the Broodmother appears. The game's log (KUF_netlog.txt) also records what it finds each time a Broodmother is put on the field, so if it still happens we can see why.
- **Smoother joints on the dwarf looks**: the Slayer, Thane's and Worn Battle Harness looks had the same bone mix-up the Test 6 fix cleared from Kendal, Regnier and the Scorpion - parts bending with the wrong bone (mostly round the armour, beards and hair). They now move with the part they belong to.

Tests for Test 7:
T7-1. Take a Broodmother troop into battle (solo and online, a couple of battles in a row): can you see it now? If it is still invisible, please send the KUF_netlog.txt from that game (the lines starting "Broodmother:").
T7-2. Dwarves in the Slayer, Thane's and Worn Battle Harness looks (and Thane himself): do their armour, beards and hair move with the body in battle - nothing stretching or coming loose?
T7-3. Everything in the Test 6 list below.

From Test 6:
- **Broodmother** (thanks Shadow for the model): a new orc troop - the giant scorpion from Kingdom Under Fire 2, with its own Kingdom Under Fire 2 animations: walking, turning, claw strikes, a tail sting, a tail slam (its special), a sweep of the tail when enemies get behind it, a roar, and two deaths. One giant scorpion per troop. In the orc job tree it branches off the Scorpion Catapult (it needs Melee 15 and Taming 15). Its glowing spikes and eyes take your team colour.
- Broodmother numbers to try out: 3500 HP (+175 a level), slower than the Scorpion, melee 450; like the Scorpion, arrows can't hurt it, but fire and explosives hurt it a lot.
- It is in the Randomiser's troop list, and in Map Forge as troop kind 75.
- **Regnier's Demon Plate** (thanks Shadow for the model): Regnier's look from Kingdom Under Fire 2 - spiked demon armour, horns and a hood in your team colour - as an armour item on Regnier's armour page in the Barracks. Equip it and he wears the new look; take it off for his classic one. It is only a look: his moves, attacks and stats are the same. E.Regnier keeps his own look.
- **Smoother joints** on Kendal's Kingdom Under Fire 2 look, Regnier's Demon Plate, the Scorpion and the Scorpion Catapult: some parts bent with the wrong bone (most visible on Kendal's tabard panels, which could come loose below his feet). They now move with the part they belong to.

Tests for Test 6:
T6-1. Change a Scorpion Catapult troop into a Broodmother in the Barracks: do its job tree icon, the line from the Scorpion Catapult, its description picture and its Barracks picture show?
T6-2. Take it into battle (solo and online): does it walk, turn and fight with its animations - claws, tail sting, the tail slam special, the tail sweep when enemies get behind it? Do its hits land? Does it die properly (it should collapse and lie still)?
T6-3. Anything stretching, see-through or floating on it? Is it too big or too small next to other troops? Does its shadow look right?
T6-4. Try several team colours: do its spikes and eyes take the colour?
T6-5. Randomiser games and Map Forge maps with Broodmothers in them: any crash?
T6-6. Equip "Regnier's Demon Plate" on Regnier in the Barracks: do the item picture, his Barracks picture and portrait show? Does he wear it in battle (solo and online, and does the other player see it)?
T6-7. Play a few battles with Regnier in it: anything stretching, see-through or floating in his moves? Is his sword in his hand? Does the hood take your team colour?
T6-7b. Kendal in his Kingdom Under Fire 2 look, the Scorpion and the Scorpion Catapult: do their joints and Kendal's tabard look right in battle?
T6-8. Everything in the Test 4, Test 3, Test 2 and Test 1 lists below.

From Test 4:
- **Village buildings**: a thatched cottage, a two-storey house and a market stall, in the game's own stone, timber and canvas.
- **Spikes**: a row of stakes, a cheval de frise (crossed spikes) and a cluster of stakes, from the game's trap wood.
- **Boulders and rocks**: five boulders (grey, brown, sandstone, mossy, snow) to match the different lands, and two rock clusters (grey, brown).
- **Standalone towers** (thanks Nokinsu): a tower on its own for each castle - Hironeiden, Esse and Ecclesia use the tower their own walls have, Kallishire the round tower of its corner wall. Put one between two straight walls, or anywhere on its own.
- **Wooden walls** (thanks Nokinsu): a long wooden wall and a wooden wall corner, each in the human camp's style and the dark camp's style.
- **A house for each side** (thanks Nokinsu): stone houses in Kallishire, Hironeiden and Esse stone, an Ecclesia town house with battlements, and an orc long hut - each made from that side's own wall or camp textures.
- All twenty-six are in Map Forge's Prop tool, marked "new": the buildings, towers, walls and spikes under "Buildings, walls, camps, spikes", the boulders and rocks under the rocks. They are solid - placing one blocks the ground under it straight away - and cannot be broken. Players need Test 4 or later to see them.
- **Kallishire corner wall fix**: part of its new round tower was facing inwards, so some of it could show see-through in game. Fixed.

Tests for Test 4:
T4-1. Place each new house, tower, wooden wall, spike piece, boulder and rock cluster: does each show with the right texture, standing on the ground (also on slopes)? Turn them with Facing.
T4-2. Can troops walk through any of them (they should not)? Do troops walk round them properly?
T4-3. Look at the Kallishire corner wall's tower from all sides: is any of it see-through?

From Test 3:
- **Corner walls** (thanks Nokinsu): a corner wall for each castle - Kallishire, Hironeiden, Esse and Ecclesia - two wall arms at a right angle with one tower at the corner. Hironeiden, Esse and Ecclesia use the tower their own wall already has; Kallishire gets a new round tower in its wall stone. Four turned corners make a whole castle.
- **Straight walls without a tower** for Hironeiden, Esse and Ecclesia (the game's own pieces end in a tower), so long walls don't repeat towers.
- All seven are in Map Forge's Prop tool (Buildings, walls, camps, spikes, marked "new"). They are solid: placing one blocks the ground under it straight away. They cannot be broken (unlike the game's own walls). Players need Test 3 or later to see them.
- **Map Forge fixes** (thanks Nokinsu): your own triggers show again when you open a map you exported before (they were hidden inside the folded "Invasion wave script"), and troops can be named right in the **Waves** page ("Name in battle" column).

Tests for Test 3:
T3-1. Place each corner wall and straight wall: do they show with the right stone, standing on the ground (also on slopes)? Turn them with Facing and join them into a castle - do the pieces meet cleanly?
T3-2. Can troops walk through them anywhere (they should not)? Do troops walk round them properly?
T3-3. Open a map you exported before: are your own triggers listed? Name a wave troop in the Waves page and check the name in battle.

From Test 2:
- **Troop names in battle** (thanks Nokinsu): in Map Forge, select a computer troop (Select tool) and type a **Name in battle** - for example "Black Scorpions". In the game that name shows over the troop instead of its type ("Scorpion"). Only the name changes: the troop's id, type, leader and stats stay as they are, so triggers and waves keep working. Up to 30 letters, numbers and simple punctuation. Human players' troops keep their own army's names. Named troops show their name in Map Forge's troop lists and triggers too. Older versions just show the troop type's name.

Tests for Test 2:
T2-1. Name a few enemy troops in Map Forge (one led by a hero too), export, play the map solo and online: does each name show over its troop? Waves that bring a named troop back - does it keep its name?

From Test 1:
- **Map Forge - props list** (thanks Nokinsu): a new "Props on this map" section lists every prop placed on the map (trees and grass only if you tick them). Type in Find to search by name, kind or #number; click one to select it and jump to it.
- **Map Forge - prop names** (thanks Nokinsu): select one prop and give it a name (e.g. "North gate"). Named props come first in the list, show their name on the map, and show it in the triggers' prop lists ("Open a gate", "Prop (wall, gate) HP %", "Remove a prop"...). The names are only for Map Forge - the game never sees them. They are saved in a small `<map>.names.json` file next to the map in the export (open it together with the .map and .stg to get them back) and in project files.
- **Map Forge - spawn areas resize in the 3D view** (thanks Nokinsu): dragging an area's corner in the 3D view did nothing. The corners now have squares there too.
- **Castle gates** (Kallishire, Hironeiden, Esse, Ecclesia) can now be placed in Map Forge. A gate starts closed - nothing walks through - and opens with the trigger action "Open a gate" ("Close a gate" shuts it again); there is a "Gate opens" trigger template too. Or tick **"Open at the start"** on a selected gate for an open archway. Gates cannot be broken. These work on v1.6 as well.
- **Camp pieces have proper names** in Map Forge (watchtowers, palisades, tents, barrels, brazier and so on) instead of "Camp piece".
- **New props** from the game's own unused models: a camp well, a wooden bridge (decoration only - not walkable), Kallishire wall rubble and three standing stones. They are marked "new" in the Prop tool. Players need Test 1 or later to see them (older versions leave them out of the map).
- The Map Forge's notes now say "v1.6 or later" where they named old test builds.

Tests for Test 1:
T1-1. Map Forge: open a map with props - does the props list show them? Does Find work? Does clicking jump to the prop (2D and 3D view)?
T1-2. Name a few props, use them in triggers, export, then open the .map, .stg and .names.json again - are the names back?
T1-3. Resize a spawn area in the 3D view by dragging a corner square.
T1-4. Place each castle gate. One closed and opened by a trigger (e.g. the "Gate opens" template), one with "Open at the start". Online with 2+ players: does each gate open for everyone at the same time, and can troops walk through once it is open (and not before)? Any desync? Please send KUF_netlog.txt from every PC if anything goes wrong.
T1-5. Place the new props (well, bridge, rubble, standing stones): do they show in the game with their textures, at the right size and height? Do they look right from far away?
T1-6. Everything else should be as in v1.6.

<!-- test: Unicorn or Raptor Riders | Let them get knocked down often in a big fight. Does the game still freeze? -->
<!-- test: Seamless co-op story | Play a mission to the end. Items, levels, conversations and orders: does it all feel right? -->
<!-- test: Leinhart 1 or Walter 1 in co-op | Play it to the end. Any "out of sync", missing lines or an ending that comes too early? -->
<!-- test: DirectX 12 and DirectX 9 | The same mission once with each. Does DirectX 12 still feel slower? -->
