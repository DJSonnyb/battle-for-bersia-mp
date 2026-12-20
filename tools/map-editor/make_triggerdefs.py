"""Builds triggerdefs.js for Bersia Map Forge's Triggers panel (2026-12-07).

Source: the codex reference of the mission-script conditions and actions (docs/systems/mission-scripting.md),
the parameter value types seen in the shipped battle stages (int / float / string) and the ability list.
Usage: python3 make_triggerdefs.py <codex docs dir> <ptypes.json>   (ptypes.json: {"C"|"A": {code: {"<types>": count}}})

Every condition and action keeps its game code and parameter count. "hide" marks the ones the editor does not offer:
  - campaign / world map / briefing only, invasion wave machinery (the Waves panel writes those);
  - ones that do nothing in this game version, or are always false;
  - ones that read one PC's own state (its own player, camera, selection, cut-scene skip button, input), which would make
    the script run differently on each PC in an online game (checked in the decompiled code: CGame::GetLocalPlayer users);
  - frame rate, pause, scripted cameras (need camera files a custom map does not have), lip-sync.
"""
import json, re, sys

DOCS, PT = sys.argv[1], sys.argv[2]
ptypes = json.load(open(PT))

HIDE_C = {30: 'uses each PC\'s own view (online desync)', 43: 'uses each PC\'s own view (online desync)', 60: 'selection is per PC',
          36: 'camera is per PC', 37: 'cut-scene skip button is per PC', 40: 'reads the local player',
          52: 'always false in this game', 61: 'works only in default Invasion (the wave maps\' reward EXP), set by the game', 62: 'always false in this game', 27: None}
HIDE_A = {15: 'needs a camera file', 16: 'needs a camera file', 57: 'needs a camera file', 21: 'cursor is per PC', 34: 'cut-scene skipping',
          58: 'letterbox: Start skips it on one PC only', 59: 'letterbox', 78: 'frame rate', 79: 'frame rate', 76: 'Crusaders logo',
          92: 'aiming is per PC', 96: 'gives EXP to the local player only', 107: 'keeps the local player\'s troops only',
          116: 'lip-sync file', 117: 'lip-sync file', 119: 'input is per PC', 120: 'input is per PC', 128: 'reads the local player\'s officers',
          138: 'local player only', 139: 'local player only', 140: 'noise meter', 147: 'selection is per PC', 157: 'pause', 158: 'pause',
          163: 'switches the script off', 164: 'switches the script off', 165: 'campaign', 167: 'local player', 172: 'campaign',
          173: 'does nothing on PC', 177: 'campaign', 178: 'campaign', 179: 'campaign', 180: 'campaign', 181: 'campaign', 182: 'cut-scene skipping',
          183: 'Waves panel', 184: 'Waves panel', 185: 'Waves panel', 186: 'Waves panel', 187: 'world map', 188: 'sound volume', 189: 'sound volume',
          56: 'random value', 103: 'needs the dam map', 104: 'needs the dam map', 108: 'dummy troops', 12: 'route points', 165.1: ''}
NOOP = {19, 36, 47, 65, 87, 121, 126, 159, 166}

