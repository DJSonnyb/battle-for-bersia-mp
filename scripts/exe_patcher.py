"""Build dist/BattleForBersiaMP_v<ver>_Install.bat: turns the player's own Steam files into Battle for Bersia MP.
usage: exe_patcher.py <ver> <patched exe>
Targets (each checked by SHA-256, original kept as *_original):
  Heroes.exe                          <- original Steam Heroes.exe ($KUF_HEROES_EXE) + mod code
  Data\\Interface\\Interface_Misc.txt  <- the game's own file ($KUF_GAME) + ui/Interface_Misc.diff (the multiplayer menus)
  Data\\Interface\\Font2.dds           <- test 50c: Keaton's (Elvish runes), then our purple/brown lobby colour icons written into its two empty cells
                                        (any 1024x512 DXT5 Font2.dds: Steam's or the community patch's; kept as Font2_original.dds)"""
import os as _os_; ROOT = _os_.path.dirname(_os_.path.dirname(_os_.path.abspath(__file__))) + '/'   # repository root
import sys, struct, gzip, base64, hashlib, json, subprocess, tempfile, shutil
ORIG = _os_.environ.get('KUF_HEROES_EXE') or exit('set KUF_HEROES_EXE to the original Steam Heroes.exe')
GAME = _os_.environ.get('KUF_GAME') or exit('set KUF_GAME to your KUF Heroes install folder')
ver, new = sys.argv[1], sys.argv[2]
sha = lambda b: hashlib.sha256(b).hexdigest()

def delta(s, t):
    """copy runs from s (8-byte gram index, prefers the expected position) + literal inserts; self-checked"""
    G = 8; idx = {}
    for i in range(0, len(s) - G + 1):
        l = idx.setdefault(s[i:i + G], [])
        if len(l) < 8: l.append(i)
    out = bytearray(); lit = bytearray(); i = 0; exp = 0
    def flush():
        nonlocal lit
        if lit: out.extend(b'L' + struct.pack('<I', len(lit)) + lit); lit = bytearray()
    while i < len(t):
        best = None; bl = 0
        cands = ([exp] if s[exp:exp + G] == t[i:i + G] and len(t[i:i + G]) == G else []) + idx.get(t[i:i + G], [])
        for c in cands:
            n = 0
            while i + n < len(t) and c + n < len(s) and t[i + n] == s[c + n]: n += 1
            if n > bl: bl, best = n, c
            if c == exp and n >= 4096: break
        if bl >= 16: flush(); out.extend(b'C' + struct.pack('<II', best, bl)); i += bl; exp = best + bl
        else: lit.append(t[i]); i += 1; exp += 1
    flush()
    r = bytearray(); p = 0
    while p < len(out):
        if out[p:p + 1] == b'C': a, n = struct.unpack_from('<II', out, p + 1); r += s[a:a + n]; p += 9
        else: n = struct.unpack_from('<I', out, p + 1)[0]; r += out[p + 5:p + 5 + n]; p += 5 + n
    assert bytes(r) == t
    return bytes(out)

# Interface_Misc.txt: the game's own file + our diff
ui_src = None
for n in _os_.listdir(_os_.path.join(GAME, 'Data', 'Interface')):
    if n.lower() == 'interface_misc.txt': ui_src = _os_.path.join(GAME, 'Data', 'Interface', n)
if not ui_src: exit('Data/Interface/Interface_Misc.txt not found in KUF_GAME')
tmp = tempfile.mkdtemp(); ui_new = _os_.path.join(tmp, 'Interface_Misc.txt'); shutil.copy(ui_src, ui_new)
subprocess.run(['patch', '-s', '--no-backup-if-mismatch', ui_new, ROOT + 'ui/Interface_Misc.diff'], check=True)

targets = [('Heroes.exe', 'Heroes_original.exe', open(ORIG, 'rb').read(), open(new, 'rb').read()),
           ('Data\\Interface\\Interface_Misc.txt', 'Data\\Interface\\Interface_Misc_original.txt', open(ui_src, 'rb').read(), open(ui_new, 'rb').read()),
           # TEST53 (USER: "just use Keaton's cam fix please, we have full permission"): Keaton's Urukubarr 1 camera fix (the Xbox
           # user.cam: intro shots 100 / 101 around the marked area). Installed whole over any user.cam; the old one is kept as
           # user_original.cam and put back on uninstall.
           ('Data\\Camera\\user.cam', 'Data\\Camera\\user_original.cam', b'', open(ROOT + 'assets/keaton/user.cam', 'rb').read())]
# USER 2026-11-26 (Encablossa merged into the main build): the Encablossa troops' barracks (Body) and hero-select (Portrait)
# pictures, rendered from their models by scripts/tools/enca_pics.py - new files, installed whole
for _k, _d in (('Bdy', 'Body'), ('Prt', 'Portrait')):
    for _n in (2, 3, 4):
        _f = 'UV_ANCIENTHEART_%d_%s' % (_n, _k)
        targets.append(('Data\\Interface\\%s\\%s.dds' % (_d, _f), 'Data\\Interface\\%s\\%s_original.dds' % (_d, _f), b'', open(ROOT + 'assets/enca/%s.dds' % _f, 'rb').read()))
# v1.5.1 test 30 (USER 2026-12-06): description pictures of the custom jobs and the Encablossa (Data\\Interface\\job_illust), cut from the
# USER's screenshots by scripts/tools/job_illust.py - new files, installed whole
for _f in sorted(_os_.listdir(ROOT + 'assets/job_illust')):
    if _f.endswith('.dds'):
        targets.append(('Data\\Interface\\job_illust\\' + _f, 'Data\\Interface\\job_illust\\' + _f[:-4] + '_original.dds', b'', open(ROOT + 'assets/job_illust/' + _f, 'rb').read()))
