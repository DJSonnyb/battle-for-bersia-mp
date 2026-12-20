"""Strident Mesh File reader (codex strident-mesh.md section 4). Returns objects: name, verts (N,3), uvs (N,2), tris (M,3), texture."""
import struct, numpy as np
def cstr(b): return b.split(b'\0')[0].decode('latin1')
def read_smf(d):
    ver = struct.unpack_from('<i', d, 0x20)[0]; n = d[0x24]; p = 0x30; objs = []
    for _ in range(n):
        flags = struct.unpack_from('<I', d, p)[0]; nuv = d[p + 4]; prim = d[p + 5]; p += 12
        parent = cstr(d[p:p + 255]); p += 255; name = cstr(d[p:p + 255]); p += 255
        V, I, hm = struct.unpack_from('<III', d, p); p += 12
        tex = None; matname = None
        if hm:
            m = d[p:p + (0x850 if ver >= 15 else 0x84C)]; matname = cstr(m[:255])
            types = struct.unpack_from('<7I', m, 0x134)
            for s in range(7):
                if (types[s] & 0xFFFF) == 1: tex = cstr(m[0x150 + s * 255: 0x150 + (s + 1) * 255]); break
            p += len(m)
        else: nuv = 1
        stride = 24 + 8 * (nuv if hm else 1)
        vb = np.frombuffer(d, dtype=np.float32, count=V * stride // 4, offset=p).reshape(V, stride // 4); p += V * stride
        if prim == 0:
            ix = np.frombuffer(d, dtype=np.uint16, count=I * 3, offset=p).reshape(-1, 3).astype(np.int64); p += I * 6
        else:
            s = np.frombuffer(d, dtype=np.uint16, count=I, offset=p).astype(np.int64); p += I * 2
            t = []
            for k in range(len(s) - 2):
                a, b, c = s[k], s[k + 1], s[k + 2]
                if a == b or b == c or a == c: continue
                t.append((a, b, c) if k % 2 == 0 else (b, a, c))
            ix = np.array(t, dtype=np.int64).reshape(-1, 3)
        bones = []; weights = None
        if flags:   # skin block (codex 7.1): bone names, matched by name against the unit's skeleton, then {vertex, bone, weight}
            B = struct.unpack_from('<I', d, p)[0]; p += 4
            bones = [cstr(d[p + i * 255:p + (i + 1) * 255]) for i in range(B)]; p += B * 255
            W = struct.unpack_from('<I', d, p)[0]; p += 4
            weights = np.frombuffer(d, dtype=np.dtype([('v', '<u4'), ('b', '<u4'), ('w', '<f4')]), count=W, offset=p).copy(); p += W * 12
        objs.append(dict(name=name, parent=parent, verts=vb[:, :3].copy(), uvs=vb[:, 6:8].copy(), tris=ix, tex=tex, mat=matname, marker=name.startswith('booking') or not hm,
                         bones=bones, weights=weights))
    return objs
