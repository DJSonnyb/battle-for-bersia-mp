#!/usr/bin/env python3
"""Test 55g (USER 2026-12-16, Iddy's video: "the elf ranger not using the d.elf archer voice lines"): Elf Ranger voices.

A troop's voice code (voicetab, job -> "HA", "DA", ...) names its cue list Data\\SysVoice\\<lang>\\S_<reporter>_<code>.xsb. Each
list plays two kinds of lines: the troop's own acknowledgements (select, move, attack, stop, formations, retreat - wave bank 0 =
the side's command bank W_HU_Cmd / W_DU_Cmd, where every troop has its own waves: Dark Elf Archer 0-13) and the reporter's battle
reports (attacked, critical, melee, defeated, victory, special1 - bank 1 = W_<reporter>_Report). The Elf Rangers (job 65) had the
Longbow's code HA; the Dark Elf Archer's lists exist only for the dark reporters (S_HEX_DA, S_VEL_DA) and their acknowledgements are
in W_DU_Cmd, which a human army does not load.

  Data\\SysVoice\\W_ELR_Cmd.xwb         the Dark Elf Archer's 14 acknowledgement lines (W_DU_Cmd 0-13, xWMA decoded -> PCM 22.05 kHz
                                       mono), one streaming bank loaded at every battle (make_kuf dw_load, beside the dwarves')
  Data\\SysVoice\\<lang>\\S_<R>_ER.xsb    code "ER": for the human reporters (HIR, ECL) = their Archer list (S_<R>_HA) with bank 0 ->
                                       W_ELR_Cmd and each acknowledgement -> the Dark Elf Archer's line for that cue (the lists have
                                       the same cues and takes); the reports stay the reporter's archer lines. For the dark
                                       reporters (HEX, VEL) = their Dark Elf Archer list with bank 0 -> W_ELR_Cmd (same waves).

  elfranger_voice.py ENG_SYSVOICE_DIR OUTDIR      (ENG_SYSVOICE_DIR: W_DU_Cmd.xwb, S_HIR_HA / S_ECL_HA / S_HEX_DA / S_VEL_DA.xsb)
"""
import struct, sys, os, subprocess, tempfile, wave
RATE = 22050
AVG = [12000, 24000, 4000, 6000, 8000, 20000, 2500]
BLK = [929, 1487, 1280, 2230, 8917, 8192, 4459, 5945, 2304, 1536, 1485, 1008, 2731, 4096, 6827, 5462, 1280]
NDA = 14                                    # the Dark Elf Archer's acknowledgements: W_DU_Cmd waves 0-13

def crc_x25(d):
    c = 0xFFFF
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0x8408 if c & 1 else c >> 1
    return c ^ 0xFFFF

def xwb_waves(path, idxs):
    """xWMA waves of an XACT3 wave bank -> PCM (s16, RATE, mono) via an XWMA RIFF file and ffmpeg"""
    d = open(path, 'rb').read(); assert d[:4] == b'WBND'
    seg = struct.unpack_from('<10I', d, 12); bo = seg[0]
    n = struct.unpack_from('<I', d, bo + 4)[0]; emsz = struct.unpack_from('<I', d, bo + 72)[0]
    mo, so, do_ = seg[2], seg[4], seg[8]
    soffs = struct.unpack_from('<%dI' % n, d, so)
    out = []
    with tempfile.TemporaryDirectory() as t:
        for i in idxs:
            fd, fmt, off, ln, _, _ = struct.unpack_from('<6I', d, mo + i * emsz)
            tag, ch, rate, ba = fmt & 3, (fmt >> 2) & 7, (fmt >> 5) & 0x3FFFF, (fmt >> 23) & 0xFF
            assert tag == 3, (i, tag)               # xWMA
            sp = so + n * 4 + soffs[i]; cnt = struct.unpack_from('<I', d, sp)[0]
            fc = struct.pack('<HHIIHHH', 0x161, ch, rate, AVG[ba >> 5], BLK[ba & 0x1F], 16, 0)
            dp = d[sp + 4:sp + 4 + cnt * 4]; data = d[do_ + off:do_ + off + ln]
            body = b'XWMA' + b'fmt ' + struct.pack('<I', len(fc)) + fc + b'dpds' + struct.pack('<I', len(dp)) + dp + b'data' + struct.pack('<I', len(data)) + data
            src, dst = os.path.join(t, 'w.xwma'), os.path.join(t, 'w.wav')
            open(src, 'wb').write(b'RIFF' + struct.pack('<I', len(body)) + body)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', str(RATE), '-sample_fmt', 's16', dst], check=True)
            w = wave.open(dst); out.append(w.readframes(w.getnframes())); w.close()
    return out