# v1.5.1 (USER 2026-11-27): Dwarf troop voices recorded by Iddy (scripts/tools/dwarf_voice.py) - new files, installed whole.
# One wave bank for all languages; the troop's cue list for each reporter in every language folder the game may use.
targets.append(('Data\\SysVoice\\W_DWF_Report.xwb', 'Data\\SysVoice\\W_DWF_Report_original.xwb', b'', open(ROOT + 'assets/dwarf/W_DWF_Report.xwb', 'rb').read()))
for _l in ('ENG', 'FRA', 'GER', 'SPA', 'ITA', 'KOR'):
    for _r in ('HIR', 'VEL', 'ECL', 'HEX'):
        targets.append(('Data\\SysVoice\\%s\\S_%s_DW.xsb' % (_l, _r), 'Data\\SysVoice\\%s\\S_%s_DW_original.xsb' % (_l, _r), b'', open(ROOT + 'assets/dwarf/S_%s_DW.xsb' % _r, 'rb').read()))
    # USER 2026-12-16: Thane's cue list (net/thane.c th_svoice); Test 58 (USER 2026-12-17): his own recorded lines in W_THN_Voice
    # (scripts/tools/thane_voice.py --own; was Rupert's cues over Iddy's dwarf takes)
    targets.append(('Data\\SysVoice\\%s\\S_PLR_THANE.xsb' % _l, 'Data\\SysVoice\\%s\\S_PLR_THANE_original.xsb' % _l, b'', open(ROOT + 'assets/voices/thane/S_PLR_THANE.xsb', 'rb').read()))
targets.append(('Data\\SysVoice\\W_THN_Voice.xwb', 'Data\\SysVoice\\W_THN_Voice_original.xwb', b'', open(ROOT + 'assets/voices/thane/W_THN_Voice.xwb', 'rb').read()))
# Test 58 (USER 2026-12-17 recordings): Arein High Knight voices - own bank + a cue list "AK" per reporter (scripts/tools/dwarf_voice.py)
targets.append(('Data\\SysVoice\\W_AHK_Report.xwb', 'Data\\SysVoice\\W_AHK_Report_original.xwb', b'', open(ROOT + 'assets/voices/highknight/W_AHK_Report.xwb', 'rb').read()))
for _l in ('ENG', 'FRA', 'GER', 'SPA', 'ITA', 'KOR'):
    for _r in ('HIR', 'VEL', 'ECL', 'HEX'):
        targets.append(('Data\\SysVoice\\%s\\S_%s_AK.xsb' % (_l, _r), 'Data\\SysVoice\\%s\\S_%s_AK_original.xsb' % (_l, _r), b'', open(ROOT + 'assets/voices/highknight/S_%s_AK.xsb' % _r, 'rb').read()))
# Test 55g (USER 2026-12-16: "the elf ranger not using the d.elf archer voice lines"): Elf Ranger voices (scripts/tools/
# elfranger_voice.py) - the Dark Elf Archer's acknowledgements in their own bank + a cue list "ER" per reporter. New files, whole.
targets.append(('Data\\SysVoice\\W_ELR_Cmd.xwb', 'Data\\SysVoice\\W_ELR_Cmd_original.xwb', b'', open(ROOT + 'assets/elfranger/W_ELR_Cmd.xwb', 'rb').read()))
for _l in ('ENG', 'FRA', 'GER', 'SPA', 'ITA', 'KOR'):
    for _r in ('HIR', 'VEL', 'ECL', 'HEX'):
        targets.append(('Data\\SysVoice\\%s\\S_%s_ER.xsb' % (_l, _r), 'Data\\SysVoice\\%s\\S_%s_ER_original.xsb' % (_l, _r), b'', open(ROOT + 'assets/elfranger/S_%s_ER.xsb' % _r, 'rb').read()))
# v1.5.1 test 13 (USER 2026-12-03: "Keaton ... some extra maps she found [in] an old build of Heroes ... add it to our mod"):
# two multiplayer maps the released game doesn't have - 9_Spiral (an Invasion map on its own ground) and 6_ToukenCliff (Touken Cliff
# for 6 players). New files in Data\Mission\Live, installed whole; the lobby lists them as "Custom: 9_Spiral" / "Custom: 6_ToukenCliff".
for _m in ('9_Spiral', '6_ToukenCliff'):
    for _e in ('map', 'stg', 'dds', 'nav'):
        targets.append(('Data\\Mission\\Live\\%s.%s' % (_m, _e), 'Data\\Mission\\Live\\%s_original.%s' % (_m, _e), b'', open(ROOT + 'assets/maps/%s.%s' % (_m, _e), 'rb').read()))
# v1.5.1 test 14: achievement pop-up art (scripts/ach_art.py) - a new file, installed whole
targets.append(('Data\\Interface\\BFB_Achievements.dds', 'Data\\Interface\\BFB_Achievements_original.dds', b'', open(ROOT + 'assets/ach/BFB_Achievements.dds', 'rb').read()))
# v1.5.1 test 35: the pop-up's words as pictures (scripts/ach_art.py) - a new file
targets.append(('Data\\Interface\\BFB_Achievements_Text.dds', 'Data\\Interface\\BFB_Achievements_Text_original.dds', b'', open(ROOT + 'assets/ach/BFB_Achievements_Text.dds', 'rb').read()))
# v1.5.1 test 51 (USER 2026-12-14: the officer-look items show "no preview image"): Barracks pictures for the 22 look items,
# Data\Interface\ItemImage\<armour type model><variant>.dds (tools/looks/item_images.py; a loose file wins over data4.dat) - new files
for _f in sorted(_os_.listdir(ROOT + 'assets/itemimage')):
    if _f.endswith('.dds'):
        targets.append(('Data\\Interface\\ItemImage\\' + _f, 'Data\\Interface\\ItemImage\\' + _f[:-4] + '_original.dds', b'', open(ROOT + 'assets/itemimage/' + _f, 'rb').read()))
