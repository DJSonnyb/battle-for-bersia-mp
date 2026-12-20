# In-game map editor (USER 2026-12-01)
Entry: a 4th button "Map Editor" on the title's Multiplayer panel (now Play Online / Multiplayer Options / Back:
panel [menu+0x360], buttons +0x364/+0x368/+0x36C ids 0x2E/0x2F/0x30, texts set by the state-5 hook in make_kuf.py;
new controls can be made the way the Create Game form's are, 0x6E1E90 / 0x6E28B0).
Must do everything Map Forge does (with the game look, which in game is simply the engine), plus a free flying camera
(WASD + mouse, not tied to the ground). Output = the same .map/.stg/.dds files Map Forge exports (Data\Mission\Custom).

Phases (each a test build):
A. Button -> pick a map (built-in Live maps + custom) -> load it solo with no AI moving -> free camera
   (engine has an observer free-camera mode: K2Camera +0x176 set skips the automatic battle camera, 0x466910 / 0x491370;
   our editor drives eye / target itself each frame). HUD text: tool, position, height.
B. Props: place / move / rotate / delete with the mouse (ray onto the ground), live in the world; save the map
   (C port of core.js buildMap) + keep its .stg / .dds.
C. Ground: raise / lower / flatten / smooth / set height live (engine terrain buffers), paint tiles, block / forest marks.
D. Troop starts and spawn areas; waves stay in Map Forge.
E. Exit back to the menu; the map shows in the lobby as Custom: name.
