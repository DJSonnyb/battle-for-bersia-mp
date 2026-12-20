#!/usr/bin/env python3
"""Test 51 (USER 2026-12-14): Elf Archer + team-coloured light elves - mesh and texture files for assets/elf/units.

Input: the game's data1.dat (light-elf meshes C_HL_E00/E01/E02.SMFX, their body textures, the skeletons C_ELF.SAF and
C_HUMAN_ELF_LEADER.SAF) and the game's loose Data\\Units\\teamInfo.txt.

  C_HL_EA<k>.SMFX   Elf Archer looks: the light-elf body re-bound to the Dark Elf skeleton (C_ELF.SAF), so the Dark Elf
                    archer animations drive it. Bones it lacks: toes -> feet, the arm cloth (BoxBone_L/R) -> clavicles,
                    braid (Ponytail2x) -> head. Each vertex is moved from the light-elf bind pose to the dark-elf one per bone
                    (v * invbind_light(b) * bind_dark(b)), normals by the same rotation; bounding box recomputed.
  C_HL_EW<k>.SMFX   Elf Warrior looks: the original mesh unchanged apart from the material name.
  both              the body material is renamed C_HL_E<A|W><k>_TEAM: the first _TEAM material of a mesh takes the team
                    texture (codex strident-mesh 4.x, FUN_00881520), so the green cloth follows the team colour; the gloves /
                    boots part (material C_HL_E_team, second) keeps its own texture.
  C_HL_E0<k>_TEAM_<n>.dds  team textures n = 1..6 (same hues as the game's C_HS_ir_team_1..6: blue, yellow, red, green,
                    purple, orange): the body texture with only the green cloth's DXT1 colour endpoints recoloured (hue band
                    0.17-0.42, saturation > 0.18 - checked on the texture: no hair, gold or skin inside). _4 (green) = the
                    original. Colours 7-13 (black, white, ...) are made at run time from _1 (eq.c tc_name / tc_tint).
  teamInfo.txt      the game's file + groups C_HL_E0<k>_TEAM = { C_HL_EA<k>, C_HL_EW<k> }.
                    + C_HL_AR<k>_TEAM = { C_HL_AA<k>, C_HL_AW<k> }, C_HL_AK<k>_TEAM = { C_HL_AK<k> } (Arein looks).

  elf_gen.py DATA1_DAT TEAMINFO_TXT OUTDIR
"""
import sys, os, struct, io, copy
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf, smf

REMAP = {'Bip01 L Toe0': 'Bip01 L Foot', 'Bip01 R Toe0': 'Bip01 R Foot',
         'BoxBone_L': 'Bip01 L Clavicle', 'BoxBone_R': 'Bip01 R Clavicle',
         'Bip01 Ponytail2': 'Bip01 Head', 'Bip01 Ponytail21': 'Bip01 Head', 'Bip01 Ponytail22': 'Bip01 Head'}
TEAM_HUE = {1: 0.585, 2: 0.125, 3: 0.012, 5: 0.792, 6: 0.069}   # 4 = green = original
LOOKS = (0, 1, 2)

def cstr(b): return b.split(b'\0')[0].decode('latin1')
def field(s): b = s.encode('latin1'); assert len(b) < 255; return b + b'\0' * (255 - len(b))

def walk(d):
    """object offsets: dict(flags, nuv, prim, mat_off, vb_off, V, stride, ib_off, I, skin_off, B, names_off, W, w_off, end)"""
    ver = struct.unpack_from('<i', d, 0x20)[0]; n = d[0x24]; p = 0x30; out = []
    for _ in range(n):
        o = {}; o['flags'] = struct.unpack_from('<I', d, p)[0]; nuv = d[p + 4]; prim = d[p + 5]; p += 12 + 510
        V, I, hm = struct.unpack_from('<III', d, p); p += 12
        o['mat_off'] = p if hm else None
        if hm: p += 0x850 if ver >= 15 else 0x84C
        else: nuv = 1
        stride = 24 + 8 * nuv; o.update(V=V, I=I, stride=stride, vb_off=p, prim=prim); p += V * stride
        o['ib_off'] = p; p += I * (6 if prim == 0 else 2)
        if o['flags']:
            B = struct.unpack_from('<I', d, p)[0]; o['names_off'] = p + 4; o['B'] = B; p += 4 + B * 255
            W = struct.unpack_from('<I', d, p)[0]; o['w_off'] = p + 4; o['W'] = W; p += 4 + W * 12
        out.append(o)
    bbox = p if d[0x2F] else None
    assert p + (24 if bbox else 0) == len(d), (p, len(d))
    return out, bbox