# v1.5.1 test 50c (USER 2026-12-14: Ellen's attacks are silent - "add them now"): the sound bank list fix from Keaton's Community
# Patch 1.0.3 (data/Sound, unchanged copies in assets/sound): the PC list put W_MiniGame at slot 30, so the banks the K2A files ask
# for at 30-37 (Ellen, Morene, Rupert, Flame Wraith, Earth Golem, Ice Maiden, Thunder Rhino, Leinhart) never loaded (Dr.dray's
# codex sound-catalog 8.1; tested in game for Ellen). Minigame moves to 38. Whole files, the player's own kept as *_original.
for _f in ('WaveBankList.txt', 'WaveBankDef.h'):
    targets.append(('Data\\Sound\\' + _f, 'Data\\Sound\\' + _f.replace('.', '_original.'), b'', open(ROOT + 'assets/sound/' + _f, 'rb').read()))
# TEST50c (USER 2026-12-14 "Yes do the check first": every data file of Keaton's Community Patch 1.0.3 checked against the
# originals; these are the fixes we did not have yet). Whole files, the player's own kept as *_original.
# 1) Elvish runes (codex known bug B01-5): her K2UVSpecialFontTable.txt = the Steam table token for token (1226 tokens, 6129
#    bytes, as the codex counts the original) + the 36 ELF lines, and her Font2.dds = Steam's + the rune cells (x 810-1005,
#    y 318-509). The purple/brown cells are still added after it (font2 below); our job / Fire at Will / colour icons are placed
#    at run time in cells empty in hers too (eq.c tex_fix, blk_clear decodes her empty-cell form).
for _f in ('K2UVSpecialFontTable.txt', 'Font2.dds'):
    targets.append(('Data\\Interface\\' + _f, 'Data\\Interface\\' + _f.replace('.', '_original.'), b'', open(ROOT + 'assets/keaton/interface/' + _f, 'rb').read()))
# Test 51 (USER 2026-12-14: Elf Archer; light-elf colours "the same way you did for the new team colours"): Data\Units -
# C_HL_EA0-2.SMFX (Elf Archer looks: light-elf bodies on the Dark Elf skeleton), C_HL_EW0-2.SMFX (Elf Warrior looks with team-
# coloured cloth), C_HL_E00-02_TEAM_1-6.dds (team textures) and teamInfo.txt (the game's + 3 groups). scripts/tools/elf_gen.py.
# New files apart from teamInfo.txt (whole, the player's own kept as teamInfo_original.txt). A loose file wins over data1.dat.
for _f in sorted(_os_.listdir(ROOT + 'assets/elf/units')):
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/elf/units/' + _f, 'rb').read()))
# Test 52 (USER 2026-12-14: Sand-Stalkers, orc archers "way 1"): Data\Units - C_ORC.SAF (the orc skeleton file with the
# Longbowman's bow motions appended as 77-91; 0-76 unchanged), C_ORC_ARCHER.K2A (their action file) and K2UnitJob.txt (the
# game's, row 20 -> Orc body + C_ORC_ARCHER.K2A). scripts/tools/orc_archer_gen.py. The player's own files kept as *_original.
for _f in sorted(_os_.listdir(ROOT + 'assets/orc_archer/units')):
    if _f == 'K2UnitJob.txt': continue   # Test 53: the installed K2UnitJob.txt is assets/mauler/units' (this one + row 69)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/orc_archer/units/' + _f, 'rb').read()))
# Test 53 (USER 2026-12-15: Heavy Maulers, knights with Rupert's AI moves and a hammer): Data\Units - C_HUMAN.SAF (the human
# skeleton file + 14 of Rupert's motions appended as 142-155; 0-141 unchanged), C_HUMAN_MAULER.K2A (their action file),
# E_HS_MAULER.SMFX (Rupert's hammer scaled 0.86), WeaponList.txt (+ mesh 303) and K2UnitJob.txt (the game's, row 20 = the
# Sand-Stalkers', + row 69 = Human body + C_HUMAN_MAULER.K2A). scripts/tools/mauler_gen.py. The player's own files kept as *_original.
for _f in sorted(_os_.listdir(ROOT + 'assets/mauler/units')):
    if _f in ('C_HUMAN.SAF', 'WeaponList.txt'): continue   # Test 54: the installed ones are assets/javelin/units' (these + the javelin's)
    if _f == 'K2UnitJob.txt': continue   # Test 55: the installed K2UnitJob.txt is assets/spellsword/units' (this one + row 70)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/mauler/units/' + _f, 'rb').read()))
# Test 54 (USER 2026-12-15: restore the javelin unit): Data\\Units - C_HUMAN.SAF (the Maulers' + 5 javelin motions 156-160),
# C_HUMAN_JAVELIN.K2A (the game's cut file rebuilt for the archer class), E_HU_JV_R / E_HU_JV2_R.SMFX (javelins), E_HU_JV_AR.SMFX
# (the flying javelin), WeaponList.txt (+ 308-310). scripts/tools/javelin_gen.py. The player's own files kept as *_original.
for _f in sorted(_os_.listdir(ROOT + 'assets/javelin/units')):
    if _f in ('C_HUMAN.SAF', 'WeaponList.txt'): continue   # Test 55: the installed ones are assets/sergeant/units' (these + the spear unit's)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/javelin/units/' + _f, 'rb').read()))
# Test 55 (USER 2026-12-15: Spellswords, dark elf fighters with Lucretia's AI moves and her two swords): Data\\Units - C_ELF.SAF
# (the elf skeleton file + 18 of Lucretia's motions appended as 96-113; 0-95 unchanged), C_ELF_SPELLSWORD.K2A (their action file)
# and K2UnitJob.txt (the Maulers' + row 70 = Elf body + C_ELF_SPELLSWORD.K2A). scripts/tools/spellsword_gen.py. The player's own
# files kept as *_original.
for _f in sorted(_os_.listdir(ROOT + 'assets/spellsword/units')):
    if _f == 'K2UnitJob.txt': continue   # Test 55: the installed K2UnitJob.txt is assets/sergeant/units' (this one + row 71)
    if _f == 'C_ELF.SAF': continue       # Arein looks: the installed C_ELF.SAF is assets/arein/units' (this one + the 12 cape bones)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/spellsword/units/' + _f, 'rb').read()))
