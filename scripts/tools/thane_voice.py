"""Thane's voice (USER 2026-12-16 12:55: "Voice lines would have to use iddys for now"): the hero's own cue list
Data\\SysVoice\\<lang>\\S_PLR_THANE.xsb, played by his troop view (K2TroopViewBase picks S_PLR_<hero> by character; net/thane.c
th_svoice gives character 74 this one) from Iddy's dwarf recordings in W_DWF_Report.xwb (scripts/tools/dwarf_voice.py, loaded at
every battle by dw_load) - no new waves.

The cue list has Rupert's 32 cues in Rupert's order (S_PLR_RUPERT: 24 troop cues + 8 spell cues; the game plays them by number),
and the same cues voiced as his: attack / attack_c, frm_max / frm_norm / frm_min, melee / melee_c, move, retreat, select /
select_c, stop, victory / victory_c - each with the takes the dwarves' own cue list (assets/dwarf/S_HIR_DW.xsb) has for that cue.
Rupert's silent cues (attacked, critical, defeated, special1-3, stop_attack, the spells - the reporter or the shared banks speak
those) stay silent events. Name hash table and name flags: S_PLR_RUPERT's (same 32 names).

  thane_voice.py assets/dwarf/S_HIR_DW.xsb OUTDIR          (the old build, on the dwarves' takes)

Since 2026-12-17 (USER recorded Thane's own lines: assets/voice_src/thane/thane_*.mp3, from the script "Voice line scripts: Arein
High Knights and Thane") Thane has his OWN waves: W_THN_Voice.xwb (Data\\SysVoice, streaming PCM 22.05 kHz mono like W_DWF_Report,
loaded at every battle by make_kuf dw_load) and S_PLR_THANE.xsb points at it:
  thane_voice.py --own TAKES OUTDIR     (TAKES = dwarf_voice_prep.py assets/voice_src/thane TAKES thane_)
  attack / attack_c = attack 1-2; frm_max / norm / min = form_open / standard / closed; melee / melee_c = melee; move = move 1-3;
  retreat; select = select 1-3; select_c (in combat) = select_battle; stop; victory / victory_c = victory - Rupert's 16 waves, slot
  for slot. The shouts / pain takes are not in this bank (they belong to the unit sound bank S_Unit, not the voice list)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CUES = ['attack', 'attacked', 'attacked_c', 'attack_c', 'critical', 'critical_c', 'defeated', 'defeated_c', 'frm_max', 'frm_min',
        'frm_norm', 'melee', 'melee_c', 'move', 'retreat', 'select', 'select_c', 'special1', 'special2', 'special3', 'stop',
        'stop_attack', 'victory', 'victory_c', '_blizzard', '_curatio', '_darkmist', '_lightning', '_meteor', '_null', '_silence', '_vine']
VOICED = ['attack', 'attack_c', 'frm_max', 'frm_min', 'frm_norm', 'melee', 'melee_c', 'move', 'retreat', 'select', 'select_c', 'stop',
          'victory', 'victory_c']   # the cues S_PLR_RUPERT has waves for
HASH = bytes.fromhex('08001a00ffffffff0c0019001d00ffff1c000b001f00010002000d000600ffffffffffff09000700040003000000ffff1500ffffffffffff0f00ffff10000e00')
NAMEFLAGS = [65535, 22, 65535, 19, 5, 10, 65535, 17, 65535, 65535, 18, 27, 65535, 65535, 65535, 24, 20, 65535, 23, 65535, 65535, 65535,
             65535, 65535, 65535, 65535, 65535, 65535, 30, 65535, 65535, 65535]
HDR = bytes.fromhex('0007 00b4 0000 ff'.replace(' ', ''))          # S_PLR_RUPERT's sound header (category 7, volume b4)
EV8 = bytes.fromhex('0107 00b4 0000 ff2a 0001 b400000000 c05de803 01 0800002000 00ff00040000 16c6000000000000000000'.replace(' ', ''))
assert len(EV8) == 42

def crc_x25(d):
    c = 0xFFFF
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0x8408 if c & 1 else c >> 1
    return c ^ 0xFFFF

def dwarf_takes(path):
    """cue name -> wave indices (W_DWF_Report) from the dwarves' own cue list"""
    d = open(path, 'rb').read()
    o_sim, _, o_nm, _, _, _, o_wbn, o_hash, o_hv, o_snd = struct.unpack_from('<10I', d, 34)
    n = struct.unpack_from('<H', d, 19)[0]
    assert d[o_wbn:o_wbn + 64].rstrip(b'\0') == b'W_DWF_Report'
    out = {}
    for i in range(n):
        _, so = struct.unpack_from('<BI', d, o_sim + i * 5); no = struct.unpack_from('<I', d, o_hv + i * 6)[0]
        name = d[no:d.index(b'\0', no)].decode()
        if d[so] == 0:                                    # one wave
            w, b = struct.unpack_from('<HB', d, so + 9); assert b == 0; out[name] = [w]
        elif d[so + 20] == 3:                             # variations (dwarf_voice.snd layout; event 8 has 8 here)
            k = struct.unpack_from('<H', d, so + 33)[0]; out[name] = [struct.unpack_from('<H', d, so + 41 + 5 * j)[0] for j in range(k)]
        else: out[name] = []                              # event 8 (no wave)
    return out

