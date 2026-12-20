# Dwarf Battle Tank (new unit, started 2026-12-18)

USER 2026-12-18 14:06: a new single-unit troop "Dwarf Battle Tank", the light side's ultimate siege weapon. Catapult's
wheels as the chassis, armour plating built on, cannon from the Battaloon; requirements Melee, Gunpowder, Ranged; fires a
straight cannon shot that arcs down and explodes with splash damage (like the bomber wing); impervious to ranged and melee
(spikes slowly hurt a troop meleeing it), very weak to Lightning, extra damage from Explosive (like the Swamp Mammoth).
The look must be an ORIGINAL dwarven design (the user's reference pictures are of a Games Workshop model - not copied).

AskUserQuestion answers (14:1x): fully sealed (no visible crew); upgrades from the Mortar; normal troop slot (not support);
available everywhere like the other new troops (MP, custom battles, single-player job tree).

## Feasibility spike (task 196) - decision

* Catapult class (K2Catapult / K2SiegeUnit, troop T_TYPE 5) REJECTED as the logic: the engine's HP is recomputed every update
  as the sum of its 6 crew's HP (K2SiegeUnit::vfunction2 0x5298B0) and the crew abandon it in melee (vfunction31 / 39). A sealed
  tank would need all of that patched out.
* CHOSEN: the Mortar's classes. Job base 13 (Mortar, T_TYPE 9 K2MortarTroop, the user's requirement set Melee + Gunpowder +
  Ranged is exactly the Mortar's), formation 1 x 1. Soldier = NEW character (eq.c nchars, next free row) with the mortar man's
  class (nch_case -> 12, K2MortarUnit, a K2MeleeUnit) and its own model: a new K2UnitJob row with the CATAPULT body type
  (C_CATAPULT.SAF, 28 bones incl. the wheel bones; new motions appended after the catapult's, catapult motions untouched)
  and a new mesh variant (look) of that body type = the tank hull + the catapult's wheels + the Battaloon's barrels.
* Shot: K2MortarUnitView::vfunction3 (0x855CC0), action 0x27 code 0x4B: cannon particle 0x7F + projectile launched by
  0x690840 at angle 0.785 rad (45 deg, [0x989194]) - random(10)/50. The tank: a flat angle (about 10 deg) for a straight shot
  that drops onto the target. Landing: K2MortarTroop::vfunction50 (0x4FD710) uniform blast radius 250 (damage = indirect attack
  x explosion %) - the tank gets a bigger radius.
* Damage taken: TroopInfo columns 14-23 (melee, ranged, frontal, explosion, fire, ice, lightning, holy, curse, earth); the
  Swamp Mammoth row 30 has melee 0, ranged 0, explosion 270. (Note eq.c 3293: past 100% resistance breaks immunity - 0 = immune.)
* Spikes: the troop-level melee formula uses TroopInfo direct attack (column 10); the tank's own melee damage IS the spikes
  (low direct attack). Its K2A melee slots play a short jolt, no weapon swing. To check in the emulator: what K2MortarUnit
  does in melee with no model3 (mortar men switch to a sword set, 0x22 / 0x23).
* To check: collision radius / spacing of a big single unit (CharInfo row copy of the mortar man; Battaloon / catapult sizes
  for reference), pathing on narrow maps, Barracks / portrait picture names (bfb_name), job tree spot near the Mortar.

## Concept feedback
* v1 (14:2x) USER 14:23: "amazing first concept"; wheels poked through the chassis - metallise them and keep them under the
  skirt. v2: hull skirt down to 56 (wheels show only below it), wheels moved in (x 196, front -190 / back 182 in the concept's
  Blender coords), front chamfer 70, catapult wheel texture desaturated / darkened to iron.
* Shot (USER 14:23): fired STRAIGHT out of the cannons, not the mortar's upward arc - "that's why I suggested the Battaloon's
  cannon shot". The Battaloon's own gun has no flying shell: K2BattaloonView (0x83CD80) plays effect 0x32 (explosion) AT the
  target in its attack actions (bombs only in 0x26 / 0x27). Plan: the mortar's projectile launched nearly flat (a few degrees),
  so it leaves the barrel straight and dips onto the target, with the Battaloon's flash / explosion effect and sound.
* USER 14:31: the flag should carry the emblem from the Battaloon / Bomber Wing ("made by the dwarves as well"). v3: the flag
  is a square flag UV-mapped to the winged emblem panel of C_HU_W1_Team.dds (texels x 2..60, y 1..58; the Battaloon's team
  textures C_HU_W1_Team(_1.._6) carry it in every team colour - the tank uses the same team texture set). The tall
  emblem (x 72..128, y 10..96) is the alternative for a hanging banner. Concept approved apart from this (14:31).
