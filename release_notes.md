**REQUIRED TESTS FOR v1.6.1 TEST 5** (Test 5 players can only play online with other Test 5 players - everyone needs to update)

The official version is **v1.6** - use that for normal games. This test build is v1.6 plus:

**Before installing, back up your saves** (the Documents\KUF2 Heroes folder).

New in v1.6.1 Test 5 (just run the new installer over Test 4, 3, 2, 1 or v1.6 - nothing to uninstall first). Map Forge, the Crusaders installer and launcher 1.0.9 are unchanged:
- **Regnier's Demon Plate** (thanks Shadow for the model): Regnier's look from Kingdom Under Fire 2 - spiked demon armour, horns and a hood in your team colour - as an armour item on Regnier's armour page in the Barracks. Equip it and he wears the new look; take it off for his classic one. It is only a look: his moves, attacks and stats are the same. E.Regnier keeps his own look.

Tests for Test 5:
T5-1. Equip "Regnier's Demon Plate" on Regnier in the Barracks: do the item picture, his Barracks picture and portrait show? Does he wear it in battle (solo and online, and does the other player see it)?
T5-2. Play a few battles with him: anything stretching, see-through or floating in his moves (attacks, specials, getting hit, victory)? Is his sword in his hand?
T5-3. Try several team colours: does the hood take the colour?
T5-4. Everything in the Test 4, Test 3, Test 2 and Test 1 lists below.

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