def build_xwb(name, pcm):
    """a streaming PCM wave bank, the layout of scripts/tools/dwarf_voice.py's W_DWF_Report"""
    ALIGN = 2048
    def al(x): return (x + ALIGN - 1) // ALIGN * ALIGN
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

def cue_waves(d):
    """{cue name: [(file offset of the wave entry, wave, bank)]} of a troop sound bank (simple and variation sounds)"""
    o_sim, _, o_nm, _, _, _, o_wbn, _, _, _ = struct.unpack_from('<10I', d, 34)
    ncue = struct.unpack_from('<H', d, 19)[0]
    names = [x.decode() for x in d[o_nm:].split(b'\0')[:ncue]]; out = {}
    for i in range(ncue):
        _, off = struct.unpack_from('<BI', d, o_sim + 5 * i)
        if d[off] == 0:
            assert d[off + 7:off + 9] == b'\x0c\x00', (names[i], d[off:off + 12].hex())
            out[names[i]] = [(off + 9,) + struct.unpack_from('<HB', d, off + 9)]
        else:
            ln = struct.unpack_from('<H', d, off + 7)[0]; k = d.find(b'\xff\x0c\x00\x00\x00\x00\x00', off, off + ln)
            assert k > 0, names[i]
            n = struct.unpack_from('<H', d, k + 7)[0]; p = k + 9 + 6
            out[names[i]] = [(p + 5 * j,) + struct.unpack_from('<HB', d, p + 5 * j) for j in range(n)]
    return out, o_wbn

def make_xsb(src, rep, da):
    d = bytearray(src); cw, o_wbn = cue_waves(bytes(d))
    d[o_wbn:o_wbn + 64] = b'W_ELR_Cmd'.ljust(64, b'\0')                 # bank 0 -> ours
    d[74:74 + 64] = ('S_%s_ER' % rep).encode().ljust(64, b'\0')
    if da is not None:                                                  # an Archer list: acknowledgements -> the Dark Elf Archer's
        for c, es in cw.items():
            mine = [e for e in es if e[2] == 0]; theirs = [e for e in da[c] if e[2] == 0]
            assert len(mine) == len(theirs), (rep, c, mine, theirs)
            for (o, _, _), (_, w, _) in zip(mine, theirs):
                assert w < NDA; struct.pack_into('<H', d, o, w)
    else:
        for c, es in cw.items(): assert all(w < NDA for _, w, b in es if b == 0), (rep, c)
    struct.pack_into('<H', d, 8, crc_x25(d[18:]))
    return bytes(d)

def main(src, out):
    os.makedirs(out, exist_ok=True)
    pcm = xwb_waves(os.path.join(src, 'W_DU_Cmd.xwb'), range(NDA))
    open(os.path.join(out, 'W_ELR_Cmd.xwb'), 'wb').write(build_xwb(b'W_ELR_Cmd', pcm))
    da, _ = cue_waves(open(os.path.join(src, 'S_HEX_DA.xsb'), 'rb').read())
    for rep, srcf, m in (('HIR', 'S_HIR_HA', da), ('ECL', 'S_ECL_HA', da), ('HEX', 'S_HEX_DA', None), ('VEL', 'S_VEL_DA', None)):
        x = make_xsb(open(os.path.join(src, srcf + '.xsb'), 'rb').read(), rep, m)
        open(os.path.join(out, 'S_%s_ER.xsb' % rep), 'wb').write(x)
    print('W_ELR_Cmd.xwb %d waves %.1f s; S_HIR/ECL/HEX/VEL_ER.xsb' % (len(pcm), sum(len(p) for p in pcm) / 2 / RATE))

if __name__ == '__main__':
    main(*sys.argv[1:3])
