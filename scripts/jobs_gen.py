"""v93: custom jobs 56-60 - single source for net/jobs.inc (C) and the asm tables in make_kuf.py.
Ids 56.. are appended to the job tables at load time (sox_fopen in eq.c builds the SOX files with the extra rows)."""
import os as _os_; ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__))) + '/'   # repository root

import subprocess, struct, os
from PIL import Image
S = ROOT
# TroopInfo base-row columns (codex tables.md): 2 speed, 10 melee_attack, 13 unit_spacing, 14 dmg melee %, 15 range, 16 frontal,
# 17 explosion, 18 fire, 19 ice, 20 lightning, 21 holy, 22 curse, 23 earth, 25 soldier_hp, 27 cols, 28 rows, 29 hp/level
# eq: soldier equipment (USER 2026-11-17: the custom jobs use their own character's items, cosmetic in MP) = that character's
#     WorldMap_CharInfo row: item types for slot 0, slot 1, extra 1, extra 2, armour min, armour max (ItemTypeInfo rows, -1 none).
#     Jobs without eq keep their base job's WorldMap_TroopInfo row.
NEWJOBS = [
  # id, base, race start (tree), col,row, reqs [(skill,level)], soldier char, token, icon, name, desc, TroopInfo overrides
  # Test 58 (USER 2026-12-17 10:52: "give them the ability to use the war cry we gave to the maulers ... so that way Thane if he
  # chooses them has a way to not only heal his unit but buff their damage ... a trade off for no magic use"): ability War Cry (14)
  dict(id=56, base=4,  race=0x00, col=1, row=2, req=[(0,10),(2,5)], eq=(44,93,45,-1,50,50), ch=53, ab=(14,-1,-1,-1,-1), tok='J_Dwarf', icon='Dwarf', name='Dwarf',
       desc='Stout dwarven infantry. Slower than heavy infantry but much tougher, they hold the line against anything that reaches them.',
       ti={2:99, 10:12, 14:85, 20:130, 25:470, 27:5, 28:4, 29:23}),
  dict(id=57, base=5,  race=0x00, col=1, row=3, ln={4:71}, req=[(0,12),(12,5)], eq=(43,94,41,42,49,49), ch=45, tok='J_FElf', icon='Female_Elf', name='Elf Warrior',
       desc='Swift elven warriors. Faster than knights but lightly armoured, they wield the magic of the earth.',
       ti={2:130, 14:100, 15:90, 20:150, 23:75, 25:340, 27:5, 28:4, 29:17}),
  dict(id=58, base=21, race=0x12, col=3, row=1, req=[(0,10),(2,5)], eq=(69,95,71,72,78,78), ch=49, tok='J_DElfM', icon='Male_Dark_Elf', name='Dark Elf Guard',
       desc='Elite dark elf infantry. Fewer in number than the fighters, but each one is hardier and strikes harder.',
       ti={10:13, 25:400, 27:5, 28:3, 29:20}),
  dict(id=59, base=33, race=0x17, col=4, row=1, req=[(0,10),(13,5)], eq=(-1,76,-1,-1,-1,-1), ch=54, tok='J_Lich', icon='Lich', name='Lich',
       desc='Undead sorcerers who wield curses. Weak in close combat and vulnerable to holy magic such as Curatio.',
       ti={10:8, 14:110, 21:300, 22:0, 25:330, 27:5, 28:3, 29:17}),
  dict(id=60, base=27, race=0x17, col=1, row=0, req=[(0,20)], eq=(-1,82,-1,-1,-1,-1), ch=26, tok='J_Ogre', icon='Ogre', name='Ogre',
       desc='Huge, brutal ogres with great strength and endurance. Slow, and easy prey for archers and ballistae.',
       ti={2:95, 10:30, 13:1200, 14:70, 15:160, 17:150, 25:1200, 27:5, 28:2, 29:60}),
]
# Font2.dds spots (block aligned, transparent in the shipped and community Font2, outside every UV rect)
SPOTS = [(948,176),(960,224),(960,272),(964,376),(980,424)]
# ---- Heroes MP E build (USER 2026-11-07: Encablossa faction, kept out of the main build): KUF_ENCA=1 ----
ENCA = bool(os.environ.get('KUF_ENCA'))
# Encablossa tree: own job tree (race start marker 61 - make_kuf's enca_tr hook gives race 4 = Encablossa this range).
# Bases are the mission/Invasion rows (38 Encablossa, 40 Spitter, 55 Infested, 39 Flyer) - copies, so mission units are unchanged.
# TroopInfo skill columns: 30/31 skill1 id/rate(x10), 32/33 skill2.
ENCAJOBS = [
  dict(id=61, base=38, race=61, col=2, row=0, req=[], ch=39, tok='J_EncaBrood', icon='Enca_Brood', name='Encablossa',
       desc='Spawn of the Encablossa. Ferocious, fast-breeding creatures that tear into the enemy with claw and fang. Every Encablossa troop begins as a brood.',
       ti={27:4, 28:4}),
  dict(id=62, base=40, race=61, col=1, row=1, req=[(0,8)], ch=39, tok='J_EncaSpit', icon='Enca_Spitter', name='Enca Spitter',
       desc='Encablossa creatures that spit corrosive bile at range. Deadly behind a wall of brood, but fragile when caught up close.',
       ti={27:4, 28:4}),
  dict(id=63, base=55, race=61, col=2, row=1, req=[(0,15)], ch=63, tok='J_EncaInf', icon='Enca_Infested', name='Enca Infested',
       desc='Hosts swollen with the Encablossa spawn. Slower than the brood but far tougher, they crush anything in their path.',
       ti={27:4, 28:4}),
  dict(id=64, base=39, race=61, col=2, row=2, req=[(0,25)], ch=55, tok='J_EncaFly', icon='Enca_Flyer', name='Enca Flyer',
       desc='A winged horror that bombards troops below with caustic spawn. Very tough, but helpless against archers and ballistae.',
       ti={27:1, 28:1}),
]
ENCASPOTS = [(208,0),(208,44),(204,88),(768,444)]   # free in the shipped and community Font2, outside every UV / font rect
if ENCA: NEWJOBS = NEWJOBS + ENCAJOBS; SPOTS = SPOTS + ENCASPOTS
# ---- Test 51 (USER 2026-12-14): Elf Archer (renamed Elf Ranger, Melee 5, ice normal - see ELFJOBS) - "Base her stats on the Longbow but increase ranged Req to 20 - remove the weakness
# to lightning - make them resistant to Earth and ranged too (i want them to be overall stronger than longbows) But make them
# weak to melee and frontal - so for example a calvalry charge will hurt them quite abit - give them the same amount of units as
# a longbow". Soldiers: CharInfo 17 (Dark Elf Archer: C_ELF.SAF, C_ELF_ARCHER.K2A, sword set C_ELF_INFANTRY.K2A) in the light
# elf looks added to the Elf body type (looks 8-10, eq.c ea_variants; meshes scripts/tools/elf_gen.py). Longbow: melee 95, range
# 95, frontal 95, lightning 120, earth 150 -> 130 / 70 / 150 / 100 / 75; the rest (16 soldiers, HP, attack, ice 250) Longbow's.
# Requirements Melee 3 (Longbow's), Ranged 20. Tree: col 6 row 2, under the Ballista (USER; col 5 row 2 is on the PyroTech -> B.Wing link, col 4 row 3 on the corner of the B.Wing -> H.Cavalry link, 0x6E0760). Id 65 = after the
# Encablossa jobs, so this build needs KUF_ENCA (the main build sets it).
ELFJOBS = [
  # USER 2026-12-14 18:35: "change the name to Elf Ranger increase Melee to at least 5 - Reduce Ice damage to normal aswell"
  # Test 55 (USER 2026-12-15): "a mirror to the dark elf, elemental boost, perhaps tree of healing" (blue: mauler.c ht_*) + Fire at
  # Will (eq.c adds 10 to 65 anyway) - no Longbow Fire Arrow / Direct Arrow
  dict(id=65, base=1, race=0x00, col=5, row=0, ln={6:0, 2:10, 5:1}, req=[(0,5),(1,20)], ch=17, ab=(16,6,10,-1,-1), tok='J_ElfRanger', icon='Elf_Ranger', name='Elf Ranger',
       desc='Elven rangers of Arein. Hardier than longbowmen against arrows, ice and earth magic, but easily cut down in close combat and by charges.',
       # Test 55g (USER 2026-12-16, Iddy's video 13:33-14:56: the Elf Rangers hold their bows and never shoot): their soldiers are
       # Dark Elf Archers (character 17 = K2ElfArcherUnit, a melee unit that shoots from its own combat update), but the troop
       # had the Longbow's troop type 1 (the human archer troop, which drives K2ArcherUnit volleys) - nothing told the elves to
       # shoot. Troop type 13 = the Dark Elf Archer troop (TroopInfo column 1). The job-change category stays the Longbow's
       # (base / tbase 1: Longbows can still become Elf Rangers).
       # Test 55g (USER 2026-12-16: "they looked like they were overlapping ... like there was too many of them"): 16 soldiers (8 x 2)
       # = the Longbow's and the Dark Elf Archer's, but the Longbow's unit spacing 800 - the Dark Elf Archer troop (row 18) spaces
       # its (bigger) elves 1000. Column 13 -> 1000.
       # Test 58 (USER 2026-12-17: "the elf rangers ... spawn as 25 archers rather than the 16 this makes them way too powerful"):
       # no columns 27 / 28 here, so eq.c jobs_troops (which forces every custom job's formation on the army's troops) used its
       # default 5 x 5. Now the Longbow's 8 x 2 = 16.
       ti={1:13, 13:1000, 14:130, 15:70, 16:150, 19:100, 20:100, 23:75, 27:8, 28:2}),
]
ELFSPOTS = [(740,364)]   # the erased, never-used (TeamIndex1-6) cells of Font2: free in the shipped and community Font2
if ENCA: NEWJOBS = NEWJOBS + ELFJOBS; SPOTS = SPOTS + ELFSPOTS
# ---- Test 52 (USER 2026-12-14): Sand-Stalkers, orc archers of Hexter - "the opposite of the elf rangers - keep the standard Orc
# Heavy infantry stat spread in terms of resistances. Make them slightly more susceptible to ranged damage ... tougher in melee
# ... the ranged damage they do would be slightly less then other archers ... same as Heavy orc infantry with the melee req and
# 10 ranged"; tree spot A (col 1 row 3, under Orc H.Rider - no link line crosses it); 25 soldiers (5x5) "with the caveat that
# we need to reduce their range further perhaps to 5000".
# base 27 Orc Heavy: race (orc tree), voices, troop sounds, flying height, leader -> the orcs'; TroopInfo = Orc Heavy's row with
# troop type 1 (archer troop class), sight 2000 / range 5000 / min range 1500 (Archer 7000, D.Archer 6000), arrow attack 17
# (Archer 20, D.Archer 19), damage taken melee 80 (Orc Heavy 100) and ranged 115 (Orc Heavy 72), skills Melee 1.0 + Ranged 1.0
# per level; the rest (HP 400 +20, 5x5, speed 120, frontal 100, explosion 105, fire 80, ice 250, lightning / holy / curse 90,
# earth 75, melee attack 13) Orc Heavy's. tbase 0: the job-change type check (0x583F60) sees an archer (T_TYPE 1).
# Soldiers: CharInfo 9 (unused C_HU_JAVELINEER, no model) becomes the orc archer (eq.c ss_*): model = K2UnitJob 20
# [Test 53: a NEW character row 69 instead (eq.c nchars / ch_fopen) - row 9 is the javelineer's again]
# (C_ORC_ARCHER.K2A, Orc body - scripts/tools/orc_archer_gen.py), weapon switch to the orc infantry (25). Equipment: Dark Elf
# bow, orc axe, orc armour 32-34. Abilities: Enrage (orc), Fire Arrow (+ Fire at Will). Direct Arrow removed (USER 2026-12-15:
# "remove direct arrow from them as that could prove too powerful with 25 of them").
ORCJOBS = [
  dict(id=66, base=27, tbase=0, race=0x17, col=1, row=3, req=[(0,9),(1,10)], eq=(31,20,-1,-1,32,34), ab=(7,8,-1,-1,-1), ch=69,
       tok='J_SandStalker', icon='Sand_Stalker', name='Sand-Stalkers',
       desc='Orc archers of Hexter who stalk the dunes. Thick-hided enough to hold a melee, but their arrows fall short of true archers and they wilt under return fire.',
       ti={1:1, 6:2000, 7:5000, 8:1500, 11:17, 14:80, 15:115, 31:10, 32:1, 33:10}),
]
ORCSPOTS = [(980,468)]   # the last 44x44 cell free in the shipped and community Font2 (alpha 0, outside every UV / font / restored rect)
if ENCA: NEWJOBS = NEWJOBS + ORCJOBS; SPOTS = SPOTS + ORCSPOTS
# ---- Test 53 (USER 2026-12-15): Heavy Maulers - Iddy's idea, knights in Full Plate with Rupert's moves and a hammer. USER: "very
# strong in melee - high HP and defense (an equivalent to Ogres if you will) keep the general human weakness to lightning - a slight
# susceptibility to ranged attacks ... no spells ... War Cry ... 3 lines of 5 for 15 total"; tree spot B (col 1 row 0, human tree);
# name "Heavy Maulers", description "Hammer unit from Hironeiden trained by Rupert (then expand slightly)".
# base 5 Knight (race, voices, sounds, troop class, leader); equipment (USER 2026-12-15: Rupert's hammer looks in the barracks, no
# knight swords): weapon = item type 54 ITM_H_RUPERT_HAMMER (5 looks; mauler.c hm_mesh swaps each for its scaled copy), Full Plate
# 18 (A_HU_FL) armour; TroopInfo = the Knight's row with melee attack 13 -> 25 (Ogre 30 with fewer in
# contact), damage taken melee 90 -> 70 (Ogre's), ranged 72 -> 90 (USER 2026-12-15: 110 "too harsh ... if knights are 72% make
# the hammer unit take 90% (So a slight buff but not as strong against arrows as normal knights...)"), soldier HP
# 390 -> 800 (+20 -> +40 per level; 15 x 800 = 12000 = the Ogre troop's 10 x 1200), speed 110 -> 100, 5 x 3; lightning 300 and
# the rest the Knight's. Requirement Melee 18 (Knight 15, Ogre 20; USER confirmed 2026-12-15). Ability: War Cry only (AbilityInfo
# row 14, eq.c abil_fopen; net.c wc_*). Soldiers: new character 70 (eq.c nchars: Knight row 10 with model K2UnitJob 69 =
# C_HUMAN_MAULER.K2A, scripts/tools/mauler_gen.py), Full Plate look (3, 3). Icon: hammer (jobs/abil/make_maulers.py) at Font2
# (0,512) - the first cell of the bottom half added in Test 53 (eq.c tex_fix).
MAULERJOBS = [
  dict(id=67, base=5, race=0x00, col=1, row=0, ln={2:2}, req=[(0,18)], ab=(14,-1,-1,-1,-1), ch=70, lk=(3,3), eq=(54,-1,-1,-1,18,18),
       tok='J_HMauler', icon='Heavy_Mauler', name='Heavy Maulers',
       desc='Hammer unit from Hironeiden, trained by Rupert himself. Clad in full plate, they batter through enemy lines and hold their ground in any melee, though arrows and lightning still find the gaps.',
       # Test 55g (USER 2026-12-16: "add 1 more unit to make it 16, because they're showing up in rows of 4 ... there's a gap at
       # the back of one of the lines"): 5 x 3 = 15 -> 4 x 4 = 16 (soldier HP unchanged: troop total 12000 -> 12800).
       ti={2:100, 10:25, 14:70, 15:90, 25:800, 27:4, 28:4, 29:40}),
]
MAULERSPOTS = [(0,512)]   # Test 53: Font2 bottom half (y >= 512, made by tex_fix): free in every Font2
if ENCA: NEWJOBS = NEWJOBS + MAULERJOBS; SPOTS = SPOTS + MAULERSPOTS
# ---- Test 54 (USER 2026-12-15): the javelin troop restored - Javelineers, the game's own cut soldier character 9 (C_HU_JAVELINEER)
# on the archer class (scripts/tools/javelin_gen.py, net/orcarch.c, net/mauler.c). USER: "Skirmishers" (short range well under
# archers, hard-hitting throws, light armour, fast), "Draw a sword (game's plan)" in melee, 20 soldiers (5x4), human tree col 7 row 2
# (under the Catapult). base 0 Archer (archer troop type, voices, sounds); TroopInfo = the Archer's row with speed 130 -> 140,
# sight 2000 -> 2500, range 7000 -> 3500 (Sand-Stalkers 5000), min range 1500 -> 800, missile attack 20 -> 30 (Longbow 26), damage
# taken melee / ranged / frontal 100 -> 110, 5 x 4; HP 300 +15 and melee 12 the Archer's. Requirements Melee 3 + Ranged 8 (Longbow:
# Melee 3, Ranged 7) - USER confirmed 2026-12-15. Ability: Fire at Will. Equipment: spear item (type 5, its 2 looks become the javelin
# looks), light armour 15-16 (the Archer's range).
# USER 2026-12-19 20:06 (ArchNeo: "javelins work but dont know if the archer abilities are intended"): "Javelins shouldn't have
# archer abilities no" -> no abilities (was Fire at Will, the archers' toggle, whose icon art is Direct Arrow's; -1 = none, -2 would
# give the Archer's Fire Arrow / Direct Arrow).
JAVJOBS = [
  dict(id=68, base=0, race=0x00, col=6, row=2, req=[(0,3),(1,8)], ab=(-1,-1,-1,-1,-1), ch=9, lk=(0,1), eq=(5,-1,-1,-1,15,16),
       tok='J_Javelin', icon='Javelineer', name='Javelineers',
       desc='Skirmishers of Hironeiden armed with javelins. Quick on their feet and hard-hitting at close range, but lightly armoured - when the enemy closes in they draw their swords.',
       ti={2:140, 6:2500, 7:3500, 8:800, 11:30, 14:110, 15:110, 16:110, 27:5, 28:4}),
]
JAVSPOTS = [(44,512)]     # Test 54: Font2 bottom half, next to the Heavy Maulers' (0,512); War Cry icons are at y 560
if ENCA: NEWJOBS = NEWJOBS + JAVJOBS; SPOTS = SPOTS + JAVSPOTS
# ---- Test 55 (USER 2026-12-15): Spellswords - dark elf fighters with Lucretia's AI moveset and her two swords (scripts/tools/
# spellsword_gen.py). USER: "overall weaker melee damage ... but vastly increased speed, both movement and attack speed, elemental
# resistances, Elemental boost would be an enhanced version (let's call it Elemental Assault) ... a better modifier"; "let them have
# access to all dark elf fighter/knight looks - id say make their movement speed 160"; "Elemental boost id suggest 75% then I still
# want them to be able to fight in normal melee not just die without the buff and yes keep tree of healing since this is
# technically a caster melee unit"; "20 units is fine 4 rows of 5".
# base 20 D.Fighter (race, voices, sounds, melee class, leader); TroopInfo = the D.Fighter's row with speed 120 -> 160, melee
# attack 11 -> 10 (D.Knight 12; the attack speed in this game is the animation only - the troop's damage is the troop formula),
# fire / ice / lightning / holy / curse taken 90 -> 75, earth 250 -> 200 (still their weakness), 5 x 4; HP 350 +18, melee 100 /
# ranged 88 / frontal 100 taken the D.Fighter's. Abilities: Elemental Assault (AbilityInfo row 20, eq.c abil_fopen; mauler.c
# ea_mod +75 %) + Tree of Healing. Equipment: Lucretia's right / left swords (item types 85 / 86, five looks each) + the
# D.Fighter's armour range 35-36; looks: the Elf body's (D.Fighter / D.Knight + the elite looks 3-7). Soldiers: new character 71
# (eq.c nchars: D.Fighter row 18 with model K2UnitJob 70 = C_ELF_SPELLSWORD.K2A). Tree: dark elf tree col 3 row 2 (under the
# Dark Elf Guard; no link line crosses it). Requirements Melee 12 (D.Knight 7, Dark Elf Guard 10; USER
# confirmed 13:45) + any magic skill 5 (-2 = SkillInfo's "Elemental - Any Elemental"; USER 13:45: "force learning an element too ... at
# least 5 in an element"; net/mauler.c rq_*).
SWJOBS = [
  dict(id=69, base=20, race=0x12, col=3, row=2, req=[(0,12),(-2,5)], ab=(20,6,-1,-1,-1), ch=71, lk=(0,1), eq=(85,86,-1,-1,35,36),
       tok='J_Spellsword', icon='Spellsword', name='Spellswords',
       desc='Dark elf blade-dancers trained in Lucretia\'s twin-sword style. Fast on their feet and quick with their blades, they strike lighter than fighters but turn their magic into their swords with Elemental Assault.',
       ti={2:160, 10:10, 18:75, 19:75, 20:75, 21:75, 22:75, 23:200, 27:5, 28:4}),
]
SWSPOTS = [(88,512)]      # Test 55: Font2 bottom half, after the Javelineers' (44,512); Elemental Assault icons at (80,560) / (120,560)
if ENCA: NEWJOBS = NEWJOBS + SWJOBS; SPOTS = SPOTS + SWSPOTS
# ---- Test 55 (USER 2026-12-15 14:47, Iddy's request): Sergeant Spearmen - shield and short-spear infantry (scripts/tools/
# sergeant_gen.py). Iddy: "the same as a total war spearman, lower damage than sword, better resistance so last longer in battle,
# bonus vs large like scorpions and cavalry in melee. Dont need the formation"; bigger shields.
# base 2 Infantry (race, voices, sounds, melee class 0 - no Spearmen row formation, leader); TroopInfo = the Infantry's row with
# melee attack 10 -> 8 (H.Infantry 11, Spearmen 8), damage taken melee 100 -> 85, ranged 80 -> 60 (the big shields), frontal
# (charges) 100 -> 40 (set spears; Spearmen 25), soldier HP 360 -> 400 (+18 -> +20), speed 120 -> 115; 5 x 5 and the elements the
# Infantry's. In melee x1.5 against cavalry and large troops (net/mauler.c sg_bonus). Requirements Melee 8 + Frontal 5 (to confirm).
# Equipment: the spear item (type 5, its 2 looks -> short spears) + the shield item (type 1, 3 looks -> big round x2 / kite) +
# armour 15-17 (Infantry's and H.Infantry's); looks: the human body's. Soldiers: new character 72 (eq.c nchars: Infantry row 1
# with model K2UnitJob 71 = C_HUMAN_SERGEANT.K2A). Tree: human tree col 0 row 0 (top left, beside the Heavy Maulers; free, no
# link through it).
SGJOBS = [
  dict(id=70, base=2, race=0x00, col=0, row=0, ln={3:3}, req=[(0,8),(2,5)], ch=72, lk=(0,1), eq=(5,1,-1,-1,15,17),
       tok='J_Sergeant', icon='Sergeant_Spearman', name='Sergeant Spearmen',
       desc='Sergeants of Hironeiden with short spears and great shields. They strike lighter than swordsmen but hold the line far longer, and their set spears punish cavalry and great beasts.',
       ti={2:115, 10:8, 14:85, 15:60, 16:40, 25:400, 29:20}),
]
SGSPOTS = [(132,512)]     # Test 55: Font2 bottom half, after the Spellswords' (88,512)
if ENCA: NEWJOBS = NEWJOBS + SGJOBS; SPOTS = SPOTS + SGSPOTS
# ---- Arein High Knights (USER 2026-12-16 15:56: "a male elven unit based on the renders (sharing the same armor you're making now
# for the female elves) but copying geralds AI moveset (Arein High Knights would be there name)"; 18:07 AskUserQuestion: weapon "Both
# as Barracks choices", role "Elite heavy infantry", tree "Upgrade from Elf Warrior, 4x4", abilities "Elemental Boost, Tree of
# Healing (blue)").
# base 5 Knight (race, voices, sounds, melee class, leader) like the Elf Warrior; TroopInfo = the Knight's row with speed 110 -> 120
# (Elf Warrior 130), melee attack 13 -> 17 (Maulers 25), damage taken melee 90 -> 75, ranged 72 -> 70, frontal 100 -> 90, lightning
# 300 -> 150 (the Elf Warrior's), earth 150 -> 60 (Elf Warrior 75), soldier HP 390 -> 600 (+20 -> +30 per level), 4 x 4 (troop
# 9600; Knight 25 x 390 = 9750). Requirements Melee 18 + Earth 8 (Elf Warrior: Melee 12 + Earth 5; USER confirmed 2026-12-16 20:23). Abilities: Elemental Boost
# (16) + Tree of Healing (6, blue as the Elf Rangers': mauler.c ht_cast). Equipment: Gerald's sword item (type 51; eq.c gives the
# Arein greatsword as its first item) + the elf leader's armour (49, A_HL_EL, the Elf Warrior's), looks 3-5 = the Arein looks on
# the male elf (eq.c HK_KEY). Soldiers: new character 75 (eq.c nchars: Dark Elf Guard row 49 with model K2UnitJob 74 =
# C_ELF_HIGHKNIGHT.K2A - scripts/tools/highknight_gen.py). Tree: human tree col 1 row 4, under the Elf Warrior (free, no link
# line through it).
HKJOBS = [
  dict(id=71, base=5, race=0x00, col=1, row=4, ln={0:57}, req=[(0,18),(12,8)], ab=(16,6,-1,-1,-1), ch=75, lk=(3,5), eq=(51,-1,-1,-1,49,49),
       tok='J_AreinHK', icon='Arein_High_Knight', name='Arein High Knights',
       desc='The sworn knights of Arein, wielding elven greatswords in the style of Gerald himself. Heavily armoured and few in number, each one fights like a champion, and they call on the magic of the earth to aid them.',
       ti={2:120, 10:17, 14:75, 15:70, 16:90, 20:150, 23:60, 25:600, 27:4, 28:4, 29:30}),
]
HKSPOTS = [(176,512)]     # Font2 bottom half, after the Sergeant Spearmen's (132,512)
if ENCA: NEWJOBS = NEWJOBS + HKJOBS; SPOTS = SPOTS + HKSPOTS
# Dwarf Battle Tank (USER 2026-12-18 14:06: "a Single Unit troop designed to be the human side alliances ultimate siege weapon - it
# would take Melee, Gunpowder, and Ranged as its requirements similar to the battaloon ... impervious to ranged and melee (... spikes
# which slowly damage the enemy troop) but extremely weak to Lightning, and take extra damage from Explosive itself like the swamp
# mammoth does"; AskUserQuestion: upgrades from the Mortar, normal troop slot, everywhere). Base 13 Mortar (troop type 9
# K2MortarTroop, its voices, job-change category: Mortars become tanks); soldier = character 76 (eq.c nchars, net/tank.c). TroopInfo =
# the Mortar's row with: speed 115 -> 75 (Swamp Mammoth 70), turn 50 -> 20 (catapult), sight 2250 -> 3000, range 2000-10000 ->
# 800-9000, direct attack 18 -> 60 (the spikes, troop melee formula), indirect 31 -> 200 (one shell, blast radius 420 - tank.c;
# mortar 31 x 16 shells r 250, catapult 240 x 3 r 500), spacing 1000 -> 2500, damage taken melee 0, ranged 0, frontal 0, explosion
# 270 (the Swamp Mammoth's), fire / ice / holy / curse / earth 100, lightning 400; soldier speed 15 -> 11, HP 10000 + 500 / level
# (Battaloon / Swamp Mammoth), 1 x 1, skills Melee x0.5, Gunpowder x0.9, Ranged x0.3. Requirements Melee 12, Ranged 12,
# Gunpowder 15 (the Battaloon's 9 / 9 / 9 and more: the ultimate siege weapon). Tree: human tree col 4 row 4 (under the Mortar's
# column; col 4 row 3 is the corner of the B.Wing -> H.Cavalry link).
# Job tree layout (USER 2026-12-18 15:03, mock-up Job_tree_mockup_v2 sent 15:1x): Elf Ranger next to the Archer (col 5 row 0, on the old
# Archer - Sapper line: Archer - Elf Ranger - Sapper, + Longbow - Elf Ranger), the Javelineers under the Ballista (col 6 row 2), the
# Dwarf Battle Tank under the Catapult (col 7 row 2); new link lines Infantry - Heavy Mauler, Spearmen - Sergeant, Elf Warrior -
# Arein High Knights. ln = {direction: job} (JobInfo link slots 3-10 = N, NE, E, SE, S, SW, W, NW - the game's rows follow that
# order); the game's rows get the other ends in eq.c tl_fix (Archer E, Longbow NE, Infantry W, Spearmen NW, Sapper W).
TKJOBS = [
  dict(id=72, base=13, race=0x00, col=7, row=2, req=[(0,12),(1,12),(6,15)], ch=76,
       tok='J_DwarfTank', icon='Dwarf_Battle_Tank', name='Dwarf Battle Tank',
       desc='A dwarven war machine of riveted iron. Its twin cannons fire straight ahead and the shot bursts where it lands. Arrows and blades glance off its armour and its spikes wound anything that fights it up close, but lightning and explosives tear through it.',
       ti={2:75, 3:20, 6:3000, 7:9000, 8:800, 10:60, 11:200, 13:2500, 14:0, 15:0, 16:0, 17:270, 18:100, 20:400, 22:100, 23:100,
           24:11, 25:10000, 27:1, 28:1, 29:500, 31:5, 33:9, 35:3}),
]
TKSPOTS = [(220,512)]     # Font2 bottom half, after the Arein High Knights' (176,512)
if ENCA: NEWJOBS = NEWJOBS + TKJOBS; SPOTS = SPOTS + TKSPOTS
# ---- Dwarven Cannoneers (USER 2026-12-19 13:57 - 14:31; scripts/tools/cannoneer, net/cannoneer.c): the dwarf officer's hand
# cannon on the Mortar's classes (base 13: troop type 9 K2MortarTroop, the mortar man's unit class via character 77). "as they are
# standing units the projectile wouldn't have a high arc ... stats ... balanced like a mortar unit too so melee, gunpowder, teamwork
# ... gunpowder would increase the damage of the shells, teamwork is there for reload times. Weak to melee ... 1 handed axes ...
# Unit numbers maybe just half of the normal mortar troops ... individually they hit hard but their dps is roughly the same as
# the human mortar"; AskUserQuestion 14:2x: double damage per shot, range 3000, "a seperate job like the dwarf troop" (own spot,
# no upgrade line: col 6 row 3 under the Javelineers, between the Bomber Wing and the Battaloon - no link line crosses it),
# "Dwarven Cannoneers"; 14:31 Iddy's dwarf voice lines (make_kuf voicetab -> vt_dw).
# TroopInfo = the Mortar's row 13 with: speed 115 -> 105, sight 2250 -> 3000, range 2000-10000 -> 800-3000, direct 18 -> 15 (the
# axes), indirect 31 -> 62 (2 x a mortar shell: 8 soldiers do the Mortar's 16's damage), melee taken 80 -> 125 (weak to melee),
# ranged taken 100 -> 90, lightning taken 100 -> 130 (as the Dwarves), HP 400 -> 450, 4 x 2 (8), HP / level 20 -> 22, skills per
# level Melee .4 / Gunpowder .7 / Teamwork .3 (the Mortar's Ranged .3 -> Teamwork). Gunpowder's +37c/N indirect (mortar classes)
# needs nothing new; Teamwork's reload speed is net/cannoneer.c. Items: the Dwarves' axes / armour, no extra page (no two-handers).
CNJOBS = [
  dict(id=73, base=13, race=0x00, col=6, row=3, req=[(0,8),(6,10),(4,6)], ch=77, eq=(44,93,45,-1,50,50),
       tok='J_DwarfCannon', icon='Dwarven_Cannoneers', name='Dwarven Cannoneers',
       desc='Dwarves armed with hand cannons. Few in number, each shot is a heavy explosive blast fired straight at the enemy - but their range is short, and they are easy prey in close combat, where they fight with their axes.',
       ti={2:105, 6:3000, 7:3000, 8:800, 10:15, 11:62, 14:125, 15:90, 20:130, 25:450, 27:4, 28:2, 29:22,
           30:0, 31:4, 32:6, 33:7, 34:4, 35:3}),
]
CNSPOTS = [(264,512)]     # Font2 bottom half, after the tank's (220,512)
if ENCA: NEWJOBS = NEWJOBS + CNJOBS; SPOTS = SPOTS + CNSPOTS
# ---- Scorpion Catapult (USER 2026-12-19 20:52 - 2026-12-20 09:18; scripts/tools/scorpcat, net/scorpcat.c): an orc catapult with a
# winch orc on the Scorpion's back. Stats approved 2026-12-20 06:59: 2 per troop; HP 1400 +70 / level; speed 85; turn 20; sight
# 2500; range 1500-10000; melee (direct) 250; boulder (indirect) 200, blast r 450 (scorpcat.c); damage taken melee 50 / ranged 25 /
# frontal 100 / explosion 270 / fire 250 / ice 180 / lightning 80 / holy 80 / curse 80 / earth 0; requirements Melee 6, Teamwork 9,
# Taming 6; keeps Shock Wave (+ Fire at Will, the Mortar classes' own). Base 29 = the Scorpion: orc race, the Scorpion's voices /
# troop sounds, its job-change type (Scorpions become Scorpion Catapults and back), its row for everything not overridden; troop
# type 9 (K2MortarTroop: the firing) and the Mortar's columns 5 / 26; soldiers = character 79 (eq.c nchars: K2MortarUnit, the
# Scorpion's CharInfo row 30 + K2UnitJob 78). Skills per level: the Scorpion's (Melee .6, Teamwork .2, Taming .6). Tree (USER
# 09:18): orc col 3 row 2 (the Scorpion's old spot - the Sapper and Scorpion move up a row, eq.c tl_fix), N Scorpion, S Mammoth.
SCJOBS = [
  dict(id=74, base=29, race=0x17, col=3, row=2, ln={0:29, 4:30}, req=[(0,6),(4,9),(7,6)], ab=(15,10,-1,-1,-1), ch=79,
       tok='J_ScorpCat', icon='Scorpion_Catapult', name='Scorpion Catapult',
       desc='A giant scorpion with an orc catapult on its back and an orc on the winch. It hurls boulders that burst among the enemy from long range, and up close it fights with claw and sting. Arrows barely scratch its shell, but fire and ice hurt it badly.',
       ti={1:9, 2:85, 3:20, 5:150, 6:2500, 7:10000, 8:1500, 10:250, 11:200, 14:50, 15:25, 16:100, 17:270, 18:250, 19:180, 20:80,
           21:80, 22:80, 23:0, 25:1400, 26:0, 27:2, 28:1, 29:70, 13:2200}),   # 64i (USER 12:11 "they need abit more spacing"): spacing 2200 (the Scorpion's 1500), no placement jitter (was 20)
]
SCSPOTS = [(308,512)]     # Font2 bottom half, after the Cannoneers' (264,512)
if ENCA: NEWJOBS = NEWJOBS + SCJOBS; SPOTS = SPOTS + SCSPOTS
for _k, _j in enumerate(NEWJOBS): assert _j['id'] == 56 + _k, (_j['id'], _k)   # tree_ext / jobsold index by position
def dxt5(icon, sz=44):
    im = Image.open(S+'jobs/icons/%s.png'%icon).convert('RGBA')
    c = Image.new('RGBA', (sz,sz), (0,0,0,0)); c.paste(im, (0,0)); p = S+'jobs/build/%s%d.png'%(icon,sz); c.save(p)
    d = S+'jobs/build/%s%d.dds'%(icon,sz)
    subprocess.run(['convert', p, '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=0', d], check=True)
    nb = (sz//4)**2
    b = open(d,'rb').read(); assert b[84:88]==b'DXT5' and len(b)==128+nb*16, (icon, len(b))
    # v1.2E: packed 10 bytes per 4x4 block (u16 opaque mask + DXT colour block; the icons' alpha is only 0 / 255) - 9 icons fit .kjb
    out = b''
    for k in range(nb):
        blk = b[128+k*16:128+k*16+16]; a0, a1 = blk[0], blk[1]; bits = int.from_bytes(blk[2:8], 'little')
        pal = [a0, a1] + ([((6-i)*a0+(i)*a1)//6 for i in range(1,7)] if a0 > a1 else [((4-i)*a0+i*a1)//4 for i in range(1,5)]+[0,255])
        m = 0
        for t in range(16):
            if pal[(bits >> (3*t)) & 7] >= 128: m |= 1 << t
        out += struct.pack('<H', m) + blk[8:16]
    return out
def gen():
    # Test 64i (2026-12-20 menu crash): the game copies these texts into FIXED fields - WorldMap_TroopInfo_<LANG> (FUN_007a8af0,
    # 0x140-byte record: name 0x40, description 0x100) and TroopInfo_<LANG> - a longer text overflowed the table's heap block
    # (64g's 258-character Scorpion Catapult description: heap corruption the moment Troop / Hero Battle reloaded the tables).
    for j in NEWJOBS:
        assert len(j['name'].encode('latin1')) <= 18, ('job name too long', j['id'], j['name'])
        assert len(j['desc'].encode('latin1')) <= 255, ('job description too long (the game keeps 255)', j['id'], len(j['desc']))
    o = ['/* generated by scripts/jobs_gen.py */', '#define NJOB %d'%len(NEWJOBS), '#define JOB0 56']
    o.append("static struct njob { int id, base, race, col, row, req[6], ch, ux, uy; const char *tok, *name, *desc; signed char ln[8]; } njobs[NJOB] __attribute__((section(\".ktext_d\"))) = {   /* Test 54: in the overflow data (.rodata full) */")
    for k,j in enumerate(NEWJOBS):
        r = (j['req']+[(-1,-1)]*3)[:3]; ti = sorted(j['ti'].items())
        ln = [j.get('ln', {}).get(d_, -1) for d_ in range(8)]
        o.append(' { %d,%d,%d,%d,%d,{%s},%d,%d,%d,"(%s)","%s","%s",{%s} },'%(j['id'],j['base'],j['race'],j['col'],j['row'],
                 ','.join('%d,%d'%x for x in r),j['ch'],SPOTS[k][0],SPOTS[k][1],j['tok'],j['name'],j['desc'],','.join(map(str,ln))))
    o.append('};')
    # USER 2026-12-19 (Dwarven Cannoneers: kuf.bin hit 0x8000 again): the base / type-base job of each new job, read by make_kuf's
    # jmap_eax / jtmap_eax (were the asm tables jbase / jtbase in kuf.bin)
    o.append('int njob_base[NJOB] __attribute__((used, section(".ktext_d"))) = { %s };' % ','.join(str(j['base']) for j in NEWJOBS))
    o.append('int njob_tbase[NJOB] __attribute__((used, section(".ktext_d"))) = { %s };' % ','.join(str(j.get('tbase', j['base'])) for j in NEWJOBS))
    o.append('static short njob_ti[NJOB][32][2] __attribute__((section(".ktext_d"))) = {   /* Test 52: in the overflow data (the .kjb data area is full) */')
    for j in NEWJOBS:
        ti = sorted(j['ti'].items()); assert len(ti) <= 32, j['id']; ti += [(-1,0)]*(32-len(ti))
        o.append(' {%s},'%','.join('{%d,%d}'%x for x in ti))
    o.append('};')
    o.append('static const signed char njob_eq[NJOB][6] = {   /* soldier equipment rows (WorldMap_TroopInfo cols 1-6); -2 = keep the base row */')
    for j in NEWJOBS: o.append(' {%s},'%','.join(str(x) for x in j.get('eq', (-2,)*6)))
    o.append('};')
    o.append('static const signed char njob_ab[NJOB][5] = {   /* Test 52: AbilityByJob row (cols 1-5); -2 = keep the base row */')
    for j in NEWJOBS: o.append(' {%s},'%','.join(str(x) for x in j.get('ab', (-2,)*5)))
    o.append('};')
    NIN = 9   # icons in .kjb (0x3000 bytes: 9 x 1210 + Fire at Will 810); Test 51: the rest in the overflow code's data (.ktext_d)
    icons = [dxt5(j['icon']) for j in NEWJOBS]
    blob = b''.join(icons[:NIN])
    o.append('#define ABIL_DXT ((const unsigned char *)0xB13000 + %d)   /* v1.3: Fire at Will ability icon, 36x36 = 9x9 packed blocks */'%len(blob))
    blob += dxt5('FireAtWill', 36); assert len(blob) <= 0x3000, len(blob)
    o.append('static unsigned char wc_dxt[9*9*10] __attribute__((section(".ktext_d"))) = { %s };   /* Test 53: War Cry ability icon, 36x36 */' % ','.join(str(x) for x in dxt5('WarCry', 36)))
    o.append('static unsigned char ea_dxt[9*9*10] __attribute__((section(".ktext_d"))) = { %s };   /* Test 55: Elemental Assault ability icon, 36x36 */' % ','.join(str(x) for x in dxt5('ElementalAssault', 36)))
    open(S+'jobs/build/jobdata.bin','wb').write(blob)
    o.append('#define njob_dxt ((const unsigned char (*)[11*11*10])0xB13000)   /* section .kjb (patch script): 121 x {u16 opaque mask, 8-byte colour block} */')
    if len(icons) > NIN:
        o.append('static unsigned char njob_dxt_x[%d][11*11*10] __attribute__((section(".ktext_d"))) = {   /* not const: .ktext_d is the writable overflow data */'%(len(icons)-NIN))
        for ic in icons[NIN:]: o.append(' {%s},'%','.join(str(x) for x in ic))
        o.append('};')
        o.append('#define NJOB_DXT(j) ((j) < %d ? njob_dxt[j] : njob_dxt_x[(j) - %d])'%(NIN,NIN))
    else: o.append('#define NJOB_DXT(j) (njob_dxt[j])')
    o.append('#define JUV_INIT { %s }'%', '.join(str(j.get('uv0', (j['base'] if j['base'] < 35 else 2) + 0x5b)) for j in NEWJOBS))
    open(S+'net/jobs.inc','w').write('\n'.join(o)+'\n')
if __name__ == '__main__': gen(); print('jobs.inc written')