def rebind(d, H, E):
    d = bytearray(d); objs, bbox = walk(d)
    Hn = {b['name']: b for b in H}; En = {b['name']: b for b in E}
    allv = []
    for o in objs:
        if not o['flags']: continue
        names = [cstr(d[o['names_off'] + i * 255:o['names_off'] + (i + 1) * 255]) for i in range(o['B'])]
        newn = [REMAP.get(n, n) for n in names]
        for n in newn: assert n in En and n in Hn, n
        M = {n: Hn[n]['ib'] @ np.linalg.inv(En[n]['ib']) for n in set(newn)}
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        pos = np.zeros((o['V'], 3)); nrm = np.zeros((o['V'], 3)); seen = np.zeros(o['V'], bool)
        w = np.frombuffer(bytes(d[o['w_off']:o['w_off'] + o['W'] * 12]), dtype=np.dtype([('v', '<u4'), ('b', '<u4'), ('w', '<f4')]))
        for r in w:
            m = M[newn[r['b']]]; v = np.r_[vb[r['v'], 0:3], 1.0]
            pos[r['v']] += r['w'] * (v @ m)[:3]; nrm[r['v']] += r['w'] * (vb[r['v'], 3:6] @ m[:3, :3]); seen[r['v']] = True
        assert seen.all(), 'vertex without a weight'
        nl = np.linalg.norm(nrm, axis=1, keepdims=True); nl[nl == 0] = 1
        vb[:, 0:3] = pos; vb[:, 3:6] = nrm / nl
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
        for i, n in enumerate(newn): d[o['names_off'] + i * 255:o['names_off'] + (i + 1) * 255] = field(n)
        allv.append(pos)
    if bbox is not None and allv:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def team_material(d, newname):
    d = bytearray(d); objs, _ = walk(d)
    o = objs[0]; old = cstr(d[o['mat_off']:o['mat_off'] + 255])
    assert '_TEAM' not in old.upper(), old
    for k in objs[1:]: assert k['mat_off'] is None or '_TEAM' in cstr(d[k['mat_off']:k['mat_off'] + 255]).upper()
    d[o['mat_off']:o['mat_off'] + 255] = field(newname)
    return bytes(d), old

# ---- DXT1 colour-endpoint recolouring (lossless apart from the endpoints) ----
def c565(c): return ((c >> 11) & 31) / 31.0, ((c >> 5) & 63) / 63.0, (c & 31) / 31.0
def to565(r, g, b): return (int(r * 31 + 0.5) << 11) | (int(g * 63 + 0.5) << 5) | int(b * 31 + 0.5)
def rgb_hsv(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b); dd = mx - mn; v = mx; s = dd / mx if mx > 0 else 0
    if dd <= 0: return 0.0, s, v
    h = (g - b) / dd if mx == r else (b - r) / dd + 2 if mx == g else (r - g) / dd + 4
    return (h / 6) % 1.0, s, v
def hsv_rgb(h, s, v):
    import colorsys; return colorsys.hsv_to_rgb(h % 1.0, min(max(s, 0), 1), min(max(v, 0), 1))
def is_cloth(c):
    h, s, v = rgb_hsv(*c565(c)); return 0.17 <= h <= 0.42 and s > 0.18 and v > 0.06
def recol(c, hue):
    h, s, v = rgb_hsv(*c565(c))
    if not (0.17 <= h <= 0.42 and s > 0.18 and v > 0.06): return c
    if hue in (0.125,): v = min(1.0, v * 1.4); s = min(1.0, s * 1.1)   # yellow reads olive at the cloth's brightness
    if hue in (0.012, 0.792): s = min(1.0, s * 1.1)
    return to565(*hsv_rgb(hue, s, v))
def dxt1_recolour(b, hue):
    assert b[84:88] == b'DXT1'
    b = bytearray(b)
    for p in range(128, len(b), 8):
        c0, c1 = struct.unpack_from('<HH', b, p); idx = struct.unpack_from('<I', b, p + 4)[0]
        n0, n1 = recol(c0, hue), recol(c1, hue)
        if (n0, n1) == (c0, c1): continue
        four = c0 > c1
        if four:
            if n0 == n1: n1 = n1 - 1 if n1 > 0 else n1; n0 = n0 if n0 > n1 else n1 + 1
            if n0 < n1:   # keep 4-colour mode: swap endpoints, indices 0<->1, 2<->3
                n0, n1 = n1, n0; idx = sum(((x ^ 1) << (2 * i)) for i, x in ((i, (idx >> (2 * i)) & 3) for i in range(16)))
        else:
            if n0 > n1:   # keep 3-colour mode (index 3 = transparent): swap endpoints, indices 0<->1, 2 and 3 stay
                n0, n1 = n1, n0; idx = sum(((x ^ 1 if x < 2 else x) << (2 * i)) for i, x in ((i, (idx >> (2 * i)) & 3) for i in range(16)))
        struct.pack_into('<HHI', b, p, n0, n1, idx)
    return bytes(b)

