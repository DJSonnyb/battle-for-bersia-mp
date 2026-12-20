import struct, numpy as np
def cstr(b): return b.split(b'\0')[0].decode('latin1')
def read_saf(d):
    ver, na, nb = struct.unpack_from('<III', d, 0x20); assert ver == 12
    p = 0x34; frames = list(struct.unpack_from('<%dI' % na, d, p)); p += 4 * na
    bones = []
    for _ in range(nb):
        name = cstr(d[p:p+255]); parent = cstr(d[p+255:p+510]); p += 510
        ib = np.array(struct.unpack_from('<16f', d, p)).reshape(4, 4); p += 64
        loc = np.array(struct.unpack_from('<16f', d, p)).reshape(4, 4); p += 64
        rest = struct.unpack_from('<14f', d, p); p += 56
        tr = []
        for a in range(na):
            kind, npos = struct.unpack_from('<II', d, p); p += 8
            pos = np.frombuffer(d, dtype=np.dtype([('f','<i4'),('v','<f4',3)]), count=npos, offset=p).copy(); p += 16*npos
            nrot = struct.unpack_from('<I', d, p)[0]; p += 4
            rot = np.frombuffer(d, dtype=np.dtype([('f','<i4'),('q','<f4',4)]), count=nrot, offset=p).copy(); p += 20*nrot
            tr.append((pos, rot))
        bones.append(dict(name=name, parent=parent, ib=ib, loc=loc, t=np.array(rest[0:3]), q=np.array(rest[3:7]), tracks=tr))
    assert p == len(d), (p, len(d))
    return frames, bones
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y+z*w), 2*(x*z-y*w)],[2*(x*y-z*w), 1-2*(x*x+z*z), 2*(y*z+x*w)],[2*(x*z+y*w), 2*(y*z-x*w), 1-2*(x*x+y*y)]])
def slerp(a, b, t):
    d = np.dot(a, b)
    if d < 0: b = -b; d = -d
    if d > 0.9995: r = a + t*(b-a); return r/np.linalg.norm(r)
    th = np.arccos(d); return (np.sin((1-t)*th)*a + np.sin(t*th)*b)/np.sin(th)
def sample(keys, f, field, default):
    if len(keys) == 0: return default
    fs = keys['f']
    if f <= fs[0]: return keys[field][0]
    if f >= fs[-1]: return keys[field][-1]
    i = np.searchsorted(fs, f) - 1; t = (f - fs[i]) / (fs[i+1] - fs[i])
    a, b = keys[field][i], keys[field][i+1]
    return slerp(a, b, t) if field == 'q' else a + t*(b-a)
def pose(bones, anim, frame):
    W = {}
    for b in bones:   # parents come first (checked by the caller)
        if anim is None: t, q = b['t'], b['q']
        else:
            pos, rot = b['tracks'][anim]; t = sample(pos, frame, 'v', b['t']); q = sample(rot, frame, 'q', b['q'])
        L = np.eye(4); L[:3, :3] = qmat(q); L[3, :3] = t
        W[b['name']] = L @ W[b['parent']] if b['parent'] in W else L
    return W
def skin(obj, bones_by_name, W):
    """obj from smf.read_smf with bones/weights; returns posed vertices (model space)"""
    v = np.c_[obj['verts'], np.ones(len(obj['verts']))]; out = np.zeros((len(v), 3))
    for rec in obj['weights']:
        bn = obj['bones'][rec['b']]; M = bones_by_name[bn]['ib'] @ W[bn]
        out[rec['v']] += rec['w'] * (v[rec['v']] @ M)[:3]
    return out