# Test 55 (USER 2026-12-15 14:47, Iddy: spear and shield infantry): Data\\Units - C_HUMAN.SAF (the Javelineers' + the overhand /
# underhand thrusts 161-162), C_HUMAN_SERGEANT.K2A, the short spears E_HU_SSP_R / SSP2_R, the big shields E_HU_BBK_L / BBK2_L /
# KITE_L, WeaponList.txt (+ 350-359, 368-371), K2UnitJob.txt (+ row 71). scripts/tools/sergeant_gen.py. The player's own files kept as *_original.
# USER 15:12: + the cleared stance / reaction copies 163-178, the hero shields E_HU_SGT_L1-L5 (319-323).
for _f in sorted(_os_.listdir(ROOT + 'assets/sergeant/units')):
    if _f in ('WeaponList.txt', 'K2UnitJob.txt'): continue   # the installed ones are assets/dwarfmauler/units' (these + the dwarf rows)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/sergeant/units/' + _f, 'rb').read()))
# Test 55 (USER 2026-12-15 15:12: Rupert's hammers / the Mauler axes for the Dwarves, with Rupert's moves): Data\\Units - C_DWARF.SAF
# (the game's 17 motions + Rupert's 14 as 17-30), C_DWARF_MAULER.K2A, the dwarf-sized weapons E_DW_MAULER*.SMFX (360-367, Thane 372 / 373),
# WeaponList.txt (the Sergeants' + 360-367, 372 / 373; ids moved +36 on 2026-12-16 off the K2CorpseList slots 314-348), K2UnitJob.txt (+ row 72). scripts/tools/dwarf_mauler_gen.py. Player's own files kept.
for _f in sorted(_os_.listdir(ROOT + 'assets/dwarfmauler/units')):
    if _f in ('WeaponList.txt', 'K2UnitJob.txt'): continue   # Arein High Knights: the installed ones are assets/highknight/units' (these + their rows)
    if _f == 'C_DWARF.SAF': continue   # USER 2026-12-19: the installed one is assets/cannoneer/units' (this one + the Cannoneers' motions 52-56)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/dwarfmauler/units/' + _f, 'rb').read()))
# Battle Harness (USER 2026-12-16 07:50: a new Dwarf look from his dwarf render, item "Battle Harness"): Data\\Units - C_HL_DH0.SMFX
# (the Dwarf's look 3: great helm, pauldrons, lamellar skirt, the dwarf repainted) and its textures C_HL_DH0_BODY / _SPEC / _ARM /
# _ARMSPEC.dds. scripts/tools/dwarf_harness_gen.py; eq.c ea_variants / lk_items. New files (teamInfo.txt: assets/elf/units, the
# C_HS_ir_team group + C_HL_DH0). Barracks picture UV_HU_HERO_DWARF_3_Bdy (assets/body), item picture A_HL_DAR19955 (assets/itemimage).
for _f in sorted(_os_.listdir(ROOT + 'assets/dwarfharness/units')):
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/dwarfharness/units/' + _f, 'rb').read()))
# Arein looks (USER 2026-12-16 11:09 / 15:46 / 16:49: "Arein Soldier / Captain / High Elf Armor" for the light elves): Data\\Units -
# C_HL_AW0-2.SMFX (Elf Warrior looks 6-8), C_HL_AA0-2.SMFX (Elf Archer looks 11-13), their textures C_HL_AR0-2_ARM / _ASPEC / _BODY /
# _BSPEC / _LIMB / _LSPEC.dds, the capes' team textures C_HL_AR0-2_TEAM_1-6.dds (groups in assets/elf/units' teamInfo.txt), and both
# light-elf skeletons with 12 cape bones appended (C_HUMAN_ELF_LEADER.SAF: the game's; C_ELF.SAF: the Spellswords' - bones 0-30 / 0-29
# and every motion unchanged). scripts/tools/arein_gen.py, arein_cape.py, arein_tex.py; eq.c ea_variants / lk_items / nj_map.
for _f in sorted(_os_.listdir(ROOT + 'assets/arein/units')):
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/arein/units/' + _f, 'rb').read()))
# Arein High Knights (USER 2026-12-16 15:56 / 18:07: male elves in the Arein armour with Gerald's moves): Data\\Units -
# C_DARK_ELF_MALE.SAF (the game's 26 motions + 17 of Gerald's retargeted as 26-42 + the 12 cape bones), C_ELF_HIGHKNIGHT.K2A (their
# action file), the looks C_HL_AK0-2.SMFX (body 33 looks 3-5) + textures (_ARM / _ASPEC / _BODY / _BSPEC / _LIMB / _LSPEC, cape
# _TEAM_1-6), the swords E_HK_SW (the Arein greatsword, 374) and E_HK_GR / GR2-4 (Gerald's four on the hand, 375-378),
# WeaponList.txt (the Dwarves' + 374-378), K2UnitJob.txt (the Dwarves' + row 74). scripts/tools/highknight_gen.py, arein_male.py,
# highknight_sword.py (assets/highknight/base: the SAF before the cape bones - not installed). Player's own files kept.
for _f in sorted(_os_.listdir(ROOT + 'assets/highknight/units')):
    if _f == 'K2UnitJob.txt': continue   # USER 2026-12-18: the installed one is assets/tank/units' (these rows + 75)
    if _f == 'WeaponList.txt': continue   # Test 62: the installed one is assets/kendal/units' (these + 379 / 380)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/highknight/units/' + _f, 'rb').read()))
# Dwarf Battle Tank (USER 2026-12-18 14:06 / 14:34): Data\\Units - C_HU_DT0.SMFX (the catapult body type's look 1: hull, wheels,
# twin cannon, team-coloured flag + shields on the Battaloon's C_HU_W1_Team) + C_HU_DT0_body / _spec.dds, C_CATAPULT.SAF (the game's 10
# motions + the tank's 10-20), C_DWARF_TANK.K2A, K2UnitJob.txt (the High Knights' + row 75). scripts/tools/tank (tank_model, tank_bake,
# tank_gen). Player's own files kept.
for _f in sorted(_os_.listdir(ROOT + 'assets/tank/units')):
    if _f == 'K2UnitJob.txt': continue   # USER 2026-12-19: the installed one is assets/cannoneer/units' (these rows + 76 / 77)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/tank/units/' + _f, 'rb').read()))