def snd(off, waves):
    if len(waves) == 1:
        return HDR + bytes.fromhex('0c00') + struct.pack('<HB', waves[0], 0)
    n = len(waves); ln = 41 + 5 * n
    s = bytes.fromhex('0107 00b4 0000 ff'.replace(' ', '')) + struct.pack('<H', ln) + b'\x01'
    s += b'\xb4' + struct.pack('<I', off + 19) + bytes.fromhex('c05de803')
    s += bytes.fromhex('01' '03000020' '0000' 'ff' '0c00' '00000000') + struct.pack('<H', n) + bytes.fromhex('0000ffffffff')
    for w in waves: s += struct.pack('<HBBB', w, 0, 0, 0)
    assert len(s) == ln
    return s

def xsb(T, bank=b'W_DWF_Report'):
    o_wbn = 0x8a; o_snd = o_wbn + 64
    sounds = b''; soff = []
    for c in CUES:
        off = o_snd + len(sounds); soff.append(off)
        if c in VOICED: assert T.get(c), c; sounds += snd(off, T[c])
        else: s = bytearray(EV8); s[11:15] = struct.pack('<I', off + 19); sounds += bytes(s)
    N = len(CUES); o_sim = o_snd + len(sounds); o_hash = o_sim + N * 5; o_hv = o_hash + len(HASH); o_nm = o_hv + N * 6
    names = b''; noff = []
    for c in CUES: noff.append(o_nm + len(names)); names += c.encode() + b'\0'
    h = bytearray(0x8a)
    h[0:4] = b'SDBK'; struct.pack_into('<HH', h, 4, 46, 43); struct.pack_into('<II', h, 10, 0xADED7DF5, 0x01D61DED)
    h[18] = 1; struct.pack_into('<HHHHBHHH', h, 19, N, 0, 0, N, 1, N, len(names), 0)
    struct.pack_into('<10I', h, 34, o_sim, 0xffffffff, o_nm, 0xffffffff, 0xffffffff, 0xffffffff, o_wbn, o_hash, o_hv, o_snd)
    h[74:74 + 64] = b'S_PLR_THANE'.ljust(64, b'\0')
    out = bytes(h) + bank.ljust(64, b'\0') + sounds
    out += b''.join(b'\x04' + struct.pack('<I', s) for s in soff) + HASH
    out += b''.join(struct.pack('<IH', n, f) for n, f in zip(noff, NAMEFLAGS)) + names
    assert len(names) == 275   # as S_PLR_RUPERT
    out = bytearray(out); struct.pack_into('<H', out, 8, crc_x25(out[18:]))
    return bytes(out)

RATE = 22050
OWN = {'attack': 'attack', 'attack_c': 'attack', 'frm_max': 'form_open', 'frm_norm': 'form_standard', 'frm_min': 'form_closed',
       'melee': 'melee', 'melee_c': 'melee', 'move': 'move', 'retreat': 'retreat', 'select': 'select', 'select_c': 'select_battle',
       'stop': 'stop', 'victory': 'victory', 'victory_c': 'victory'}
OWN_BANK = b'W_THN_Voice'

def xwb(name, pcm):
    """streaming XACT3 wave bank of PCM 16-bit RATE mono waves (dwarf_voice.py's layout)"""
    ALIGN = 2048; al = lambda x: (x + ALIGN - 1) // ALIGN * ALIGN
    meta = b''; data = b''
    for p in pcm:
        off = len(data); n = len(p) // 2
        fmt = 0 | (1 << 2) | (RATE << 5) | (2 << 23) | (1 << 31)
        meta += struct.pack('<6I', n << 4, fmt, off, len(p), 0, 0)
        data += p + b'\0' * (al(len(p)) - len(p))
    bank = struct.pack('<II', 0x1, len(pcm)) + name.ljust(64, b'\0') + struct.pack('<IIII', 24, 64, ALIGN, 0) + bytes.fromhex('f5137daded1dd601')
    o_bank = 52; o_meta = o_bank + 96; o_seek = o_meta + len(meta); o_data = al(o_seek)
    hdr = b'WBND' + struct.pack('<II', 46, 44) + struct.pack('<10I', o_bank, 96, o_meta, len(meta), o_seek, 0, 0, 0, o_data, len(data))
    x = hdr + bank + meta
    return x + b'\0' * (o_data - len(x)) + data

def own(takes_dir):
    """(T, pcm list) from the prepared takes: the 14 voiced cues -> wave indices in W_THN_Voice"""
    import json, wave
    tk = json.load(open(os.path.join(takes_dir, 'takes.json')))
    order = []; idx = {}
    for g in sorted(set(OWN.values())):
        for f, _ in tk[g]: idx[f] = len(order); order.append(f)
    pcm = []
    for f in order:
        w = wave.open(os.path.join(takes_dir, f)); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
        pcm.append(w.readframes(w.getnframes()))
    return {c: [idx[f] for f, _ in tk[g]] for c, g in OWN.items()}, pcm

if __name__ == '__main__' and sys.argv[1] == '--own':
    T, pcm = own(sys.argv[2]); os.makedirs(sys.argv[3], exist_ok=True)
    x = xsb(T, OWN_BANK); open(os.path.join(sys.argv[3], 'S_PLR_THANE.xsb'), 'wb').write(x)
    w = xwb(OWN_BANK, pcm); open(os.path.join(sys.argv[3], 'W_THN_Voice.xwb'), 'wb').write(w)
    print('S_PLR_THANE.xsb', len(x), 'W_THN_Voice.xwb', len(w), len(pcm), 'waves', {c: T[c] for c in VOICED})
elif __name__ == '__main__':
    T = dwarf_takes(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True)
    x = xsb(T); open(os.path.join(sys.argv[2], 'S_PLR_THANE.xsb'), 'wb').write(x)
    print('S_PLR_THANE.xsb', len(x), {c: T[c] for c in VOICED})
