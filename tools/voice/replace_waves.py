"""Replace chosen recordings in XACT 3 story voice banks (Heroes Data\\Voice\\<LANG>\\<bank>.xwb) with new audio.

usage: replace_waves.py BANK_DIR NEW_DIR INDEX.csv OUT_DIR [RATE]
  INDEX.csv : column voice_cue (e.g. 0010_2172); NEW_DIR holds <voice_cue>.mp3 / .wav
  RATE      : sample rate of the new recordings in the bank (default 22050 - PCM 16-bit mono, as the dwarf voices)
Only the waves the cues play are replaced (found through the bank's .xsb); every other wave keeps its bytes, format and seek
table. The .xsb is untouched (cue -> wave numbers do not change). Replaced waves become PCM entries (format tag 0, no seek
table) - each entry of a non-compact bank carries its own format, so they sit beside the xWMA ones. Layout: codex
formats/audio-xact.md 4."""
import struct, sys, os, csv, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_lines import xsb_cues

def al(x, a): return (x + a - 1) // a * a

def pcm(path, rate):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(rate), '-f', 's16le', '-acodec', 'pcm_s16le', '-'],
                       capture_output=True)
    assert r.returncode == 0 and r.stdout, (path, r.stderr[:200])
    return r.stdout

def rebuild(xwb_in, replace, rate):
    """replace: {wave index: pcm bytes}. Returns the new bank bytes."""
    d = open(xwb_in, 'rb').read()
    assert d[:4] == b'WBND' and struct.unpack_from('<I', d, 4)[0] == 46
    reg = [list(struct.unpack_from('<II', d, 0x0C + 8 * i)) for i in range(5)]
    b = reg[0][0]
    flags, n = struct.unpack_from('<II', d, b)
    emsz, _, align, _ = struct.unpack_from('<IIII', d, b + 72)
    assert emsz == 24 and not flags & 0x20000, 'compact or odd entry size'
    meta = bytearray(d[reg[1][0]:reg[1][0] + reg[1][1]])
    seek = bytearray(d[reg[2][0]:reg[2][0] + reg[2][1]])
    data = d[reg[4][0]:reg[4][0] + reg[4][1]]
    out = bytearray(); offs = []
    for i in range(n):
        fl, fmt, off, ln, ls, ll = struct.unpack_from('<6I', meta, 24 * i)
        if i in replace:
            p = replace[i]
            fmt = 0 | (1 << 2) | (rate << 5) | (2 << 23) | (1 << 31)     # PCM, 1 channel, rate, block align 2, 16-bit
            fl = (len(p) // 2) << 4 | (fl & 0xF)                         # duration in samples, keep the flag bits
            w = p; ls = 0; ll = 0
            struct.pack_into('<I', seek, 4 * i, 0xFFFFFFFF)              # no seek table for PCM
        else:
            w = data[off:off + ln]
        start = al(len(out), align); out += bytes(start - len(out)); out += w
        struct.pack_into('<6I', meta, 24 * i, fl, fmt, start, len(w), ls, ll)
    out += bytes(al(len(out), align) - len(out))
    # same region order and alignment as the original: header, bank data, entry meta, seek tables, (names), wave data
    head = bytearray(d[:reg[4][0]])
    head[reg[1][0]:reg[1][0] + len(meta)] = meta
    head[reg[2][0]:reg[2][0] + len(seek)] = seek
    struct.pack_into('<II', head, 0x0C + 8 * 4, reg[4][0], len(out))
    return bytes(head) + bytes(out)

def raw_entry(xwb, i):
    """(meta 6 x u32, wave bytes, seek table u32 list or None) of entry i - copied as stored."""
    d = open(xwb, 'rb').read() if isinstance(xwb, str) else xwb
    reg = [struct.unpack_from('<II', d, 0x0C + 8 * k) for k in range(5)]
    n = struct.unpack_from('<I', d, reg[0][0] + 4)[0]
    m = list(struct.unpack_from('<6I', d, reg[1][0] + 24 * i))
    w = d[reg[4][0] + m[2]:reg[4][0] + m[2] + m[3]]
    so = struct.unpack_from('<I', d, reg[2][0] + 4 * i)[0] if reg[2][1] else 0xFFFFFFFF
    st = None
    if so != 0xFFFFFFFF:
        q = reg[2][0] + 4 * n + so; k = struct.unpack_from('<I', d, q)[0]; st = list(struct.unpack_from('<%dI' % k, d, q + 4))
    return m, w, st

def swap_entries(xwb_in, repl):
    """repl: {entry index: (meta, wave bytes, seek list)} from raw_entry of another bank (same kind of format).
    Rebuilds entry metadata, seek tables and wave data; every other entry is copied as stored."""
    d = open(xwb_in, 'rb').read()
    reg = [list(struct.unpack_from('<II', d, 0x0C + 8 * k)) for k in range(5)]
    b = reg[0][0]; flags, n = struct.unpack_from('<II', d, b); emsz, _, align, _ = struct.unpack_from('<IIII', d, b + 72)
    assert emsz == 24 and not flags & 0x20000 and reg[3][1] == 0 and reg[1][0] < reg[2][0] < reg[4][0]
    ents = [repl[i] if i in repl else raw_entry(d, i) for i in range(n)]
    meta = bytearray(); offs = []; tabs = bytearray(); data = bytearray()
    for m, w, st in ents:
        start = al(len(data), align); data += bytes(start - len(data)); data += w
        if st is None: offs.append(0xFFFFFFFF)
        else: offs.append(len(tabs)); tabs += struct.pack('<I%dI' % len(st), len(st), *st)
        meta += struct.pack('<6I', m[0], m[1], start, len(w), m[4], m[5])
    data += bytes(al(len(data), align) - len(data))
    seek = struct.pack('<%dI' % n, *offs) + bytes(tabs)
    seek_off = reg[2][0]
    data_off = max(reg[4][0], al(seek_off + len(seek), align))
    head = bytearray(d[:reg[2][0]]); head[reg[1][0]:reg[1][0] + len(meta)] = meta
    head += seek; head += bytes(data_off - len(head))
    struct.pack_into('<II', head, 0x0C + 8 * 2, seek_off, len(seek))
    struct.pack_into('<II', head, 0x0C + 8 * 4, data_off, len(data))
    return bytes(head) + bytes(data)

def main():
    bank_dir, new_dir, index, out_dir = sys.argv[1:5]
    rate = int(sys.argv[5]) if len(sys.argv) > 5 else 22050
    os.makedirs(out_dir, exist_ok=True)
    rows = list(csv.DictReader(open(index, encoding='utf-8')))
    by_bank = {}
    for r in rows: by_bank.setdefault(r['voice_cue'].split('_')[0], []).append(r['voice_cue'])
    for bank, cues in sorted(by_bank.items()):
        cmap, bnames = xsb_cues(os.path.join(bank_dir, bank + '.xsb'))
        rep = {}
        for c in cues:
            ws = cmap[c.lower()]
            assert len(ws) == 1 and ws[0][0] == 0, (bank, c, ws)            # one wave, in this bank
            src = next(os.path.join(new_dir, c + e) for e in ('.wav', '.mp3') if os.path.exists(os.path.join(new_dir, c + e)))
            rep[ws[0][1]] = pcm(src, rate)
        nb = rebuild(os.path.join(bank_dir, bank + '.xwb'), rep, rate)
        open(os.path.join(out_dir, bank + '.xwb'), 'wb').write(nb)
        print('%s.xwb: %d of its waves replaced, %d -> %d bytes' % (bank, len(rep), os.path.getsize(os.path.join(bank_dir, bank + '.xwb')), len(nb)))

if __name__ == '__main__': main()