# Kendal's KUF2 look (USER 2026-12-19 08:25 / 09:1x: "make a second look for kendal" from the KUF2 Kendal.blend, a Barracks armour item,
# team-colour tabard): Data\\Units - C_HP_KDX0.SMFX (his body type's look 1, eq.c ea_variants / KX_MARK) + _Body / _Spec.dds +
# _TEAM / _TEAM_1-6.dds (teamInfo group C_HP_KDX0_TEAM in assets/elf/units). scripts/tools/kendal (kendal_gen, kendal_pics); pictures in
# assets/itemimage (A_HP_KD20064), assets/body / portrait (UV_HU_HERO_KENDAL_1_*). New files. + his KUF2 weapons E_HP_KDX_R / _L
# (.SMFX + .dds, WeaponList 379 / 380; kendal_weapons.py) and WeaponList.txt (the High Knights' + 379 / 380).
for _f in sorted(_os_.listdir(ROOT + 'assets/kendal/units')):
    if _f == 'WeaponList.txt': continue   # USER 2026-12-19: the installed one is assets/cannoneer/units' (these + 381)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/kendal/units/' + _f, 'rb').read()))
# Dwarven Cannoneers (USER 2026-12-19 13:57 - 14:31): Data\\Units - C_DWARF.SAF (the Maulers' / Thane's + the Cannoneers' motions 52-56:
# deploy, aim, fire, reload, pack, from the dwarf officer's cannon assist), C_DWARF_CANNONEER.K2A (cannon set) / _AXE.K2A (axe set),
# E_HL_D3_B.SMFX (the hand cannon slung on the back, WeaponList 381; texture the game's E_HL_D3_R), K2UnitJob.txt (the tank's + 76 / 77),
# WeaponList.txt (Kendal's + 381). scripts/tools/cannoneer/cannoneer_gen.py. Player's own files kept.
for _f in sorted(_os_.listdir(ROOT + 'assets/cannoneer/units')):
    if _f == 'K2UnitJob.txt': continue   # USER 2026-12-20: the installed one is assets/scorpcat/units' (these rows + 78)
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/cannoneer/units/' + _f, 'rb').read()))
# Scorpion Catapult (USER 2026-12-20 06:27 - 08:40: an orc catapult on the Scorpion's back, job 74 / char 79) + the Scorpion's new
# body (USER 08:08: the subdivided body and detailed texture in its default colours): Data\\Units - C_DU_SC0.SMFX (the catapult look:
# body, deck + catapult + rope, winch, team cloth / shields, skulls, the winch orc) + _Body / _Spec / _Winch / _Skull.dds, C_DU_SP.SMFX
# (the Scorpion, new body) + C_DU_SP_Body / _Spec.dds, C_SCORPION.SAF (the game's 9 motions + 9-13: aim, throw, load, set up, pack;
# the bones SC_ARM / SC_DRUM / the orc's appended last), C_SCORPION_CATAPULT.K2A, K2UnitJob.txt (the Cannoneers' + row 78). teamInfo
# C_DU_ON_TEAM + C_DU_SC0 (assets/elf/units). scripts/tools/scorpcat (scorpcat_gen, body_export, dxt1a). Player's own files kept.
for _f in sorted(_os_.listdir(ROOT + 'assets/scorpcat/units')):
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\Units\\' + _f, 'Data\\Units\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/scorpcat/units/' + _f, 'rb').read()))
# Test 55c (USER 2026-12-15 16:06: barracks previews of the new troops): Data\\Interface\\Body - each new troop in each look it can
# wear with its own weapons (scripts/tools/barracks_pics.py; eq.c bfb_*). New files (loose files are read before data4.dat).
for _f in sorted(_os_.listdir(ROOT + 'assets/body')):
    if _f.endswith('.dds'):
        targets.append(('Data\\Interface\\Body\\' + _f, 'Data\\Interface\\Body\\' + _f[:-4] + '_original.dds', b'', open(ROOT + 'assets/body/' + _f, 'rb').read()))
# Slayer (USER 2026-12-16 11:09): the dwarf look 4's portrait UV_HU_HERO_DWARF_4_Prt (the game has 0-3) - scripts/tools/dwarf_slayer_gen.py
for _f in sorted(_os_.listdir(ROOT + 'assets/portrait')):
    if _f.endswith('.dds'):
        targets.append(('Data\\Interface\\Portrait\\' + _f, 'Data\\Interface\\Portrait\\' + _f[:-4] + '_original.dds', b'', open(ROOT + 'assets/portrait/' + _f, 'rb').read()))
# Test 55 (USER 2026-12-15: the Elf Rangers' Tree of Healing in blue): Data\\FX - HealingTreeB.fxb (script id 31) and its textures
# elfTreeEnergyB / elfTreeEnergy2B (+ blue _ramp). scripts/tools/bluetree_gen.py. New files (loose files are read before data3.dat).
for _f in sorted(_os_.listdir(ROOT + 'assets/fx')):
    _b = _f.rsplit('.', 1)
    targets.append(('Data\\FX\\' + _f, 'Data\\FX\\' + _b[0] + '_original.' + _b[1], b'', open(ROOT + 'assets/fx/' + _f, 'rb').read()))
# 2) Hironeiden Knights replies: 11 cues of S_HIR_HK.xsb all pointed at sound 0x10A; hers point each at its own sound (5 voice
#    languages - the game has no ITA voice folder).
for _l in ('ENG', 'FRA', 'GER', 'KOR', 'SPA'):
    targets.append(('Data\\SysVoice\\%s\\S_HIR_HK.xsb' % _l, 'Data\\SysVoice\\%s\\S_HIR_HK_original.xsb' % _l, b'', open(ROOT + 'assets/keaton/sysvoice/%s/S_HIR_HK.xsb' % _l, 'rb').read()))
