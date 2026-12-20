"""The copy/insert delta of crus_installer.py (shared with crus_campaign_installer.py)."""
import struct

def delta(s, t):
    """ops: copy runs from s, literals otherwise. 8-byte gram index, prefers continuing at the expected source offset."""
    G = 8; idx = {}
    for i in range(0, len(s) - G + 1):
        g = s[i:i + G]
        l = idx.get(g)
        if l is None: idx[g] = [i]
        elif len(l) < 8: l.append(i)
    ops = []; lit = bytearray(); i = 0; exp = 0
    def flush():
        nonlocal lit
        if lit: ops.append(('L', bytes(lit))); lit = bytearray()
    while i < len(t):
        best = None; bl = 0
        cands = idx.get(t[i:i + G], [])
        if exp + G <= len(s) and s[exp:exp + G] == t[i:i + G]: cands = [exp] + cands
        for c in cands:
            n = 0
            while i + n < len(t) and c + n < len(s) and t[i + n] == s[c + n]: n += 1
            if n > bl: bl, best = n, c
            if c == exp and n >= 64: break
        if bl >= 16:
            flush(); ops.append(('C', best, bl)); i += bl; exp = best + bl
        else:
            lit.append(t[i]); i += 1; exp += 1
    flush()
    out = bytearray()
    for o in ops:
        if o[0] == 'C': out += b'C' + struct.pack('<II', o[1], o[2])
        else: out += b'L' + struct.pack('<I', len(o[1])) + o[1]
    # self-check
    r = bytearray(); p = 0
    while p < len(out):
        if out[p:p+1] == b'C': a, n = struct.unpack_from('<II', out, p + 1); r += s[a:a + n]; p += 9
        else: n = struct.unpack_from('<I', out, p + 1)[0]; r += out[p + 5:p + 5 + n]; p += 5 + n
    assert bytes(r) == t
    return bytes(out)