def main():
    data1, teaminfo, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    P = pack.Pack(data1)
    _, E = saf.read_saf(P.read('C_ELF.SAF')); _, H = saf.read_saf(P.read('C_HUMAN_ELF_LEADER.SAF'))
    groups = []
    for k in LOOKS:
        src = P.read('C_HL_E0%d.SMFX' % k); assert src
        a, oldm = team_material(rebind(src, H, E), 'C_HL_EA%d_TEAM' % k)
        w, _ = team_material(src, 'C_HL_EW%d_TEAM' % k)
        open(os.path.join(out, 'C_HL_EA%d.SMFX' % k), 'wb').write(a)
        open(os.path.join(out, 'C_HL_EW%d.SMFX' % k), 'wb').write(w)
        body = P.read('C_HL_E0%d_body.dds' % k); assert body and body[84:88] == b'DXT1'
        for n in range(1, 7):
            t = body if n == 4 else dxt1_recolour(body, TEAM_HUE[n])
            open(os.path.join(out, 'C_HL_E0%d_TEAM_%d.dds' % (k, n)), 'wb').write(t)
        groups.append(('C_HL_E0%d_TEAM' % k, ['C_HL_EA%d' % k, 'C_HL_EW%d' % k]))
        print('look %d: material %s -> C_HL_EA%d_TEAM / C_HL_EW%d_TEAM, 6 team textures' % (k, oldm, k, k))
    # Arein looks (USER 2026-12-16; scripts/tools/arein_gen.py): each look's cape is its first _TEAM material -> group
    # C_HL_AR<k>_TEAM (textures C_HL_AR<k>_TEAM_1-6.dds, made by arein_gen) = { C_HL_AA<k> (Elf Archer), C_HL_AW<k> (Elf Warrior) }
    for k in range(3): groups.append(('C_HL_AR%d_TEAM' % k, ['C_HL_AA%d' % k, 'C_HL_AW%d' % k]))
    # Arein High Knights (USER 2026-12-16): the male looks have their own cape textures C_HL_AK<k>_TEAM_1-6 (arein_male.py)
    for k in range(3): groups.append(('C_HL_AK%d_TEAM' % k, ['C_HL_AK%d' % k]))
    # teamInfo.txt: original text + our groups (count line updated); CR LF like the original
    t = open(teaminfo, 'rb').read().decode('latin1')
    lines = t.replace('\r\n', '\n').split('\n'); first = next(i for i, l in enumerate(lines) if l.strip())
    n0 = int(lines[first]); lines[first] = str(n0 + len(groups))
    for g, m in groups:
        assert g.upper() not in t.upper(), g
        while lines and not lines[-1].strip(): lines.pop()
        lines += ['', g, str(len(m))] + m
    # Battle Harness (USER 2026-12-16): the dwarf look 3 mesh C_HL_DH0 (scripts/tools/dwarf_harness_gen.py) keeps the dwarves' team
    # object (texture C_HS_ir_team) -> a member of that existing group, as C_HL_D00-02
    for g, extra in (('C_HS_ir_team', ['C_HL_DH0', 'C_HL_DH1', 'C_HL_DH2', 'C_HL_DH3']),):   # + Thane's C_HL_DH2 (USER 12:55), Test 60 the Worn Battle Harness C_HL_DH3
        i = next(i for i, l in enumerate(lines) if l.strip() == g); n = int(lines[i + 1])
        assert not any(l.strip().upper() == e.upper() for e in extra for l in lines[i + 2:i + 2 + n])
        lines[i + 1] = str(n + len(extra)); lines[i + 2 + n:i + 2 + n] = extra
    open(os.path.join(out, 'teamInfo.txt'), 'wb').write(('\r\n'.join(lines) + '\r\n').encode('latin1'))
    print('teamInfo.txt: %d -> %d groups' % (n0, n0 + len(groups)))

if __name__ == '__main__': main()