# 3) Lip sync: 4000 (text 2330) and 6000 (text 2276) get a last key point 0.00 so the mouth closes after the line (6 languages).
for _l in sorted(_os_.listdir(ROOT + 'assets/keaton/text')):
    for _f in sorted(_os_.listdir(ROOT + 'assets/keaton/text/' + _l)):
        targets.append(('Data\\Text\\%s\\%s' % (_l, _f), 'Data\\Text\\%s\\%s_original.kls' % (_l, _f[:-4]), b'', open(ROOT + 'assets/keaton/text/%s/%s' % (_l, _f), 'rb').read()))
# v1.5.1 test 45 (USER 2026-12-10: "just add everything to test 45 so testers can try it out - to restore the originals they would
# just verify files on steam"): Gerald's 85 story lines re-dubbed by the USER (assets/voice/gerald_heroes_ENG, index.csv = voice cue
# -> recording) put into the 9 English story voice banks by tools/voice/replace_waves.py. Shipped as DELTAS from the player's own
# Steam bank (copy runs of every untouched wave + our PCM recordings), so no game audio is in the installer. Optional ('opt'): a
# bank that is missing or not the Steam English one is skipped with a note - the rest of the mod still installs.
sys.path.insert(0, ROOT + 'tools/voice'); import csv, replace_waves
from extract_lines import xsb_cues
_vd = _os_.path.join(GAME, 'Data', 'Voice', 'ENG'); _vn = ROOT + 'assets/voice/gerald_heroes_ENG/'
_by = {}
for _r in csv.DictReader(open(_vn + 'index.csv', encoding='utf-8')): _by.setdefault(_r['voice_cue'].split('_')[0], []).append(_r['voice_cue'])
# test 47: + 28 cut-scene / castle lines (22 Gerald + 6 Rupert-intro narration by his actor; USER 2026-12-10) - banks 0050 and
# 0090 join the 9 (all 11 must be in $KUF_GAME/Data/Voice/ENG). Each cue plays its own wave (checked: no other cue shares one).
assert sum(map(len, _by.values())) == 113, 'Gerald re-dub: expected 113 lines'
for _b in sorted(_by):
    _x = _os_.path.join(_vd, _b + '.xwb')
    if not _os_.path.exists(_x): exit('Data/Voice/ENG/%s.xwb (Steam English story voices) not found in KUF_GAME' % _b)
    _cm, _ = xsb_cues(_os_.path.join(_vd, _b + '.xsb')); _rep = {}
    for _c in _by[_b]:
        _ws = _cm[_c.lower()]; assert len(_ws) == 1 and _ws[0][0] == 0, (_b, _c, _ws)
        assert _ws[0][1] not in _rep, ('two lines for one wave', _b, _c)
        _rep[_ws[0][1]] = replace_waves.pcm(_vn + _c + '.mp3', 22050)
    targets.append(('Data\\Voice\\ENG\\%s.xwb' % _b, 'Data\\Voice\\ENG\\%s_original.xwb' % _b, open(_x, 'rb').read(),
                    replace_waves.rebuild(_x, _rep, 22050), 'opt'))
# v1.5.1 test 47 (USER 2026-12-10: "one line where he mentions spellcast he says curatio instead ... check the text lines if they
# can be changed"): subtitles that must match Gerald's re-dubbed lines. Optional deltas from the player's own English text table
# (Data\Text\ENG, the loose UserTextTable files the game reads), so only the changed words are in the installer.
TEXT_FIX = [('UserTextTable0060_ENG.txt', b'Paladins, support them with spellcast!', b'Paladins, support them with Curatio!'),   # 0060_2001
            # 1000_2000 (USER: re-recorded narration ends "a Crusade to reclaim the Holy ground")
            ('UserTextTable1000_ENG.txt', b'to declare a Crusade to recover Holy Ground.', b'to declare a Crusade to reclaim the Holy Ground.')]
_td = _os_.path.join(GAME, 'Data', 'Text', 'ENG')
for _f, _old, _new in TEXT_FIX:
    _x = _os_.path.join(_td, _f)
    if not _os_.path.exists(_x): exit('Data/Text/ENG/%s (Steam English text) not found in KUF_GAME' % _f)
    _a = open(_x, 'rb').read(); assert _a.count(_old) == 1, (_f, _old)
    targets.append(('Data\\Text\\ENG\\' + _f, 'Data\\Text\\ENG\\' + _f[:-4] + '_original.txt', _a, _a.replace(_old, _new), 'opt'))
shutil.rmtree(tmp)
WHOLE = ('.txt', '.cam', '.dds', '.xsb', '.xwb', '.map', '.stg', '.nav', '.h', '.kls', '.SMFX', '.SAF', '.K2A', '.fxb')
meta = []; blob = bytearray()
# Test 62 (GitHub refused the 103.8 MB installer: 100 MB limit per file): files whose stored bytes are identical (the Arein /
# High Knight looks share spec and team textures - 8.3 MB) are stored once; their entries point at the same block (the
# installer reads each file at its own off / len, so shared blocks are fine)
_seen = {}
def _put(d):
    k = hashlib.sha256(d).digest()
    if k not in _seen: _seen[k] = len(blob); blob.extend(d)
    return _seen[k]
