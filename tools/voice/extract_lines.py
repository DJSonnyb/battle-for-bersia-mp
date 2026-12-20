"""Extract voice lines from XACT 3 story voice banks (Heroes / Crusaders Data\\Voice\\<LANG>) to WAV files.

usage: extract_lines.py LIST.csv VOICE_DIR OUT_DIR
  LIST.csv  : columns voice_bank (path ending in <bank>.xwb), voice_cue, line (as made by gerald_lines.py + the list step)
  VOICE_DIR : folder holding the .xsb / .xwb pairs
Writes OUT_DIR/<bank>/<cue>.wav (44.1 kHz mono 16-bit, decoded from the bank's xWMA with ffmpeg) and OUT_DIR/index.csv.
Layouts: codex formats/audio-xact.md sections 4 (wave bank) and 5 (sound bank)."""
import struct, sys, os, csv, subprocess, tempfile

def xsb_cues(path):
    """cue name (lower case) -> list of (wave bank index, wave index); bank names."""
    d = open(path, 'rb').read()
    assert d[:4] == b'SDBK', path
    nsimple, ncomplex = struct.unpack_from('<HH', d, 0x13)
    nbanks = d[0x1B]
    o_simple, o_complex, o_names = struct.unpack_from('<iii', d, 0x22)
    o_banknames = struct.unpack_from('<i', d, 0x3A)[0]
    banks = [d[o_banknames + 64 * i:o_banknames + 64 * (i + 1)].split(b'\0')[0].decode() for i in range(nbanks)]
    offs = []
    for i in range(nsimple):
        fl, so = struct.unpack_from('<BI', d, o_simple + 5 * i)
        offs.append(so if fl & 4 else None)
    for i in range(ncomplex):
        fl, so = struct.unpack_from('<BI', d, o_complex + 15 * i)
        offs.append(so if fl & 4 else None)
    names = []; p = o_names
    for i in range(nsimple + ncomplex):
        e = d.index(b'\0', p); names.append(d[p:e].decode('latin1').lower()); p = e + 1
    def waves(so):
        fl = d[so]
        if not fl & 1:
            wi, bi = struct.unpack_from('<HB', d, so + 9); return [(bi, wi)]
        ntr = d[so + 9]; q = so + 10
        if fl & 0x0E: q += struct.unpack_from('<H', d, q)[0]
        if fl & 0x10: q += struct.unpack_from('<H', d, q)[0]
        out = []
        for t in range(ntr):
            el = struct.unpack_from('<I', d, q + 9 * t + 1)[0]
            n = d[el]; e = el + 1
            for k in range(n):
                typ = struct.unpack_from('<I', d, e)[0] & 31; e += 7
                if typ in (1, 4):
                    wi, bi = struct.unpack_from('<HB', d, e + 1); out.append((bi, wi))
                    e += 9 + (24 if typ == 4 else 0)
                elif typ in (3, 6):
                    e += 6 + (24 if typ == 6 else 0)
                    cnt = struct.unpack_from('<H', d, e)[0]; e += 8
                    for j in range(cnt):
                        wi, bi = struct.unpack_from('<HB', d, e); out.append((bi, wi)); e += 5
                elif typ == 8: break        # silent placeholder (volume event) - nothing to extract
                else: raise ValueError('event type %d in %s' % (typ, path))
        return out
    return {names[i]: (waves(offs[i]) if offs[i] is not None else []) for i in range(len(names))}, banks

class XWB:
    def __init__(s, path):
        d = open(path, 'rb').read(); s.d = d
        assert d[:4] == b'WBND' and struct.unpack_from('<I', d, 4)[0] == 46, path
        s.reg = [struct.unpack_from('<II', d, 0x0C + 8 * i) for i in range(5)]
        s.n = struct.unpack_from('<I', d, 0x34 + 4)[0]
        s.name = d[0x34 + 8:0x34 + 72].split(b'\0')[0].decode()
    def entry(s, i):
        d = s.d; m = s.reg[1][0] + 24 * i
        dur, fmt, off, ln = struct.unpack_from('<IIII', d, m)
        tag = fmt & 3; ch = (fmt >> 2) & 7; rate = (fmt >> 5) & 0x3FFFF
        raw = d[s.reg[4][0] + off:s.reg[4][0] + off + ln]
        st = s.reg[2][0]; so = struct.unpack_from('<I', d, st + 4 * i)[0]
        seek = b''
        if so != 0xFFFFFFFF:
            b = st + 4 * s.n + so; k = struct.unpack_from('<I', d, b)[0]; seek = d[b + 4:b + 4 + 4 * k]
        return tag, ch, rate, fmt, raw, seek, dur >> 4

