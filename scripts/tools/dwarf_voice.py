"""Dwarf troop voices (Iddy's recordings, USER 2026-11-27) -> XACT3 banks the game loads like its own troop voices.

  Data\\SysVoice\\W_DWF_Report.xwb        one streaming wave bank (PCM 22.05 kHz mono), loaded at every battle (dw_load)
  Data\\SysVoice\\<lang>\\S_<R>_DW.xsb     the troop's cue list for each reporter R (HIR VEL ECL HEX), loaded for job 56
                                         through voicetab ("DW") exactly like S_<R>_HF.xsb for Heavy Infantry.
The sound bank has the same 24 cues, in the same order, as every troop bank (the code plays them by number); cues with
several takes play one at random (XACT "play wave" variation, as the Heavy Infantry select / move / attack cues do).
Input: the processed takes in a folder (scripts/tools/dwarf_voice_prep.py output), names <cue group>_<n>_<k>.wav.
  dwarf_voice.py TAKES OUT [BANK CODE]   (default W_DWF_Report DW; the Arein High Knights (USER's recordings 2026-12-17):
                                          W_AHK_Report AK)"""
import struct, sys, os, glob, json, wave
SRC, OUT = sys.argv[1], sys.argv[2]
BANK, CODE = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ('W_DWF_Report', 'DW')
RATE = 22050

def crc_x25(d):
    c = 0xFFFF
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0x8408 if c & 1 else c >> 1
    return c ^ 0xFFFF

# ---- wave bank ----
takes = json.load(open(SRC + '/takes.json'))
order = [];  idx = {}
for grp in sorted(takes):
    for f, _ in takes[grp]:
        idx[f] = len(order); order.append(f)
pcm = []
for f in order:
    w = wave.open(SRC + '/' + f); assert w.getframerate() == RATE and w.getnchannels() == 1 and w.getsampwidth() == 2
    pcm.append(w.readframes(w.getnframes()))
ALIGN = 2048
def al(x): return (x + ALIGN - 1) // ALIGN * ALIGN
meta = b''; data = b''
for p in pcm:
    off = len(data); n = len(p) // 2
    fmt = 0 | (1 << 2) | (RATE << 5) | (2 << 23) | (1 << 31)
    meta += struct.pack('<6I', n << 4, fmt, off, len(p), 0, 0)
    data += p + b'\0' * (al(len(p)) - len(p))
name = BANK.encode()
bank = struct.pack('<II', 0x1, len(pcm)) + name.ljust(64, b'\0') + struct.pack('<IIII', 24, 64, ALIGN, 0) + bytes.fromhex('f5137daded1dd601')
assert len(bank) == 96
o_bank = 52; o_meta = o_bank + 96; o_seek = o_meta + len(meta); o_data = al(o_seek)
hdr = b'WBND' + struct.pack('<II', 46, 44) + struct.pack('<10I', o_bank, 96, o_meta, len(meta), o_seek, 0, 0, 0, o_data, len(data))
xwb = hdr + bank + meta
xwb += b'\0' * (o_data - len(xwb)) + data
open(OUT + '/%s.xwb' % BANK, 'wb').write(xwb)

# ---- sound bank (24 cues; layout of the game's troop banks) ----
CUES = ['attack', 'attacked', 'attacked_c', 'attack_c', 'critical', 'critical_c', 'defeated', 'defeated_c', 'frm_max', 'frm_min',
        'frm_norm', 'melee', 'melee_c', 'move', 'retreat', 'select', 'select_c', 'special1', 'special2', 'special3', 'stop',
        'stop_attack', 'victory', 'victory_c']
def grp(g, k=None):
    t = [idx[f] for f, _ in takes[g]]
    return t if k is None else [t[k % len(t)]]
PLAN = {'attack': grp('attack'), 'attack_c': grp('attack'), 'attacked': grp('attacked', 0), 'attacked_c': grp('attacked', 1),
        'critical': grp('critical', 0), 'critical_c': grp('critical', 1), 'defeated': grp('defeated', 0), 'defeated_c': grp('defeated', 1),
        'frm_max': grp('form_open'), 'frm_norm': grp('form_standard'), 'frm_min': grp('form_closed'),
        'melee': grp('melee'), 'melee_c': grp('melee'), 'move': grp('move'), 'retreat': grp('retreat'),
        'select': grp('select'), 'select_c': grp('select'), 'stop': grp('stop'), 'victory': grp('victory'), 'victory_c': grp('victory')}