# short titles (sentence case) for the ones people will use most; the rest are made from the code name
TITLE = {
 # conditions
 0: 'Time since the battle started', 1: 'Time since a time mark', 2: 'Troop is in an area', 6: 'Two troops are within a distance', 7: 'Troop is attacking a player',
 8: 'Troop is being attacked', 9: 'Troop is in melee', 10: 'Troop is using an ability', 12: 'Troop\'s leader is dead', 13: 'Troop HP %',
 14: 'Troop leader HP %', 15: 'A prop kind is in an area', 17: 'Prop (wall, gate) HP %', 19: 'Variable value', 20: 'All of a player\'s troops are beaten',
 22: 'All of a player\'s troops are in an area', 23: 'Troop is NOT in an area', 24: 'Troop attacked another troop', 25: 'No troop of a player is in an area',
 26: 'A troop of a player is in an area', 28: 'Player\'s hero is knocked down', 29: 'Troop\'s scout came back', 31: 'Troop is of a type', 32: 'A troop of a type is in an area',
 33: 'Troop is not fighting', 34: 'Player\'s total HP %', 35: 'Fire is burning in an area', 38: 'A mine is in an area', 39: 'A trap is in an area',
 41: 'Player is fighting', 42: 'The dam is open', 44: 'A ranged troop of a player is in an area', 45: 'A player\'s troops are within a distance of a troop',
 46: 'Two players\' troops are within a distance', 47: 'Player is in melee', 48: 'Player has the sun at their back', 49: 'Player is attacking a troop',
 50: 'Player is not fighting', 51: 'Troop took an unblockable hit', 53: 'Flood water is in an area', 54: 'Player\'s SP', 55: 'Troop formation spacing',
 56: 'Troop attacked a player', 57: 'Troop was hit by the flood', 58: 'Troop attacks facing the sun', 59: 'Player\'s scout is NOT in an area',
 3: 'Troop\'s scout stopped in an area', 4: 'Troop\'s scout is in an area', 5: 'Troop\'s scout is near a troop', 11: 'Troop and the sun',
}
TITLE_A = {
 0: 'Switch a trigger on', 1: 'Switch a trigger off', 2: 'Set a time mark', 3: 'Show a point on the minimap', 4: 'Hide the minimap point',
 5: 'Flash a troop on the minimap', 6: 'Character says a line', 7: 'Troop setting', 8: 'Troop appears (enable)', 9: 'Troop leaves (disable)',
 10: 'Troop walks to an area', 11: 'Troop runs to an area', 13: 'Troop follows a troop', 14: 'Troop stops', 17: 'Troop retreats to an area',
 18: 'Troop attacks a troop', 20: 'Troop cheers', 22: 'Reset all triggers', 23: 'Give SP to a player', 24: 'The river floods', 25: 'Troop changes side',
 26: 'Troop uses an ability on an area', 27: 'Troop uses an ability on a troop', 28: 'Troop attacks a troop\'s leader', 29: 'Hide shown variables',
 32: 'Add to a variable', 33: 'Show a variable on screen', 35: 'Wipe out a troop', 37: 'Remove a prop', 38: 'Open a gate', 39: 'Close a gate',
 49: 'Mission complete (players win)', 50: 'Mission failed (players lose)', 51: 'Wait (seconds)', 52: 'Repeat these actions from the start',
 53: 'Let this trigger fire again', 54: 'Show a subtitle (waits)', 55: 'Set a variable', 60: 'Show a subtitle for N seconds', 61: 'Let another trigger fire again',
 62: 'Troop leader signals', 63: 'Block an area', 64: 'Open an area', 66: 'Give a troop AI orders', 67: 'Switch a troop\'s AI on', 68: 'Switch a troop\'s AI off',
 69: 'Bring a troop back in one of 6 areas', 70: 'Show a text at a screen spot (stays in fades)', 71: 'Snow', 72: 'Stop the snow', 73: 'Camera follows a troop',
 74: 'Camera stops following', 75: 'Bring a troop back in an area', 77: 'Show a text at a screen spot', 80: 'Motion blur on', 81: 'Motion blur off',
 82: 'Troop speed', 83: 'Troop normal speed', 84: 'Rain', 85: 'Stop the rain', 86: 'Wind', 88: 'Start the water attack', 89: 'Character says a line for N seconds',
 90: 'Troop leader can\'t be hurt', 91: 'Troop leader can be hurt again', 93: 'Keep a troop inside an area', 94: 'Let a troop leave its area',
 95: 'Move a troop to an area at once', 97: 'Show an area on the minimap', 98: 'Hide the area on the minimap', 99: 'Message window text (5 s)',
 100: 'Troop fires a signal arrow', 101: 'Fade in', 102: 'Fade out', 105: 'Remove a player\'s troops inside an area', 106: 'Remove a player\'s troops outside an area',
 109: 'Collapse a wall', 110: 'Play music', 111: 'Stop the music', 112: 'Start flashing a troop on the minimap', 113: 'Stop flashing the troop',
 114: 'Heal a troop fully', 115: 'Lower a troop\'s HP to %', 118: 'Fire spread speed', 122: 'Fire spread range', 123: 'Set fire to an area',
 124: 'Regnier goes berserk', 125: 'Regnier\'s berserk finisher', 127: 'Sink a troop into the ground', 129: 'Mark a troop on the minimap', 130: 'Remove the minimap mark',
 131: 'Show a variable gauge with a portrait', 132: 'Hide the variable gauge', 133: 'Troop plays an animation', 135: 'Troop shoots at an area', 136: 'Troop shoots at a prop',
 137: 'Set an AI path (up to 8 areas)', 141: 'Music volume', 142: 'Fade the music', 143: 'Flash a player\'s troops in an area', 144: 'Set a wall\'s HP',
 145: 'Troop can\'t be hurt', 146: 'Troop can be hurt again', 148: 'Minimap on', 149: 'Minimap off', 150: 'Show prop HP bars', 151: 'Show troop HP bars',
 152: 'Bring a troop back away from a player', 153: 'Scatter traps in an area', 154: 'Scatter mines in an area', 155: 'River back to normal',
 160: 'Character says one of up to 5 lines (random)', 161: 'Bring back a player\'s troops in an area', 162: 'Stop all of a player\'s troops',
 168: 'Fire and smoke in an area', 169: 'Water splash in an area', 170: 'Screen glow', 171: 'Count a player\'s kills into a variable', 174: 'Change the sky and light',
 175: 'Remove traps in an area', 176: 'Small fires in an area',
}
CAT_A = [('Troops', [7, 8, 9, 10, 11, 13, 14, 17, 18, 20, 25, 26, 27, 28, 35, 62, 66, 67, 68, 69, 75, 82, 83, 90, 91, 93, 94, 95, 100, 105, 106, 114, 115, 124, 125, 127, 133, 135, 136, 137, 145, 146, 152, 161, 162]),
         ('Story and text', [6, 54, 60, 70, 77, 89, 99, 160]),
         ('Minimap and screen', [3, 4, 5, 29, 33, 73, 74, 80, 81, 97, 98, 101, 102, 112, 113, 129, 130, 131, 132, 143, 148, 149, 150, 151, 170]),
         ('World: weather, fire, props, music', [23, 24, 37, 38, 39, 63, 64, 71, 72, 84, 85, 86, 88, 109, 110, 111, 118, 122, 123, 141, 142, 144, 153, 154, 155, 168, 169, 174, 175, 176]),
         ('Script: wait, variables, triggers', [0, 1, 2, 22, 32, 51, 52, 53, 55, 61, 171]),
         ('Mission end', [49, 50])]