def xwma_riff(ch, rate, fmt, raw, seek):
    BA = [929, 1487, 1280, 2230, 8917, 8192, 4459, 5945, 2304, 1536, 1485, 1008, 2731, 4096, 6827, 5462, 1280]
    BPS = [12000, 24000, 4000, 6000, 8000, 20000, 2500]
    bf = (fmt >> 23) & 0xFF; ba = BA[bf & 31]; bps = BPS[(bf >> 5) & 7]
    tag = 0x0162 if fmt >> 31 else 0x0161
    wfx = struct.pack('<HHIIHHH', tag, ch, rate, bps, ba, 16, 0)
    body = b'XWMA' + b'fmt ' + struct.pack('<I', len(wfx)) + wfx + b'dpds' + struct.pack('<I', len(seek)) + seek \
           + b'data' + struct.pack('<I', len(raw)) + raw
    return b'RIFF' + struct.pack('<I', len(body)) + body

def main():
    lst, vdir, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    rows = list(csv.DictReader(open(lst, encoding='utf-8-sig')))
    cache = {}; done = []; problems = []
    for r in rows:
        bank = os.path.basename(r['voice_bank'].replace('\\', '/'))[:-4]
        if bank not in cache:
            cues, bnames = xsb_cues(os.path.join(vdir, bank + '.xsb'))
            cache[bank] = (cues, bnames, XWB(os.path.join(vdir, bank + '.xwb')))
        cues, bnames, wb = cache[bank]
        cue = r['voice_cue'].lower()
        ws = cues.get(cue)
        if not ws: problems.append((bank, cue, 'cue not found or silent')); continue
        os.makedirs(os.path.join(out, bank), exist_ok=True)
        for k, (bi, wi) in enumerate(ws):
            if bnames[bi] != wb.name: problems.append((bank, cue, 'wave bank %s, not %s' % (bnames[bi], wb.name))); continue
            tag, ch, rate, fmt, raw, seek, n = wb.entry(wi)
            fn = os.path.join(out, bank, cue + ('' if len(ws) == 1 else '_%d' % (k + 1)) + '.wav')
            if tag == 0:
                import wave
                w = wave.open(fn, 'wb'); w.setnchannels(ch); w.setsampwidth(2 if fmt >> 31 else 1); w.setframerate(rate); w.writeframes(raw); w.close()
            elif tag == 3:
                with tempfile.NamedTemporaryFile(suffix='.xwma', delete=False) as t: t.write(xwma_riff(ch, rate, fmt, raw, seek))
                pr = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t.name, '-c:a', 'pcm_s16le', fn], capture_output=True, text=True)
                os.unlink(t.name)
                if pr.returncode: problems.append((bank, cue, 'ffmpeg: ' + pr.stderr.strip()[:120])); continue
            else: problems.append((bank, cue, 'format %d' % tag)); continue
            done.append({'file': os.path.relpath(fn, out), 'samples': n, 'seconds': round(n / rate, 2), **{k2: r[k2] for k2 in r}})
    with open(os.path.join(out, 'index.csv'), 'w', newline='', encoding='utf-8-sig') as fo:
        w = csv.DictWriter(fo, fieldnames=list(done[0])); w.writeheader(); w.writerows(done)
    print('lines', len(rows), 'wav files', len(done), 'problems', len(problems))
    for p in problems[:20]: print('  ', p)
    return 0 if not problems else 1

if __name__ == '__main__': sys.exit(main())