# special1-3 / stop_attack: the troop banks' "event 8" sound (no wave), as in every troop bank
EV8 = bytes.fromhex('0107 00a0 0000 ff2a 0001 b400000000 c05de803 01 0800002000 00ff00040000 16c6000000000000000000'.replace(' ', ''))
assert len(EV8) == 42
# cue name hash table / name entries of the troop banks (same 24 names in every one)
HASH = bytes.fromhex('08000b00ffff07000f0013001000ffff1500ffffffff010002000300ffffffffffffffff0900ffff0400ffff00000e00')
NAMEFLAGS = [6, 65535, 5, 13, 12, 10, 65535, 17, 65535, 65535, 23, 65535, 65535, 65535, 65535, 18, 20, 22] + [65535] * 6
# cue volume byte (XACT: 0xB4 = 0 dB, 0xA0 = about -2 dB, the game's troop banks). USER 2026-12-19 13:47 ("iddys dwarf voice
# lines now sound too quiet ... match thanes gain level"): the dwarves get Thane's 0xB4 (S_PLR_RUPERT's); the waves are already the
# same loudness (-16.5 LUFS). Other banks made with this tool (High Knights AK) keep 0xA0.
VOL = 0xB4 if CODE == 'DW' else 0xA0
def snd(off, waves):
    if len(waves) == 1:
        return bytes.fromhex('0007 00'.replace(' ', '')) + bytes([VOL]) + bytes.fromhex('0000 ff0c 00'.replace(' ', '')) + struct.pack('<HB', waves[0], 0)
    n = len(waves); ln = 41 + 5 * n
    s = bytes.fromhex('0107 00'.replace(' ', '')) + bytes([VOL]) + bytes.fromhex('0000 ff'.replace(' ', '')) + struct.pack('<H', ln) + b'\x01'
    s += b'\xb4' + struct.pack('<I', off + 19) + bytes.fromhex('c05de803')
    s += bytes.fromhex('01' '03000020' '0000' 'ff' '0c00' '00000000') + struct.pack('<H', n) + bytes.fromhex('0000ffffffff')
    for w in waves: s += struct.pack('<HBBB', w, 0, 0, 0)
    assert len(s) == ln
    return s
def xsb(rep):
    o_wbn = 0x8a; o_snd = o_wbn + 64
    sounds = b''; soff = []
    for c in CUES:
        off = o_snd + len(sounds); soff.append(off)
        if c in PLAN: sounds += snd(off, PLAN[c])
        else: s = bytearray(EV8); s[11:15] = struct.pack('<I', off + 19); sounds += bytes(s)
    o_sim = o_snd + len(sounds); o_hash = o_sim + 24 * 5; o_hv = o_hash + len(HASH); o_nm = o_hv + 24 * 6
    names = b''; noff = []
    for c in CUES: noff.append(o_nm + len(names)); names += c.encode() + b'\0'
    h = bytearray(0x8a)
    h[0:4] = b'SDBK'; struct.pack_into('<HH', h, 4, 46, 43); struct.pack_into('<II', h, 10, 0xADED7DF5 & 0xffffffff, 0x01D61DED)
    h[18] = 1; struct.pack_into('<HHHHBHHH', h, 19, 24, 0, 0, 24, 1, 24, len(names), 0)
    struct.pack_into('<10I', h, 34, o_sim, 0xffffffff, o_nm, 0xffffffff, 0xffffffff, 0xffffffff, o_wbn, o_hash, o_hv, o_snd)
    h[74:74 + 64] = ('S_%s_%s' % (rep, CODE)).encode().ljust(64, b'\0')
    out = bytes(h) + BANK.encode().ljust(64, b'\0') + sounds
    out += b''.join(b'\x04' + struct.pack('<I', s) for s in soff) + HASH
    out += b''.join(struct.pack('<IH', n, f) for n, f in zip(noff, NAMEFLAGS)) + names
    out = bytearray(out); struct.pack_into('<H', out, 8, crc_x25(out[18:]))
    return bytes(out)
for r in ('HIR', 'VEL', 'ECL', 'HEX'):
    open(OUT + '/S_%s_%s.xsb' % (r, CODE), 'wb').write(xsb(r))
print('waves', len(pcm), 'xwb', len(xwb), 'xsb', len(xsb('HIR')))
