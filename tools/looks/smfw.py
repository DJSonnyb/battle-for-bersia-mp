"""Strident Mesh File (.SMFX) full reader / writer (codex strident-mesh.md section 4): every field kept, so
write(read(d)) == d for version-15 files (the 255-byte name fields keep their exporter junk unless a name is changed).
Object: dict(flags, nuv, prim, pad6, parent, name, mat (raw 0x850 bytes or None), vb (V x stride/4 float32),
             idx (u16 array as stored), bones [names], w (structured {v,b,w}), raw names kept in _parent/_name)."""
import struct, numpy as np
WD = np.dtype([('v', '<u4'), ('b', '<u4'), ('w', '<f4')])
def cstr(b): return b.split(b'\0')[0].decode('latin1')
def field(s, raw=None):
    """255-byte name field; keeps the original bytes when the name is unchanged"""
    if raw is not None and cstr(raw) == s: return raw
    b = s.encode('latin1'); assert len(b) < 255, s
    return b + b'\0' * (255 - len(b))
def read(d):
    ver = struct.unpack_from('<i', d, 0x20)[0]; assert ver == 15, ver
    n = d[0x24]; p = 0x30; objs = []
    for _ in range(n):
        flags, nuv, prim = struct.unpack_from('<IBB', d, p); pad6 = d[p + 6:p + 12]; p += 12
        rp = d[p:p + 255]; rn = d[p + 255:p + 510]; p += 510
        V, I, hm = struct.unpack_from('<III', d, p); p += 12
        mat = None
        if hm: mat = d[p:p + 0x850]; p += 0x850
        else: nuv = nuv   # stored value kept; stride uses 1 set
        sets = nuv if hm else 1
        stride = 24 + 8 * sets
        vb = np.frombuffer(d, np.float32, V * stride // 4, p).reshape(V, stride // 4).copy(); p += V * stride
        ni = I * 3 if prim == 0 else I
        idx = np.frombuffer(d, np.uint16, ni, p).copy(); p += ni * 2
        bones = []; w = None; rb = []
        if flags:
            B = struct.unpack_from('<I', d, p)[0]; p += 4
            rb = [d[p + i * 255:p + (i + 1) * 255] for i in range(B)]; bones = [cstr(x) for x in rb]; p += B * 255
            W = struct.unpack_from('<I', d, p)[0]; p += 4
            w = np.frombuffer(d, WD, W, p).copy(); p += W * 12
        objs.append(dict(flags=flags, nuv=nuv, prim=prim, pad6=pad6, parent=cstr(rp), name=cstr(rn), _parent=rp, _name=rn,
                         hm=hm, mat=mat, vb=vb, idx=idx, bones=bones, _bones=rb, w=w))
    bbox = None
    if d[0x2F]: bbox = np.frombuffer(d, np.float32, 6, p).copy(); p += 24
    assert p == len(d), (p, len(d))
    return dict(head=d[:0x30], objs=objs, bbox=bbox)
def write(m):
    h = bytearray(m['head']); objs = m['objs']; h[0x24] = len(objs); h[0x2F] = 1 if m['bbox'] is not None else 0
    out = [bytes(h)]
    for o in objs:
        out.append(struct.pack('<IBB', o['flags'], o['nuv'], o['prim']) + o['pad6'])
        out.append(field(o['parent'], o.get('_parent'))); out.append(field(o['name'], o.get('_name')))
        ni = len(o['idx']); I = ni // 3 if o['prim'] == 0 else ni
        assert o['prim'] != 0 or ni % 3 == 0
        V = len(o['vb']); assert V < 65536 and (ni == 0 or int(o['idx'].max()) < V)
        out.append(struct.pack('<III', V, I, o['hm']))
        if o['hm']: assert len(o['mat']) == 0x850; out.append(bytes(o['mat']))
        out.append(np.ascontiguousarray(o['vb'], np.float32).tobytes()); out.append(np.ascontiguousarray(o['idx'], np.uint16).tobytes())
        if o['flags']:
            rb = o.get('_bones') or []
            out.append(struct.pack('<I', len(o['bones'])))
            for i, b in enumerate(o['bones']): out.append(field(b, rb[i] if i < len(rb) else None))
            out.append(struct.pack('<I', len(o['w']))); out.append(np.ascontiguousarray(o['w'], WD).tobytes())
    if m['bbox'] is not None: out.append(np.asarray(m['bbox'], np.float32).tobytes())
    return b''.join(out)
def tris(o):
    """triangle list (M,3) of an object (strips unrolled the engine's way: degenerate stitches skipped, odd ones flipped)"""
    s = o['idx'].astype(np.int64)
    if o['prim'] == 0: return s.reshape(-1, 3)
    t = []
    for k in range(len(s) - 2):
        a, b, c = s[k], s[k + 1], s[k + 2]
        if a == b or b == c or a == c: continue
        t.append((a, b, c) if k % 2 == 0 else (b, a, c))
    return np.array(t, np.int64).reshape(-1, 3)
def mat_set(mat, name=None, tex=None):
    """material block with a new name and/or new texture names per slot {slot: 'NAME.bmp'}"""
    m = bytearray(mat)
    if name is not None: m[0:255] = field(name)
    for s, t in (tex or {}).items(): m[0x150 + s * 255:0x150 + (s + 1) * 255] = field(t)
    return bytes(m)
def mat_tex(mat, s): return cstr(mat[0x150 + s * 255:0x150 + (s + 1) * 255])