CAT_C = [('Troops', [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 23, 24, 29, 31, 33, 51, 55, 56, 57, 58]),
         ('Players', [20, 22, 25, 26, 28, 32, 34, 41, 44, 45, 46, 47, 48, 49, 50, 54, 59]),
         ('World', [15, 17, 35, 38, 39, 42, 53]),
         ('Time and variables', [0, 1, 19])]

def kindtype(kind, name):
    k = kind.strip()
    if k in ('float', 'distance', 'speed') or k.startswith('float'): return 'f'
    if k.startswith('string') or k == 'TextID-as-string': return 's'
    return 'i'

def parse(sec_name):
    out, on = [], False
    for l in open(DOCS + '/systems/mission-scripting.md', encoding='utf-8'):
        if l.startswith('## '): on = l.startswith(sec_name)
        if not on or not re.match(r'\| \d+ \|', l): continue
        c = [x.strip() for x in l.strip().strip('|').split(' | ')]
        code = int(c[0]); name = re.match(r'`(\w+)`', c[1]).group(1)
        params = []
        if c[2] != '(none)':
            for ps in c[2].split('<br>'):
                ps = re.sub(r'\[(code|loop)[^\]]*\]', '', ps).strip()
                m = re.match(r'p(\d+) ([^:]+): (\S+)', ps)
                if m: params.append({'k': m.group(2).strip(), 'n': m.group(3).strip()})
        mean = re.sub(r'\(「.*?」\)', '', c[3]); mean = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', mean); mean = re.sub(r'`', '', mean).strip()
        for _ in range(3): mean = re.sub(r'\s*\([^()]*(FUN_|0x|Execute|Check|vtable|DAT_)[^()]*\)', '', mean)   # no code addresses in the editor
        mean = re.sub(r'(Check|Execute|K2\w+::vfunction\d+) 0x[0-9a-fA-F]+ ?', '', mean); mean = re.sub(r'\b(FUN|DAT)_[0-9a-fA-F]+\b ?', '', mean)
        mean = re.sub(r'\s+([.,;])', r'\1', mean)
        used = c[4]
        out.append((code, name, params, mean, used))
    return out

def build(kind, rows):
    res = []
    hide = HIDE_C if kind == 'C' else HIDE_A
    titles = TITLE if kind == 'C' else TITLE_A
    cats = CAT_C if kind == 'C' else CAT_A
    seen = set()
    for code, name, params, mean, used in rows:
        if (kind, code) in seen: continue
        seen.add((kind, code))
        sig = None
        if str(code) in ptypes.get(kind, {}): sig = max(ptypes[kind][str(code)].items(), key=lambda x: x[1])[0]
        for i, p in enumerate(params):
            p['t'] = {'0': 'i', '1': 'f', '2': 's', '3': 'i'}[sig[i]] if sig and i < len(sig) else kindtype(p['k'], p['n'])
        h = None
        if code >= 300: h = 'world map / briefing'
        elif code in hide and hide[code]: h = hide[code]
        elif kind == 'A' and code in NOOP: h = 'does nothing in this game'
        if kind == 'C' and code == 27: h = None
        cat = next((n for n, l in cats if code in l), None)
        if not h and not cat: h = 'not sorted'   # keep the list honest: anything new must be looked at
        res.append({'code': code, 'id': name, 'title': titles.get(code) or (name.split('_', 1)[1].replace('_', ' ').capitalize()),
                    'p': [{'k': p['k'], 'n': p['n'], 't': p['t']} for p in params], 'd': mean[:420], 'cat': cat, 'hide': h,
                    'used': used})
    return res

C = build('C', parse('## Condition reference'))
A = build('A', parse('## Action reference'))
C = [x for x in C if x['code'] != 27] + [{'code': 27, 'id': 'CON_ALWAYS_TRUE', 'title': 'Always (at the start)', 'p': [], 'd': 'Always true: the trigger fires straight away when the battle starts.', 'cat': 'Time and variables', 'hide': None, 'used': ''}]

abil = []
for l in open(DOCS + '/game-data/abilities-and-skills.md', encoding='utf-8'):
    m = re.match(r'\| (\d+) \| ABILITY_\w+ \| ([^|]+) \|', l)
    if m and int(m.group(1)) == len(abil): abil.append(m.group(2).strip())
assert len(abil) == 57, len(abil)

PORTRAITS = [(0, 'Gerald'), (1, 'Kendal'), (2, 'Regnier'), (3, 'Lucretia'), (4, 'Ellen'), (5, 'Rupert'), (6, 'Thomas'), (7, 'Duane'), (8, 'Leinhart'),
             (9, 'Ogre'), (10, 'Cirith'), (11, 'Morene'), (12, 'Lich'), (13, 'Infantry 2'), (14, 'Knight 3'), (15, 'Orc infantry'), (16, 'Orc infantry 2'),
             (17, 'Dwarf'), (18, 'Elf'), (19, 'Ogre 1'), (20, 'Ogre 2'), (21, 'Dark elf leader 2'), (22, 'Orc leader 3'), (23, 'Leader 4'), (24, 'Leader 5'),
             (25, 'Cavalry 15'), (26, 'Dark elf 2'), (27, 'Dark elf leader 7'), (28, 'Cavalry 13'), (29, 'Infantry 14'), (30, 'Walter'), (31, 'Paladin'),
             (32, 'Cavalry 14'), (33, 'Leader 16'), (34, 'Ogre 3'), (35, 'Wizard'), (36, 'Encablossa'), (37, 'Wizard 3'), (38, 'Knight leader 13'),
             (39, 'Elf 3'), (40, 'Elf 4'), (41, 'Wizard 4'), (42, 'Dwarf 3'), (43, 'Lich 3'), (44, 'Ogre 4'), (45, 'Dark elf leader 8'), (46, 'Dark elf leader 9'),
             (47, 'Dark elf 3'), (48, 'Dark elf 4'), (49, 'Dark elf leader 10'), (50, 'Lich 4'), (51, 'Ogre 5'), (52, 'Knight leader 14'), (53, 'Ellen 1'),
             (54, 'Elf (2)'), (55, 'Elf 1'), (56, 'Dark elf'), (57, 'Dwarf 1'), (58, 'Dwarf 2')]
# from the game's speaker table 0xA4C308 (59 x {portrait, unit type, look}); names = unit type + look

nh = lambda L: sum(1 for x in L if not x['hide'])
with open('triggerdefs.js', 'w') as f:
    f.write('/* generated by make_triggerdefs.py from the codex mission-script reference - do not edit by hand */\n')
    f.write('const TRIG_C = ' + json.dumps(C, ensure_ascii=False) + ';\n')
    f.write('const TRIG_A = ' + json.dumps(A, ensure_ascii=False) + ';\n')
    f.write('const ABILITY_NAMES = ' + json.dumps(abil) + ';\n')
    f.write('const PORTRAIT_NAMES = ' + json.dumps([n for _, n in PORTRAITS]) + ';\n')
    f.write("if (typeof module !== 'undefined') module.exports = { TRIG_C, TRIG_A, ABILITY_NAMES, PORTRAIT_NAMES };\n")
print('conditions', len(C), 'offered', nh(C), '| actions', len(A), 'offered', nh(A))
for x in C + A:
    if x['hide'] == 'not sorted': print('NOT SORTED', x['code'], x['id'])