for path, bak, a, b, *_fl in targets:
    if _fl:   # optional delta from the player's own file (copy runs from anywhere in it + literals), see delta()
        d = delta(a, b)
        meta.append(dict(path=path, bak=bak, osha=sha(a), osize=len(a), nsha=sha(b), nsize=len(b), off=_put(d), len=len(d), any=False, opt=True))
        continue
    # Text files: store the whole new file, so it installs over any version of the player's file
    # (copies differ between players). The exe is always rebuilt from the exact Steam original.
    # Test 55d (USER 2026-12-15 16:33: nobody could update to Test 55 / 55b - "Data\FX\HealingTreeB.fxb is not the Steam version
    # ... no original backup was found"): '.fxb' was not in this list, so the NEW file HealingTreeB.fxb (no Steam original) was
    # checked against the hash of an empty file while the player has no file at all. Every new file (no original) is now
    # stored whole and installs over anything (any), whatever its extension.
    whole = path.endswith(WHOLE) or (not a and path != 'Heroes.exe')
    d = (b'L' + struct.pack('<I', len(b)) + b) if whole else None
    if d is None:   # exe: same-offset runs (the mod only appends sections and patches bytes in place)
        ops = bytearray(); i = 0; n = len(b)
        while i < n:
            if i < len(a) and a[i] == b[i]:
                j = i
                while j < n and j < len(a) and a[j] == b[j]: j += 1
                ops += b'C' + struct.pack('<II', i, j - i); i = j
            else:
                j = i
                while j < n and not (j + 16 <= len(a) and a[j:j + 16] == b[j:j + 16]): j += 1
                ops += b'L' + struct.pack('<I', j - i) + b[i:j]; i = j
        d = bytes(ops)
    meta.append(dict(path=path, bak=bak, osha=sha(a), osize=len(a), nsha=sha(b), nsize=len(b), off=_put(d), len=len(d), any=whole))
# Test 55d: a target without a Steam original (a new file) must install over anything - checking it against the hash of an empty
# file stopped every install of Test 55 / 55b (HealingTreeB.fxb)
assert all(_m['any'] or _m['osize'] for _m in meta), [_m['path'] for _m in meta if not (_m['any'] or _m['osize'])]
sys.path.insert(0, ROOT + 'scripts'); import font_icons
_fb = font_icons.blocks(font_icons.icon(font_icons.PURPLE), 256, 484) + font_icons.blocks(font_icons.icon(font_icons.BROWN), 286, 484)
# TEST50c (USER 2026-12-14: "if you can restore them since they are in custom battle ... only if it doesn't affect anything in
# the MP section"): + the 6 erased custom-battle pictures from the packed original (scripts/font2_restore_gen.py). Their boxes
# are empty in Steam's and Keaton's Font2 and away from our cells; only the custom-battle menus 90-94 draw these names.
_r6 = json.load(open(ROOT + 'assets/font2/restore6.json'))['blocks']
font2 = dict(path='Data\\Interface\\Font2.dds', bak='Data\\Interface\\Font2_original.dds', size=524416,
             blocks=[[o, base64.b64encode(b).decode()] for o, b in _fb] + _r6)
