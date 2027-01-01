**Map makers can now open and block ground with a trigger, and the lobby shows the right map.** Everybody in a game needs v3.5: it does not play together with older versions.

**New for map makers (Bersia Map Forge)**
- The trigger actions "Open an area" and "Block an area" now work. Open an area takes away the Block you painted there, and troops find the new way through. Block an area closes ground, and troops go round it.
- Paint the Block, draw an area over it, and use the action when the way should open. Rocks or other props standing there stay until you remove them with "Remove a prop".
- "Check paths" shows the map as at the start, or with everything opened.
- The map maker warns you when there is nothing to open in an area, when it is too narrow for a troop, or when it lies over a castle wall.
- Export your map again with the new map maker: older exports have no ways for troops through an area that opens later.

**Fixed**
- Lobby: whoever joined a game on a custom map saw "4P Colonock" and its picture, and two players too many. The page now shows the real map, its picture as soon as it has been downloaded, and any change the host makes.

<!-- test: The map in the lobby | Join a game on a custom map you do not have. Does the lobby show its name at once, and its picture after the download? Then let the host pick another map: does yours change too? -->
<!-- test: Open an area | Map Forge: Block across a path, an area over it, a trigger with "Open an area" after 30 seconds. Do troops go round before and straight through after? Send a report, also a good one -->
