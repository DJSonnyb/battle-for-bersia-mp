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

**v1.5.1 TEST BUILDS - FINISHED: everything below is in the official v1.6 release.**

Test 64j was not released on its own - it became v1.6:
- **Scorpion Catapult in close combat:** when enemies get close it now fights with its claws and sting (it kept trying to work the catapult before), and goes back to throwing boulders once it is free.
- **Scorpion Catapult spacing:** the two scorpions of a troop stand further apart, so they no longer crowd each other.
- **Map Forge:** spawn areas can be resized in the 3D view too (dragging a corner there did nothing).

From Test 64i (just run the new installer over Test 64h, 64g or 64f - nothing to uninstall first). The Crusaders installer, launcher 1.0.9 and the Map Forge are unchanged:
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

From Test 55e (just run the new installer over Test 55d or earlier - nothing to uninstall first):
- Crash fix: Test 55d could crash as soon as the game started (Iddy's crash). The game has room for 72 troop types and the Dwarves with Rupert's weapons were the 73rd, so they spilled over into other game data. The game now makes room for extra troop types. A second, similar overflow in battle loading (a list with room for only 69 unit characters) was also fixed - it could cause random crashes when loading a battle with the new troops.

Tests for Test 55e:
T55e-1. Start the game (especially if 55d crashed for you on launch). Does it reach the menu?
T55e-2. Play a battle with the new troops (Dwarves with Rupert's hammers / Mauler axes, Sergeant Spearmen, Spellswords, Heavy Maulers). Does it load and play without crashing?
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
The Test 50d tests below still apply.

From Test 50d:
- Ellen keeps her sword. Some of her moves (her 100 SP and 250 SP moves, and a special attack she uses when the computer controls her) put the sword away and take out her bow. If one of those moves was cut short - by a hit, a knock-down or another move - she was left with no weapon in her hands, or with her bow out, until she next finished one of those moves. Now her sword comes straight back. This only changes what you see, nothing in the fighting itself.

Tests for Test 50d:
T50d-1. Play as Ellen and use her 100 SP and 250 SP moves in a crowd, so they get interrupted. Does she always have her sword afterwards? Also watch an AI-controlled Ellen (for example as an ally or enemy in the campaign).
The Test 50c tests below still apply.

From Test 50c - more of Keaton's Community Patch 1.0.3 fixes, now installed with the mod (thanks Keaton):
- Missing unit sounds: Ellen's, Morene's, Rupert's and Leinhart's attacks and the summoned elementals (Flame Wraith, Earth Golem, Ice Maiden, Thunder Rhino) had no sound, because their sound banks never loaded. They do now, and so do a few shared sounds such as the troops' victory cheer.
- Elvish runes: the few lines spoken in Elvish (for example in Gerald's first missions) show rune letters again instead of a jumble of digits and punctuation.
- Hironeiden Knights replies: 11 of their replies all played the same voice clip - each now plays its own (all voice languages).
- Lip sync: two story lines now close the speaker's mouth when the line ends (all text languages).
- If you had Keaton's 1.0.3 patch files in your game folder, the mod's own small pictures (the new troop type icons, the Fire at Will icon and the new lobby colour icons) could be missing - they now show with her files too. The lobby colour icons were moved to make room for the runes.
- Your own copies of every replaced file are kept as *_original files, as before.

Tests for Test 50c:
T50c-1. Play a mission with Ellen, Morene, Rupert or Leinhart, and summon an elemental. Do their attacks make sound now?
T50c-2. Play a mission with an Elvish line (Gerald's first missions). Do you see runes?
T50c-3. Command a Hironeiden Knights troop several times. Do you hear different replies?
T50c-4. In the multiplayer lobby, pick each team colour (including black, white, turquoise, orange, pink and grey). Does every colour show its icon? Do the new troop type icons and the Fire at Will icon still show?
The Test 50b tests below still apply.

From Test 50b:
- The new officer looks now have their own pictures in the Barracks item preview (before, the picture box was empty).
- Orc and Dark Elf units no longer list every new look twice (once under each armour type they can wear) - each look is listed once.

Tests for Test 50b:
T50b-1. Open the Barracks armour list of an Orc Infantry, an Orc Axemen, a Dark Elf Archer, a Human Infantry and a Cavalry troop. Is every new look listed only once, and does each show its picture?

From Test 50:
- Officer looks for your troops (thanks Swipes and Admiral Iddy for the idea). The officer and elite outfits the campaign gives its enemy officers can now be bought in the Barracks as armour for ordinary troops. Each look is its own item with its own name, it is cosmetic only (no stat changes), and it is offered to every unit that uses that body:
  - Orc units (Infantry, Axemen, Riders, Sappers): Iron Cap Orc, Masked Orc, Spike Helmet Orc, Horned Visor Orc, Skull Helm Orc, Great Horn Orc.
  - Human units (Infantry, Archers, Longbows, Spearmen, Knights, Cavalry, Sappers, Mortars and the rest): Full Plate, Black Spike Helm, Templar Helm, Raven Visor, Barred Helm, Sallet Helm, Great Helm Knight, Horned Knight, Skull Knight, Dark Horned Knight.
  - Dark Elf units (Archers, Fighters, Knights, Cavalry, Cavalry Archers): Gilded Crown Elf, Black Crown Elf, Crested Helm Elf, Beaked Helm Elf, Plumed Helm Elf.
  - Paladins: Dragon Helm Paladin (black armour).
- The old limit of three armour looks per unit is gone: the item list used to freeze if it offered more, and the cause has been found and avoided.
- IMPORTANT: once you own one of these new items, do not go back to an older build (Test 49 or earlier) - an older build crashes when it shows the item.
- Nothing else has changed since Test 49 - everything from Test 49 and Test 48 is in this build too (below). Map Forge, the Crusaders installer and the launcher are unchanged.

Tests for Test 50:
T50-1. In the Barracks, open the armour list of an Orc, a Human and a Dark Elf unit and a Paladin. Are the new looks listed with their names? Does the list scroll without freezing? Buy a few and equip them - does the name stay after leaving the menu, and after saving and loading?
T50-2. Take troops wearing new looks into battle, in single player and in a network game. Does every soldier show the look, up close, from far away and when they die? Screenshots welcome.
T50-3. Does a cavalry troop (human or dark elf) show the rider's new look correctly?
The Test 49 and Test 48 tests below still apply.

From Test 49:
- Updated custom maps now reach everyone. The lobby already checked that every player has the same version of the host's custom map, but each player's game remembered a map's check from when it first looked at it. So a player with an older copy downloaded the new one and was still seen as having the old one: the game kept downloading it every 20 seconds and Start said "A player lacks this map" until he restarted the game. And if the host saved a new version of his map with the game open, the lobby still showed the old version. Now the check is redone whenever a map's files change, and the host's lobby picks up a newly saved version by itself, so the other players download it straight away.
- Your own copy is kept: when the game replaces your copy of a map with the host's version, your old files are kept next to it as .old files (for example Camp_Ambush.stg.old) and the chat says "Downloaded custom map ... (old copy kept)". This matters for map makers: the host's version always wins, so if you join a lobby whose host has an older copy of your map, you get his version - rename the .old files back to get yours. The .old files don't appear in the map list.
- Nothing else has changed since Test 48 - everything from Test 48 is in this build too (below). Map Forge, the Crusaders installer and the launcher are unchanged.

Tests for Test 49:
T49-1. Host a custom map that another player has an older copy of (change something small in Map Forge and save it on the host's PC only). Does the other player download it once, and can you then start? Does his Data\Mission\Live folder have the .old files?
T49-2. With the lobby open, change the map in Map Forge on the host's PC and save it. Within half a minute, does the other player download the new version (once), and can you start?
The Test 48 tests below still apply.

From Test 48:
- Big custom maps: orders now go to the right troop (thanks Nokinsu and Swipes). On maps with more than 255 troops, like Nokinsu's Camp Ambush, an order for a troop numbered above 255 went to a different troop. That caused the crash both players had around wave 13-14, "attack" sending everyone at the enemy ballistas, the 4th unit (the cavalry) not moving, and Curatio being cast across the map. Orders now carry the full troop number. The game's own maps never had that many troops, so they were not affected.
- Because orders changed, everyone in a game must be on Test 48 - Test 47 and Test 48 can't play together.
- Roguelike: troops keep what they gain from levelling up (thanks Swipes). Before, every wave put their attack and defence back to what they were at wave 1, so only the Attack +10% picks made them stronger. On very big maps every enemy troop now gets the wave scaling too (before, only the first 256 did).
- Invasion reward troops are now announced. When you earn one in default Invasion (Storm Riders, Bomber Wings, Wyverns and the like, earned by wiping out enemy troops), you see "Reward earned: Storm Rider troop joins your army!" and the other players see "Player 2 earned a reward: Storm Rider troop" (players are numbered in lobby order, the host is Player 1). The message waits until any map message has finished.
- Map Forge, the Crusaders installer and the launcher are unchanged.

Tests for Test 48 (please send every player's KUF_netlog.txt afterwards):
T48-1. Play Camp Ambush (or another big custom map) with 3 players. Does it get past wave 13-14 without crashing? Do attack orders go to the troop you picked? Does the 4th unit move when ordered? Does Curatio only reach troops in range? If units still get stuck or take odd paths, say where on the map and which unit.
T48-2. Roguelike: does your hero's and your troops' damage go up as they level, not only with Attack +10%?
T48-3. Default Invasion: when a reward troop joins, do you see the message, and do the other players see "Player N earned a reward"? Can you command the new troop?

From Test 47:
- Gerald's cut-scene lines: 28 more lines with the new voice - his lines in the in-mission cut-scenes (Ellen's and Rupert's campaigns), his two castle orders ("Scouts found signs of Dark Legion troops..." and "We're going to attack Arein..."), and the opening narration of Rupert's campaign, which was read by Gerald's original voice actor. That makes 113 new lines in all. Two more story voice files are now updated (Data\Voice\ENG 0050 and 0090).
- Subtitles that match the new recordings: "Paladins, support them with Curatio!" (it said "spellcast") and the start of Rupert's campaign now reads "...declare a Crusade to reclaim the Holy Ground." The installer changes just those words in your own English text files (Data\Text\ENG - the originals are kept as *_original.txt).
- Map Forge fits a 1920x1080 screen (thanks Nokinsu): no more sideways scrollbars, also with Windows display scaling at 125% or 150%. On shorter screens the tools sit in two columns so every tool is in reach. Get the new Map Forge from this page (Bersia_Map_Forge.html).
- The installer is about 29.5 MB because it carries the extra recordings. Nothing else has changed since Test 46 - everything from Test 46 is in this build too (below).

From Test 46:
- Map colours (thanks Nokinsu): Map Forge has a new Colour tool (in the Ground tools). It paints a colour over the ground, the props or the vegetation - a sun-baked patch, frosty ground, scorched earth, autumn trees - without changing the ground tiles. Tick Ground, Props and/or Vegetation, pick a colour, and paint with a soft or hard brush. Grey means no change; Erase puts back the game's own colours.
- In the game the ground colour is smooth across the brush; each prop, tree or clump of grass takes the colour under its centre. Vegetation = trees, grass, reeds and bushes; everything else (rocks, ruins, walls, burnt bushes) counts as a prop.
- Players need Test 46 or later to see the colours. The original game still plays these maps, just without the colours. The colours travel with a custom map when the game sends it to players who don't have it.
- Get the new Map Forge from this page (Bersia_Map_Forge.html).
- Everything from Test 45 is in this build too (below).

From Test 45:
- Gerald's new voice in the Heroes campaigns: all 85 of his story lines have new recordings. The installer builds them into your own English story voice files (Data\Voice\ENG - the originals are kept as *_original.xwb). English voices only; if a voice file isn't the Steam English one it is left alone and the installer says so.
- Gerald's troop orders (selecting, moving and attacking with him) now use his Crusaders voice only, instead of a mix of his Heroes and Crusaders voices. These are taken from YOUR Crusaders install, so they come with the Crusaders installer: in the launcher, open the menu and choose "Reinstall Crusaders missions" (or run the Crusaders installer again). The original Heroes file is kept as W_PLR_Gerald_original.xwb.
- To go back to the original voices: Steam > right-click KUF Heroes > Properties > Installed Files > Verify integrity of game files (the installers' uninstall also puts the originals back).
- The installer is bigger this time (about 23 MB) because it carries the new recordings.
- Nothing else has changed since Test 44 - all its fixes are in this build.

From Test 44:
- Co-op team colours (thanks Beedle): both players now get the colour they picked in the lobby. Before, player 1 always had the default colour and player 2 was always yellow.
- Computer armies keep the colours of the campaign mission, so if you pick the same colour as an enemy army in that mission, you'll look alike - pick another colour in the lobby.
- Everything from Test 43 is in this build too (below).

Launcher 1.0.7 (10 December):
- When the launcher can't check for updates it now says why (no internet, blocked by a firewall or antivirus, GitHub's hourly limit with the minutes left, and so on) instead of always "Could not reach GitHub".
- If GitHub's update service doesn't answer, the launcher still finds the newest release another way.
- Faster check: much less data is downloaded each time.
- Players who don't receive test builds were told "No release found yet" - fixed.
- The launcher offers this update itself. If yours can't check for updates at all, download BattleForBersiaLauncher-1.0.7.exe from this page.

From Test 43:
- Big custom maps download properly. When a player doesn't have the host's custom map, the game sends it to him - but any file over 4 MB used to arrive cut off, and a 1000x1000 Map Forge map is about 5 MB. Files up to 6 MB now arrive whole. Anything bigger is not sent at all, rather than sent broken.
- Very large custom maps are now listed under the right mode (Versus, Invasion or Missions) in Create Game.

From Test 42:
- Lucretia co-op 7 (thanks Beedle): the host's Orc Sappers are back, so the camps can be burnt again (it was a soft lock). The mission files made by the Crusaders installer still carried an old troop change that had turned them into Orc Heavy Riders. You don't need to run the Crusaders installer again.
- Lucretia co-op 10 and Regnier co-op 12: the host's Orc Axemen are Orc Axemen again (that old change had made them Orc Heavy - Orc Axemen are never upgraded).
- Co-op Support choice: picking a support kind in Create Game no longer turns the host's own Mortars, Ballistas, Catapults or Scorpions into that support troop - they are ground troops and stay as they are. Only Storm Riders, Bomber Wings, Swamp Mammoths, Dirigibles and Wyverns are swapped (never the Battaloon or Bone Dragon).
- Everything else in the co-op missions is as before.

T1. Lucretia co-op 7: does the host have the Orc Sapper troop at the start, and can it burn the camps? Send the netlogs from BOTH PCs.
T2. Lucretia co-op 2 with Urukubarr (the Ogre hero), grabbing soldiers. Send the netlogs from BOTH PCs, even if it doesn't desync.
T3. A normal Versus or Invasion game: does it play and stay in sync as before? Do scorpions and computer troops behave sensibly?
T4. Save, load and delete a campaign save. Does it all work?
T5. Does the game use less CPU, with the same frame rate?
T6. Map makers: a big map (up to 1000x1000), or one with more than 70 troops, from Map Forge - host it for players who DON'T have it yet. Does it download, load and play online?
T7. Co-op: both players pick a colour in the lobby (not the default ones). Do both armies show the colours you picked, and do the computer armies keep their usual colours?
T8. Gerald's voice: play the Heroes campaign missions where Gerald talks. Does every one of his lines play, with the new voice, at the right moment? Tell us any line that is silent, cut short or wrong.
T9. Gerald's troop orders: after reinstalling the Crusaders missions, play as Gerald (any mode) and select, move and attack. Do you hear his Crusaders voice every time? Send the netlog if anything is silent.
T10. Map colours: paint a map with the Colour tool (ground, props and trees), export it and play it. Do the colours show where you painted them, on the ground, props and trees? Does anything look wrong (black, flickering, missing ground or trees)? Send a screenshot and the netlog (it has a "map colours" line).
T11. Gerald's cut-scenes: play the start of Rupert's campaign (the narration) and the Ellen and Rupert missions with cut-scenes where Gerald talks, and visit the castle when he gives his orders. Is every line his new voice, at the right moment, and does the subtitle match what he says? Tell us any line that is silent, cut short or still the old voice.
T12. Map Forge on a 1920x1080 screen (any Windows scaling): can you reach every tool and setting without a sideways scrollbar?
If a game desyncs, send the netlogs from EVERY PC.

From Test 40 (nobody has played it yet, so these all still need testing):
- Self-healing online battles. Every 30 turns the PCs now compare every troop's soldiers. If a troop has drifted apart on one PC, the host's PC sends its values and every PC puts that troop back in step, before it can become a desync. The desync message waits while a repair is under way. Single player is unchanged.
- Lucretia co-op 2 (thanks Beedle for the logs): the desync came from the Ogre hero (Urukubarr). He has a hidden "keep moving" setting that was on for one PC and off for the other. It did nothing until he grabbed a soldier; then he and the soldier moved on one PC only. The self-healing now checks that setting too and puts it back in step while it is still harmless. The netlog also records every change to it, so if it still desyncs, the logs will show exactly what caused it.
- Keaton's Community Patch 1.0.3 fixes (thanks Keaton), on top of her earlier fixes that were already in:
  - Scorpions cast Shock Wave while walking, instead of walking up to their target or not using it.
  - Elemental Boost applies its multiplier correctly.
  - Computer troops load all their AI settings correctly and avoid enemies properly.
  - Lip sync works in cut-scenes.
  - Saves are written to a temporary file first, so a failed save can't spoil the old one.
  - One more guard against an Ellen crash.
  - Ellen's 100 SP special: her arrows now home in on enemies in her sight, spread over up to 5 of them. With no enemy in sight she shoots her normal arrows.
  - For map makers: custom maps can have up to 255 troops (was 70) and be up to 1000x1000 (was 520x520), with the minimap scaled to fit. Maps within the old limits play exactly as before.
  - Left out: the Crusaders level system (it would change Battle for Bersia's balance) and 11 briefing slots.
- Lower CPU use: the game kept one processor core at 100% from the title screen on, just waiting for the next frame. It now rests until just before each frame. The frame rate should be the same.
- The netlog now says which renderer each PC uses (Direct3D 9, Direct3D 9 on 12, or DXVK).

Bersia Map Forge (updated):
- New map sizes 200, 320, 400 and 520, and under "Big maps" 640, 800 and 1000. Big maps need Test 40 or later on every PC.
- The troop list warns when more than 70 troops start on the field (needs Test 40 or later, up to 255) and when there are more than 255.

From Test 39 - a sweep for desync causes in online battles (single player is unchanged):
- Found a big one: the game only works out a unit's animated skeleton (where its hands, weapons and so on are) when it is drawn on your screen, and units of the same model share one copy of it. Some battle moves read those positions anyway, so two PCs looking at different parts of the battlefield got different answers. In online battles every PC now works out the unit's own pose from the battle itself, whatever it is showing. This covers the Ogre hero's grab and throw (the cause of the Lucretia 2 desync), Bone Dragon shots, leaders, Lucretia, Morene, Leinhart and siege crews.
- The maths behind skeletons, turning, grabbing and launch points now gives exactly the same result on every processor (Intel and AMD could differ in the last digit). Drawing still uses the normal fast maths, so frame rates should not change.
- The netlog now records each PC's processor and whether the game runs on Windows or Wine/Proton.
- Please test: the Ogre hero in Lucretia co-op missions 2 and 3, and any normal online game - tell us if anything looks odd (a held unit in the wrong place, odd animations) or runs slower. If a game desyncs, send the netlogs from EVERY PC - they now record which part of the game moved or turned each unit just before it.

From Test 38 (thanks Beedle for the Lucretia co-op reports):
- Lucretia co-op mission 1: fixed the desync at the dragon tomb. The tomb cut-scene waited for the hero to reach the tomb AND for the camera to be looking at it - and each PC checks its own camera, so it could start on one PC and not the other. In online battles it now starts when the hero reaches the tomb, on every PC. Single player is unchanged. No other mission uses that camera check.
- Lucretia co-op missions 2 and 3 still desync for now. Both logs show the same thing: the Ogre hero ends up a tiny bit apart on the two PCs right as he starts certain moves (the scorpions are not the cause). Please try:
  1. Lucretia 3 co-op with player 2 on a **different hero** (not the Ogre).
  2. The **Ogre** hero in one of the normal Heroes co-op missions.
- If a game desyncs, please send the netlogs from EVERY PC. The netlog now also records which part of the game moved each unit just before the desync, so the next Ogre log should show exactly what goes wrong.

From Test 37:
- **Missions** - a new mode in Create Game, after Co-op, for custom missions made in Bersia Map Forge. Every player is on one side against the computer; the map's own triggers decide the win ("Mission complete") or the loss ("Mission failed"), and if everyone is wiped out it is a loss. The number of players is the number of human slots the map has. Re-Spawn stays in the lobby options. No Invasion wave rules or variants.
- Each mode now lists only its own maps: Versus the Versus maps (built-in and custom), Invasion the Invasion maps (Ruin, Ice Storm, Plains and custom maps with waves), Missions the custom missions.
- Fixed: opening the lobby with any custom map switched the mode back to Versus and the players to 2 (custom Invasion lobbies showed "Versus").
- Custom map names are shorter and no longer run over the other words: "Custom: 67_Camp_Ambush_Custom" now shows as "Camp Ambush Custom".
- Versus maps can have objectives the sides fight over: a map's trigger can make one player's side win (e.g. the first side to reach an area).
- The lobby's players now take a map's human slots in order, wherever they are in the map (e.g. players in slots 1-2 and 6-8, the computer in 3-5).
- **Invasion reward troops (default Invasion only, not the variants).** Ruin and Ice Storm have always had bonus support troops waiting for each player (Longbows, Dark Elf Archers, Cavalry Archers, Storm Riders, Bomber Wings, on Ruin also Dirigibles and Black Wyverns), earned by wiping out enemy troops - but the PC game never counted the kills, so they never came. Now every enemy troop you wipe out earns reward points, and between waves (during the countdown) a reward troop joins you each time you pass 200, 300, 400 ... points - up to 9 per player (players 4-6 have none in these maps). The host's PC decides every kill and tells every PC on the same turn, so all PCs agree. Your army's levelling is unchanged. Please tell us if a reward troop joins you, and send the netlogs from EVERY PC if a game desyncs (the netlog shows each reward kill).

Bersia Map Forge (updated):
- Triggers page: a "Custom mission" box (a map with computer enemies that gets triggers ticks it by itself; untick it to keep a Versus map). New action "A player's side wins (Versus)" and a "Capture the objective (Versus)" template. "Check these" warns when "Mission complete" is used on a Versus map (it would make every side win) and when a mission has nothing that wins it.
- Sides and spawn areas: "Human players" (1-6) on any map without waves, also maps with computer sides; every side says clearly what it is ("human, lobby seat 2", "computer enemy", and on Ruin / Ice Storm "holds reward troops").

From Test 36 - story maps:
- Custom maps can now have their own story lines. Map makers write them in Bersia Map Forge (below), and they are saved inside the map, so everyone who downloads the map gets them. They show in the game's normal message box with a character portrait, for long enough to read. They have no voice.
- Dialogue stays in step on every PC in all online battles, not only in co-op. The host's PC decides when each line is over, so a story map's next events happen at the same moment for everyone.
- Please test: a story line showing and staying long enough to read, and dialogue with 2 or 3 players without desyncs. If it desyncs, send the netlogs from EVERY PC.

Bersia Map Forge (updated, thanks Nokinsu for the wish list):
- New **Triggers** page (button next to Waves) for dialogue, reinforcements, ambushes and your own win or lose rules, on any map. A trigger waits until all its conditions are true, then runs its actions in order. There are 51 conditions and 121 actions. Ones that would play differently on each PC online (camera scenes, "selected troop", cut-scene skipping) are not offered. Start from a template: opening words, reinforcements arrive, ambush, win when the boss falls, win when every enemy is beaten, hold out for 10 minutes, reach the goal, lose if a protected troop falls, story step counter. Type story lines right under "Character says a line". Story lines need Test 36 or later on every PC.
- Spawn areas: every corner of every area can be dragged to resize it, without selecting the area first, and corners now win over a troop standing close by.
- New **Grass** tool: paints grass, reeds and small bushes, like the tree tool. They don't hide troops, but fire spreads through them. Tick "Remove grass instead" to paint it away.
- "+ troop" in Waves now opens a search panel with categories, instead of one long list.
- Props can float or stand on other props: "Above ground" when placing a prop, "Stack on the prop already there" (needs Game look), and an "Above ground" box (or Page Up / Page Down) for selected props. Heights are kept when you reshape the ground.

From Test 35:
- Invasion: the battle now ends once every player has been beaten. Before, a beaten hero could still count as "fighting", so everyone was left watching until someone quit.
- Roguelike Hero: reinforcements now level up with every wave. They arrived at the right level but then stayed there (e.g. a Dark Elf Archer still level 1 at wave 8).
- Randomiser: a fresh roll every wave. Ruin and IceStorm bring the same troop back over several waves (e.g. waves 2-7), so whatever it became stayed for all of them - like a Swamp Mammoth turning up every wave. Each wave now gets its own copy of that troop with its own random kind. The battle has more troops to load, so tell us if loading or the frame rate gets worse.
- Invasion: fixed a desync. When a computer troop used an ability (Elemental Boost, elementals and so on), the hit could land on a different turn on each PC. Ability hits in Invasion now come from the host's PC, as they already do in co-op. Versus is unchanged.
- Achievement pop-up: the words now show. The heading, name and description are now drawn as part of the pop-up's own picture.
- A hero's weapon (e.g. Ellen's sword) should no longer vanish part way through a battle. An animation could put an empty model in place of what the hero was holding.
- If a game desyncs, please send the netlogs from EVERY PC. The netlog now records each Bone Dragon shot that hits and each ability hit, with the turn, so the logs show where the PCs went apart.

From Test 34:
- Fixed a crash while loading a battle with the Dwarf, Elf Warrior, Dark Elf Guard, Lich, Ogre or Encablossa troops (e.g. Ruin on Roguelike Hero). The game looked up these troops' sounds past the end of its own list and could get a nonsense value, depending on what was in memory. They now use the sounds of the troop they are based on. Thanks milkguy.
- Custom Invasion maps (thanks Nokinsu for Camp Ambush):
  - The battle is won once the last wave in the map's groups is beaten. A map with 20 waves of groups no longer runs on with empty waves (the waves count came from the IceStorm script the map was made from).
  - Every wave troop now arrives. The game only brought troops numbered below 230 into a wave, and only troops below 200 counted when it checked that a wave was beaten - so on maps with many troops whole groups never came, and the next wave started while troops from the last one were still fighting. Both limits are lifted in online Invasion. Maps with lots of troops will play as their makers designed them, so expect them to be harder.
- Achievement pop-up: the words now start to the right of the badge. If the words still don't show, please send the netlog - it now records what the pop-up needs to draw them.
- Invasion: the netlog now lists each player's 4th unit every 900 turns, to find out why they sometimes can't move. If it happens, please send the netlogs from both PCs.

Bersia Map Forge (updated):
- Number of waves now shows and sets how many waves the battle really has (Ruin and IceStorm: 29). If your groups stop earlier, the Check these box offers "Make it N waves".
- New troops get numbers below 200, so they come in their waves in every version of the game. Maps with troops numbered 200 or more get a warning and a "Give them ids below 200" button.
- "Most enemy troops out at once" explained correctly: if a wave has more troops than that, the rest of that wave never arrive.

From Test 32:
- Co-op Kendal 16: the mission can now be finished. Only the Bone Dragon can hurt the giant Encablossa (the same as in Crusaders), but in Heroes the dragon's side didn't count the Encablossa as an enemy, so the dragon just sat there and the Encablossa's health never moved. The dragon now attacks it, and the cut-scene follows. You don't need to attack the Encablossa yourself - once the cut-scene has played, take the Battaloon to the marked area.

From Test 31 (not released on its own):
- Co-op: fewer lost orders in big fights. Lots of heals and spell hits at once (Curatio, Encablossa Spitters freezing whole troops) could fill a turn's orders, so the players' own commands that turn were lost (e.g. the Battaloon "just sitting there"). Heals and hits now take far less room, and some room is always kept free for the players' own commands.

From Test 30:
- The Dwarf, Elf Warrior, Dark Elf Guard, Lich, Ogre and the four Encablossa jobs now have their own picture next to their job description (they showed the job they were based on, or nothing for the Encablossa).
- Co-op: using an officer's ability (e.g. Kendal's Duane or Thomas) put the players out of sync. The ability was started at each PC's own hero, so on player 2's PC it began at the wrong hero. A player's officers now always act around their own hero, the same on every PC.

From Test 29 (thanks to Dr.dray's decompiled game code):
- Co-op: player 2 now sees the enemy officer's red HP bar while player 1's hero is in the fight too. Player 1's side of the game used up each hit before player 2's side could read it.
- Online battles stay in sync in more cases:
  - Officers and troop leaders used to react to "the player" - in an online game that was a different hero on each PC (officers charging a hero, leaders pulling a soldier in front of them). They now react to the nearest hero, the same on every PC.
  - Enemy AI that wakes up when it is seen on the minimap now checks the same side on every PC.
  - Cavalry charge knock-backs and hero knock-downs (e.g. Rupert's grab) no longer depend on each PC's camera.
- Single player plays exactly as before.

From Test 28 (Roguelike Hero):
- The hero's Scout is no longer given as a Reinforcement. It was being switched on as if it were a held-back troop, which is why it appeared off the map.
- Reinforcements now arrive at the same level as your hero (including "+3 levels" cards and your upgrades), not at level 1.
- Your hero's SP maximum now goes up as the hero levels during the waves (it stayed where it started before).
- This should also stop Orc Axemen standing still: they brace when enemy cavalry is close, and the Scout parked off the map near their entry point kept them braced.

From Test 27:
- Co-op: Curatio and other healing spells now heal every troop fully. A big cast (lots of troops in reach) used to overflow the turn's orders, so some heals - and sometimes other orders that turn - were lost on both PCs, leaving troops stuck at 70-80% health.

From Test 26:
- Fixed the second crash when an achievement is unlocked during a battle (e.g. "Unbreakable Wall" at wave 17 on Ruin). Test 24 fixed the pop-up's picture; this fixes its text. The same pop-up is used for every achievement.

From Test 25:
- Co-op: player 2 now sees an enemy officer's red HP bar while fighting it, also after player 1's hero joins the fight (it used to disappear for player 2).

Launcher 1.0.6:
- Fixed "Launcher 1.0.5 available - click to update" showing again and again. Update once more to 1.0.6 and it goes away.

From Test 24:
- Fixed a crash for every player when an achievement was unlocked during a battle (e.g. "Hold the Line" in Invasion). The achievement pop-up now shows without crashing.

From Test 23:
- Co-op Kendal 14: the Encablossa now keep coming back until the count runs out. Before, each one came back only once, so with two players they ran out with 200+ seconds left.
- Co-op Kendal 17 and Regnier 14 (the final missions inside Encablossa): your army was set far too low, about level 12-16 against level 33 Encablossa, because the stalks were counted as enemy troops when working out the levels. The army is now about level 35 (hero 37) against Encablossa at 40, and the stalks keep their original level.
- Kendal 15 (the run to the city) is unchanged: those Encablossa hit very hard in the original game too, so keep running.

From Test 22:
- Fixed two crashes when a player has no troop on the field (the game now carries on instead of closing).

Bersia Map Forge (updated):
- Fixed troops getting stuck at broken castle walls, walking left and right. Map Forge laid the troops' route map over Block next to broken walls, so troops were sent into ground they can't cross. The route map now stays off Block there, and gaps in castle walls stay open as passages. Re-export your map to get the fix.
- Orc Sappers are no longer offered as a new troop.
- Fixed "Start the waves from scratch" making the new troops fight for the players on maps with an allied computer player (like IceStorm). New troops now always go to the enemy. Maps already made this way show a "Make them enemies" button on the Waves page.
- Every AI number of an Invasion map (1-14 and 51-56) can now be picked for a group, with a short description, without opening the AI file.
- The sides list now shows a computer player on your team as "computer, your side" instead of "enemy AI".

From Test 21:
- Fixed a crash in Invasion with the Randomiser on (both players crashed at wave 5 on IceStorm). The Randomiser could turn an enemy troop into Orc Sappers, which crashed on a map that never had them. Orc Sappers are no longer picked (Sappers and PyroTechs were already left out). Sappers that a map places itself, like Ruin's, are not affected.
- Randomiser: enemy troops a map has on the field from the start without a wave now become troops that hold a spot (archers, mortars, ballistas, catapults, scorpions, Encablossa Spitters). IceStorm and Ruin have none, so nothing changes there. The golems and wraiths that stood still are still being looked into: if it happens again, please send KUF_netlog.txt (it now lists elementals with their position).
- Randomiser: troops that change kind now also take the new kind's race, so elementals, orcs, undead and so on walk, heal and get targeted like they should.
- Fixed a crash when closing the game after an online battle.
- Custom maps: when a player downloads the host's custom map, the minimap picture now comes with it (it was white before).
- KUF_netlog.txt now also lists elementals and sapper troops that are standing around, with where they are.

Bersia Map Forge (from Test 21):
- Waves can be made from scratch without borrowing from other maps. "+ troop" → "New troop" lists every troop kind of the game, sorted into Bows, Foot, Horse, Air, Siege & support and Monsters & elementals - including Battaloons, PyroTechs, the dark elementals and the Dwarf, Elf Warrior, Dark Elf Guard, Lich and Ogre.
- "Start the waves from scratch" clears every wave group and its troops and leaves one empty group for wave 1.
- "Turn it into…" also lists every kind, and a troop keeps the place it arrives at when you change its kind.
- Sappers, PyroTechs and Orc Sappers are marked as work troops that don't attack.

From Test 20 (not released on its own):
- Multiplayer and custom army files are saved more safely: the game writes a new copy first and only then swaps it in, keeping the previous one as a .bak. If an army file is broken, the .bak is loaded instead, and a file that could not be read is never saved over with empty armies.

R18. Co-op Kendal 16: wait for the Bone Dragon to attack the giant Encablossa. Does its health go down and the cut-scene play? Then finish with the Battaloon and the summoning area. Does Kendal 17 load? If not, send KUF_netlog.txt from BOTH players.
R17. Co-op big fights (Curatio with many troops, Encablossa Spitters): do all your commands still work? If any are ignored, send KUF_netlog.txt from BOTH players.
R15. Co-op Kendal missions: use Duane's and Thomas's officer abilities (and other officers' abilities). Does it stay in sync? If not, send KUF_netlog.txt from BOTH players.
R16. Open the job tree for the Dwarf, Elf Warrior, Dark Elf Guard, Lich, Ogre and an Encablossa troop. Does each show its own picture next to the description?
R14. Co-op missions with officers and cavalry: does it stay in sync? As player 2, do you see the officer's red HP bar while both heroes fight it? If it goes out of sync, send KUF_netlog.txt from BOTH players.
R13. Roguelike Hero: pick Reinforcement cards a few waves in. Do the new troops arrive at your hero's level, with no Scout? Does your SP bar get bigger as you level? Do the Orc Axemen keep coming at you? If any troops stand still, send KUF_netlog.txt.
R12. Co-op: cast Curatio with many troops in reach (e.g. Ellen 2). Do all troops heal back to full?
R11. Co-op as player 2: fight an enemy officer together with player 1. Does player 2 keep seeing its red HP bar?
R10. Unlock an achievement in a battle. Does the pop-up show without a crash?
R8. Co-op Kendal 14: do the Encablossa keep coming until the count ends, and does the mission still finish?
R9. Co-op Kendal 17 / Regnier 14: are your troops around level 35 now, and can the stalks be destroyed as normal?
R1. Play Invasion with the Randomiser on (IceStorm and Ruin). Does it get past wave 5 without crashing?
R2. Do the enemy waves all come at you? If any (e.g. Golems or Wraiths) stand still, send KUF_netlog.txt.
R3. Join a game on a custom map you don't have. Does the minimap show after the download?
R4. Close the game after an online battle. Does it close without a crash?
R5. Do your armies save and load as before? Does it stay in sync with two or more players? If not, send KUF_netlog.txt from ALL players.
R6. Map Forge: start an Invasion map's waves from scratch with New troop kinds and play it. Do all the kinds show up and fight?
R7. Custom maps with castle walls (re-exported with the new Map Forge): do troops get through the gaps in broken walls without getting stuck?

From Test 19:
- Enemy troops no longer spin on the spot near walls. The enemy AI never sends a troop straight to its target: every fraction of a second it orders a short move along the straight line towards it. With a wall in between, that point lands behind or inside the wall, and the troop was sent to this side, then the far side, then this side again. Now, when a wall is in the way, the troop is sent to its real target and finds its way round. On open ground nothing changes.
- Covers every kind of move the Invasion waves use (engage, follow, cavalry charge, cavalry archers).
- Only Versus and Invasion battles on maps with a navigation file change. Co-op plays as before.

Bersia Map Forge (updated):
- Rocks and buildings now mark the spot they stand on as a soft obstacle that soldiers step round, as the game's own maps do. Before, it was a hard spot that threw soldiers back when they touched it. Older maps are fixed when you export them again.

S1. Play Nokinsu's 67_Camp_Ambush_Custom in Invasion. Do the enemy troops come round the walls and the water to you, without spinning on the spot?
S2. Does Invasion on a game map without walls (e.g. Ruin) play the same as before?
S3. Does it stay in sync with two or more players? If not, send KUF_netlog.txt from ALL players.

From Test 18:
- Enemies no longer stand at a wall turning on the spot. When a troop was given an order close to its last one, the game skipped planning a route and sent it straight at its target; at the first wall it counted itself as arrived, got the same order again, and so on. Now a troop always plans a route round the walls when it gets an order and has none in progress.
- KUF_netlog.txt: the "map files" line showed a cut-off file name on long install paths, so it said "navigation mesh none" even when the file was there (thanks Keaton). Fixed.
- KUF_netlog.txt now also says whether the game itself loaded the map's navigation mesh ("navigation mesh in this battle: loaded" or "none"), about a second into the battle.

From Test 17:
- Test 16's route fix and Test 15's enemy-hero removal now also work in a battle you play on your own from the multiplayer menu (Test 16 only did it with two or more players).
- KUF_netlog.txt now says when a battle is played alone and whether the map has a navigation file.

From Test 16:
- Troops find their way round walls and cliffs on maps with Block marks. Before, a troop only planned its route when it got a new order, then chased its enemy in a straight line and got stuck on walls (or spun on the spot). Now a moving troop plans its route again once a second.
- Only Versus and Invasion battles on maps with a navigation file (.nav) change. Co-op plays as before.

W1. Play Nokinsu's 67_Camp_Ambush_Custom (or any Map Forge map with walls) in Invasion, alone or with others. Do the enemy waves find their way round the walls to you instead of getting stuck or spinning?
W2. Does the battle run as smoothly as before with lots of troops on the field?
W3. Does it stay in sync with two or more players? If not, send KUF_netlog.txt from ALL players.

From Test 15:
- Invasion: enemy heroes now really show up. The game wipes the leader of every computer troop when a network battle loads, and that also wiped the heroes the Randomiser added in Test 11. Troops led by one of the 11 heroes now keep their hero. All other enemy troops still have no leader, as before.
- Invasion maps can have their own enemy heroes. In Bersia Map Forge, Waves page, "Led by" puts a hero at the head of an enemy foot troop.
- Enemy heroes from the map are taken off the field 10 seconds after being knocked out, the same as the Randomiser's.

Bersia Map Forge (updated):
- Waves page: "Led by" column for enemy foot troops (needs Test 15 in the game).
- Block marks now stop every troop, including the ones you lead. Maps painted with the older Block tool show a "Make them solid for everyone" button under Block.
- "Block round them" (Select props): makes tents, walls, ruins and rocks solid in one click.
- Water is saved so the game draws it, and there is a warning when the river banks are drawn in a way the game can't use.
- Navigation: troops now keep a margin from Block marks, the way the game's own maps do it, so they don't get stuck or spin on the spot along walls.

E1. Play Invasion with the Randomiser on. Do enemy heroes show up now? KUF_netlog.txt lists each one ("led by hero character").
E2. Make an Invasion map in Map Forge with a hero under "Led by" and play it. Does the hero lead that troop and fight with its own attacks and specials?
E3. Knock an enemy hero down. Is it taken off the field after about 10 seconds, and does the wave still end normally?
E4. Do the other enemy troops look and behave as before? Does it stay in sync? If not, send KUF_netlog.txt from ALL players.

From Test 14:
- Achievements: 31 to unlock in bronze, silver and gold, all about the multiplayer modes - from "First Steps" (finish an online battle) to "Master of Heroes" (win with all 11 heroes) and "King of the Hill" (win a 6-player free-for-all).
- Each player's own PC counts their battles, wins, modes, hosting, heroes and more at the end of every online battle (win or loss; quits and spectating don't count).
- When you unlock one, a banner with its badge slides down at the top of the screen. Knocking out enemy heroes and surviving long Invasions unlock theirs during the battle.
- Your progress is saved in Documents\KUF2 Heroes\BFB_Achievements.dat.

Launcher 1.0.5 (updates itself):
- New ACHIEVEMENTS tab: every badge (locked ones greyed out), progress bars, the date each was unlocked and your totals.

A1. Finish an online battle (win or lose). Does the "First Steps" banner appear at the top? Does it look right and go away after a few seconds?
A2. Host a battle and finish it - "Open House". Win a Versus battle - "First Blood".
A3. Close the game and open the launcher's ACHIEVEMENTS tab. Are your unlocked badges there with today's date?
A4. Does everything stay in sync? If not, send KUF_netlog.txt from ALL players.

From Test 13:
- Two extra maps now come with the mod, found by Keaton in an old build of Heroes:
  - 9_Spiral: an Invasion map with its own ground.
  - 6_ToukenCliff: Touken Cliff for 6 players.
- They show in Create Game as "Custom: 9_Spiral" and "Custom: 6_ToukenCliff". Everyone on Test 13 already has them.
- The lobby now lists up to 32 custom maps (it was 8).

K1. Play 9_Spiral in Invasion. Does it load, do the waves arrive, and does it stay in sync?
K2. Play 6_ToukenCliff in Versus with as many players as you can. Does every start position work?

Bersia Map Forge (updated, works with any version):
- Sky and light: pick the sky for your map, with its light and fog, from the ones the game's own maps use. For a cave map, pick "Dark, no sky (cave)" (as in the cave missions). It needs the map's .stg open.

S1. Export a map with a different sky (for example the cave one) and play it. Does the sky change, and do the light and fog look right?

From Test 12:
- Co-op: when player 2's hero is knocked down (the "wiggle the stick to get up" state), player 2's camera no longer gets stuck following the host for the rest of the battle. It stays on player 2's own hero.
- Co-op: if all of player 2's troops are really beaten and player 2 is watching the host, the camera comes back to player 2's own troops as soon as player 2 has a fighting troop again.
- Invasion: fixed how Test 11 checks whether a knocked-out enemy hero has already been taken off the field, so it is not removed over and over.

C1. Play a co-op mission and let player 2's hero get knocked down. Does player 2's camera stay on their own hero, and does everything carry on normally after getting back up? Best tested where the hero is player 2's only troop.
C2. Does it stay in sync? If not, send KUF_netlog.txt from BOTH players.

From Test 11:
- Invasion Randomiser: about 1 in 12 of the enemy foot troops it makes now has a hero as leader, picked at random from all 11 (Ellen, Leinhart, Rupert, Morene, Cirith, Urukubarr, Walter, Gerald, Regnier, Kendal, Lucretia). They fight the way enemy heroes do in the campaign, with their own attacks and specials.
- An enemy hero that stays knocked down for 10 seconds is taken off the field. If its troop is in a later wave, it comes back then. Your own heroes are not affected.

R1. Play Invasion with the Randomiser on. Do enemy heroes show up, and does the battle load without crashing? KUF_netlog.txt lists every hero placed ("led by hero character").
R2. Knock an enemy hero down. Is it removed after about 10 seconds? Does the wave still end normally?
R3. Does it stay in sync with two or more players? If not, send KUF_netlog.txt from ALL players.
R4. How do the heroes feel - too strong, too weak, too many, too few?

From Test 10:
- Invasion maps: each wave group can now always arrive in the same spawn area (for example archers on a cliff top, cavalry on a flank). Set it in Bersia Map Forge, Waves page, "Arrives:" under each group. Without this setting troops arrive in a random area as before. Older versions ignore the setting.

Bersia Map Forge (updated, works with any version):
- Block now really stops troops. When you export, the editor makes a navigation file (.nav) from the red Block marks and puts it in the zip with the map. Copy it into Data\Mission\Live with the other map files. Players who join get it from the host automatically.
- Castle walls and gates placed in the editor stop troops on their own until they are broken or opened.
- Waves page: "Arrives:" setting for each group (needs Test 10 in the game).
- If the Waves page can't be shown for a map, it now says why instead of staying blank.

N1. Make a map with Block painted along a cliff (or round a hill top), export it and play it. Do troops stop at the Block marks and walk round them? KUF_netlog.txt should say "navigation mesh found" for the map.
N2. Does the map take noticeably longer to load than before? Does it stay in sync with two players?
N3. Invasion map: give one wave group a fixed area ("Arrives: Area ...") and play to that wave. Do all its troops arrive in that area?

From Test 9:
- Co-op: Curatio and other healing spells heal properly again. When a spell healed several troops at once, most of the heals were dropped (and any orders given at that same moment could be lost too).

H1. Play a co-op mission with a hero who has Curatio (or another healing spell) and heal hurt troops. Do they visibly heal? Does it stay in sync? If not, send KUF_netlog.txt from BOTH players.

From Test 8:
- Custom maps show up in Create Game: map files you put in the Live folder (for example from Bersia Map Forge) can now be picked for Versus and Invasion under their own names. Before, a custom map only worked if it was named after one of the game's own maps.
- Maps that use bridge props (with a modded prop table) should no longer crash the game. Not tested yet.

M1. Put a custom map (its .map, .stg and .dds files) in Data\Mission\Live, start Create Game and step through the maps for Versus and for Invasion. Does your map show up under its own name, and does the battle load on it?
M2. Play a whole game on the custom map with another player (both need the map files and Test 8). Does it stay in sync?

From Test 7:
- Co-op desync fix (Gerald 8 and others): officer spells that pick their own targets (Chilling Ice, Fire Ball, Meteor, Poison Needle and one more) now aim around the hero the officer belongs to on both PCs. Before, each PC aimed around its own player's hero, so player 2's officer spells could hit different units on each PC and put the game out of sync at once.
- Gerald 8 co-op: both players no longer get a stray 3rd unit on the far side of the map. It was a hidden marker the mission uses, not a real troop.

G3. Play Gerald 8 in co-op and use the officer assist with ice spells (and Fire Ball if you have it), as both host and player 2. Does it stay in sync? If not, send KUF_netlog.txt from BOTH players.
G4. Gerald 8: do both players start with only their real troops, next to each other?

From Test 6:
- Extra desync logging for co-op: it records every soldier of both players' armies, so a desync log now shows exactly which soldier went out of sync first and what it was doing. This is for the desync where your army drifts out of sync just after an enemy troop is wiped out (Gerald 7, Morene 2).

G1. Play any co-op missions as normal. If one goes OUT OF SYNC, send KUF_netlog.txt from BOTH players straight after the battle. Every log helps.
G2. Gerald 7 in co-op: fight the first orc group (it went out of sync there in Test 5). Send both logs if it does again.

From Test 5:
- Launcher 1.0.4: the MAP EDITOR tab always fetches the newest Bersia Map Forge, even when it is updated in the same release.
- Co-op desync fix (Leinhart 1): spells that hit units the moment they are cast, or while they last (Lightning Bolt, Electric Shock, Blizzard, Poison Needle, Shock Wave and others), are now worked out on the host's PC only and shared with player 2, like the other spell hits already were. Enemy officers cast these in co-op, which could put the game out of sync.
- More detail in the desync log.

C1. Play Leinhart 1 in co-op (two players) right through, and fight near enemy officers while they cast spells. Does it stay in sync? If it goes OUT OF SYNC, send KUF_netlog.txt from BOTH players straight after the battle.
C2. Play Morene 2 in co-op. Same as above.
C3. Do spells (yours and the enemy's) still hit and look right? Damage may land a fraction of a second after the effect.
C4. Enemy officers: is their red HP bar showing? If not, please send a screenshot.

From Test 4:
- Extra desync logging for co-op.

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