mj = json.dumps(dict(ver=ver, files=meta, font2=font2)).encode()
pk = gzip.compress(struct.pack('<I', len(mj)) + mj + bytes(blob), 9, mtime=0)
b64 = base64.b64encode(pk).decode(); lines = [b64[k:k + 4000] for k in range(0, len(b64), 4000)]   # Test 62: 4000-char lines (100 + CR LF cost 2 % - the 100 MB GitHub limit); the installer strips every non-base64 character, cmd never reaches the payload (and 4000 < its 8191 line limit)
BAT = r'''@echo off
rem ============================================================================
rem  Battle for Bersia MP v@VER@ - installer
rem  Put this file in your KUF Heroes folder (next to Heroes.exe) and run it.
rem  It turns YOUR OWN Steam Heroes.exe and Data\Interface\Interface_Misc.txt
rem  into Battle for Bersia MP v@VER@ (the originals are kept as *_original).
rem  It also installs Keaton's Urukubarr 1 camera fix (Data\Camera\user.cam, used with permission)
rem  and two extra multiplayer maps Keaton found (Data\Mission\Live\9_Spiral and 6_ToukenCliff).
rem  Gerald's re-dubbed story lines are built into YOUR OWN English story voice files
rem  (Data\Voice\ENG, originals kept as *_original) - no game audio is included in this file.
rem  Source: github.com/DJSonnyb/battle-for-bersia-mp
rem  Run "BattleForBersiaMP_v@VER@_Install.bat uninstall" to put the originals back.
rem ============================================================================
setlocal
set "HMP_BAT=%~f0"
set "HMP_MODE=%~1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:HMP_BAT); $i=$s.IndexOf('#PS'+'START'); $j=$s.IndexOf('#PAY'+'LOAD'); iex $s.Substring($i, $j-$i)"
echo.
pause
exit /b
#PSSTART
$ErrorActionPreference = 'Stop'
$dir = Split-Path -Parent $env:HMP_BAT
$s = [IO.File]::ReadAllText($env:HMP_BAT)
$b64 = ($s.Substring($s.IndexOf('#PAY' + 'LOAD') + 9) -replace '[^A-Za-z0-9+/=]', '')
$gz = New-Object IO.Compression.GZipStream((New-Object IO.MemoryStream(, [Convert]::FromBase64String($b64))), [IO.Compression.CompressionMode]::Decompress)
$ms = New-Object IO.MemoryStream; $gz.CopyTo($ms); $pay = $ms.ToArray()
$ml = [BitConverter]::ToInt32($pay, 0)
$m = [Text.Encoding]::UTF8.GetString($pay, 4, $ml) | ConvertFrom-Json
function Sha($p) { if (Test-Path -LiteralPath $p) { return (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() } else { return '' } }
Write-Host ''
Write-Host "  Battle for Bersia MP v$($m.ver) installer" -ForegroundColor Cyan
Write-Host ''
if (-not (Test-Path (Join-Path $dir 'Data\Mission'))) { Write-Host '  Put this file in your KUF Heroes folder (the one with Heroes.exe and the Data folder) and run it again.' -ForegroundColor Red; return }
if (Get-Process -Name 'Heroes' -ErrorAction SilentlyContinue) { Write-Host '  Please close the game first.' -ForegroundColor Red; return }
# ---- check every file first, change nothing until all are fine ----
$plan = @(); $optSkip = @()
foreach ($f in $m.files) {
    $dst = Join-Path $dir $f.path; $bak = Join-Path $dir $f.bak
    $hd = Sha $dst; $hb = Sha $bak
    if ($env:HMP_MODE -eq 'uninstall') {
        if ($hb -eq $f.osha -or ($f.any -and $hb -ne '')) { $plan += ,@($f, 'restore', $bak, $dst) }
        elseif ($hd -ne $f.osha -and (-not $f.opt -or $hd -eq $f.nsha)) { Write-Host "  No original backup of $($f.path) found - use Steam > Verify integrity of game files instead." -ForegroundColor Yellow }
        continue
    }
    if ($hd -eq $f.nsha) { $plan += ,@($f, 'ok', $dst, $dst); continue }
    if ($hd -eq $f.osha) { $plan += ,@($f, 'build', $dst, $dst); continue }
    if ($hb -eq $f.osha) { $plan += ,@($f, 'build', $bak, $dst); continue }
    if ($f.any) { $plan += ,@($f, 'build', $dst, $dst); continue }
    if ($f.opt) { $optSkip += $f.path; continue }
    Write-Host "  $($f.path) is not the Steam version this mod is made for (or is already modified)," -ForegroundColor Red
    Write-Host '  and no original backup was found. In Steam: right-click KUF Heroes > Properties > Installed Files >' -ForegroundColor Red
    Write-Host '  Verify integrity of game files, then run this installer again. Nothing was changed.' -ForegroundColor Red
    return
}
if ($env:HMP_MODE -eq 'uninstall') {
    foreach ($p in $plan) { Copy-Item -LiteralPath $p[2] -Destination $p[3] -Force; Write-Host "  Restored $($p[0].path)" -ForegroundColor Green }
    if ($m.font2) { $fb = Join-Path $dir $m.font2.bak; if (Test-Path -LiteralPath $fb) { Copy-Item -LiteralPath $fb -Destination (Join-Path $dir $m.font2.path) -Force; Write-Host "  Restored $($m.font2.path)" -ForegroundColor Green } }
    return
}
# ---- build ----
$outs = @()
foreach ($p in $plan) {
    $f = $p[0]
    if ($p[1] -eq 'ok') { continue }
    $a = $null; if (-not $f.any) { $a = [IO.File]::ReadAllBytes($p[2]) }; $o = New-Object IO.MemoryStream
    $q = 4 + $ml + $f.off; $end = $q + $f.len
    while ($q -lt $end) {
        if ($pay[$q] -eq 67) { $o.Write($a, [BitConverter]::ToInt32($pay, $q + 1), [BitConverter]::ToInt32($pay, $q + 5)); $q += 9 }
        else { $c = [BitConverter]::ToInt32($pay, $q + 1); $o.Write($pay, $q + 5, $c); $q += 5 + $c }
    }
    $out = $o.ToArray()
    $h = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($out)).Replace('-', '').ToLower()
    if ($h -ne $f.nsha) { Write-Host "  Building $($f.path) failed - nothing was changed." -ForegroundColor Red; return }
    $outs += ,@($f, $out, $p[2])
}
foreach ($x in $outs) {
    $f = $x[0]; $dst = Join-Path $dir $f.path; $bak = Join-Path $dir $f.bak
    $hb = Sha $bak
    if (($f.any -and $hb -eq '' -and (Test-Path -LiteralPath $x[2])) -or (-not $f.any -and $hb -ne $f.osha)) { Copy-Item -LiteralPath $x[2] -Destination $bak -Force; Write-Host "  Backed up the original as $($f.bak)" }
    $dd = Split-Path -Parent $dst; if (-not (Test-Path -LiteralPath $dd)) { New-Item -ItemType Directory -Force -Path $dd | Out-Null }
    [IO.File]::WriteAllBytes($dst, $x[1])
}
# ---- v1.5: purple and brown lobby colour icons into the two empty cells of Font2.dds ----
if ($m.font2) {
    $fp = Join-Path $dir $m.font2.path; $fb = Join-Path $dir $m.font2.bak
    try {
        $d = $null; if (Test-Path -LiteralPath $fp) { $d = [IO.File]::ReadAllBytes($fp) }
        if ($d -and $d.Length -eq $m.font2.size -and [Text.Encoding]::ASCII.GetString($d, 84, 4) -eq 'DXT5' -and [BitConverter]::ToInt32($d, 12) -eq 512 -and [BitConverter]::ToInt32($d, 16) -eq 1024) {
            if (-not (Test-Path -LiteralPath $fb)) { Copy-Item -LiteralPath $fp -Destination $fb -Force }
            foreach ($bl in $m.font2.blocks) { $x = [Convert]::FromBase64String($bl[1]); [Array]::Copy($x, 0, $d, [int]$bl[0], $x.Length) }
            [IO.File]::WriteAllBytes($fp, $d)
            Write-Host '  Added the purple and brown team colour icons and the custom battle stat pictures'
        } else { Write-Host '  Data\Interface\Font2.dds is missing or not the usual size - the purple and brown colour icons will be blank.' -ForegroundColor Yellow }
    } catch { Write-Host '  Could not add the purple and brown colour icons (Font2.dds) - everything else is installed.' -ForegroundColor Yellow }
}
if ($optSkip.Count) {
    Write-Host ("  Gerald's new voice lines / subtitles were not added to {0} file(s) - they are missing or not the Steam English" -f $optSkip.Count) -ForegroundColor Yellow
    Write-Host '  version (the game keeps its own voice and text there). Everything else is installed.' -ForegroundColor Yellow
}
Write-Host ''
Write-Host "  Done - Battle for Bersia MP v$($m.ver) is installed. Start KUF Heroes from Steam as usual." -ForegroundColor Green
Write-Host '  (If Steam verifies the game files it restores the originals - just run this installer again.)'
'''.replace('@VER@', ver)
out = BAT.replace('\n', '\r\n') + '#PAYLOAD\r\n' + '\r\n'.join(lines) + '\r\n'
_os_.makedirs(ROOT + 'dist', exist_ok=True)
fn = ROOT + 'dist/BattleForBersiaMP_v%s_Install.bat' % ver
open(fn, 'w', newline='').write(out)
print(fn, len(out), 'targets', [(m['path'], m['len']) for m in meta])
