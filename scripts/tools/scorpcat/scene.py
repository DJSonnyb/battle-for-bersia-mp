# Scorpion Catapult preview animation: fire -> the orc winds the arm back -> loaded and cocked again.
# usage: python3 anim.py OUTDIR [still FRAME[,FRAME..]] [shot A|B]
import os, sys, math, numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.environ.get('SC_DIR', '.')); os.environ.setdefault('ZB', '135')
OUT = sys.argv[1]; STILLS = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[2] == 'still' else None
SHOT = os.environ.get('SHOT', 'A')
src = open('crew.py').read()
src = src[:src.index('# ---- crew')] + src[src.index('V=np.array(V,float); TT=np.array(TT)'):]
src = src[:src.index('def fig(')]
sys.argv = ['x', 'none', '-110', '256']
exec(src)                                   # body, cat (static), deck, texs, S, Y0, Z0, DECK, ZA, ZB, cp, pk, SR, I, io, ROPE_UV, u0..v1

# ---------------- catapult (posed by its own animations)
import smfx_render as SR
cs = SR.parse_saf(pk.read('C_CATAPULT.SAF')); co = cp['objs'][0]
def skinned(o, sk):
    P = o['vb'][:, :3].astype(float); N = o['vb'][:, 3:6].astype(float)
    Q = np.zeros_like(P); NN = np.zeros_like(N); Ph = np.c_[P, np.ones(len(P))]
    for b in range(len(o['bones'])):
        sel = o['w']['b'] == b
        if not sel.any(): continue
        Mb = sk.get(o['bones'][b], np.eye(4)); v = o['w']['v'][sel]; w = o['w']['w'][sel][:, None]
        np.add.at(Q, v, w * (Ph[v] @ Mb)[:, :3]); np.add.at(NN, v, w * (N[v] @ Mb[:3, :3]))
    return Q, NN
def to_scene(p): q = np.array(p, float) * S; q[..., 1] += Y0; q[..., 2] += Z0; return q
cinv = {b['name']: b['inv'] for b in cs['bones']}
armv = co['vb'][nm == 'BoxBone06', :3].astype(float)
ATT = np.array([0, armv[:, 1].min() + 0.72 * np.ptp(armv[:, 1]), armv[:, 2].mean(), 1.0])     # rope hook on the arm
def cat_pose(clip, frame):
    sk = SR.pose_skin(cs, clip, frame)
    P, N = skinned(co, sk)
    top = np.array([0, 1, 0, 0]) @ sk['BoxBone06']; ang = math.degrees(math.atan2(-top[2], top[1]))
    stone = (np.linalg.inv(cinv['Stone_Dummy12']) @ sk['Stone_Dummy12'])[3, :3]
    return to_scene(P), N, ang, to_scene(stone), to_scene((ATT @ sk['BoxBone06'])[:3])

# ---------------- timeline (30 fps): hold cocked, fire (clip 5), reload (clip 2), load a stone, hold
TL = [(3, 0)] * 10 + [(5, f) for f in range(70)] + [(2, f) for f in range(84)] + [(3, f % 45) for f in range(16)]
NF = len(TL)
cats = [cat_pose(c, f) for c, f in TL]
ANG = np.array([c[2] for c in cats])
REL = next(i for i in range(10, 80) if ANG[i] < 0)             # stone leaves the cup as the arm hits the crossbar
RL0, RL1 = 80, 164                                              # reload frames
K = 720.0 / (ANG[RL1 - 1] - ANG[RL0])                           # two turns of the crank for the full wind-back
THETA = np.array([K * (ANG[i] - ANG[RL0]) if RL0 <= i < RL1 else (0.0 if i < RL0 else K * (ANG[RL1 - 1] - ANG[RL0])) for i in range(NF)])
THETA = np.maximum.accumulate(THETA)
print('arm angles', ANG[0], ANG[REL], ANG[RL1 - 1], 'release', REL, 'K', K)

# ---------------- orc (crouched base pose, arms solved onto the crank grips)
OC, OF, DZ, OS = 29, 27, -16.0, 1.0
safd = pk.read('C_ORC.SAF'); osaf = SR.parse_saf(safd); ob = pk.read('C_DU_ON.SMFX'); om = smfw.read(ob)
obones = osaf['bones']; oidx = {b['name']: i for i, b in enumerate(obones)}
kids = {}
for b in obones: kids.setdefault(b['parent'], []).append(b['name'])
def subtree(n):
    out = [n]
    for c in kids.get(n, []):
        if c != n: out += subtree(c)
    return out
def worlds(clip, frame):
    world = {}
    def W(i):
        if i in world: return world[i]
        b = obones[i]; pk_, rk = b['tracks'][clip]
        t = SR._sample(pk_, frame, lambda a, c, u: tuple(np.array(a) + (np.array(c) - np.array(a)) * u)); q = SR._sample(rk, frame, SR._slerp)
        if t is None: t = b['t']
        if q is None: q = b['q']
        if i == 0 and pk_: t = (pk_[0][1], t[1], pk_[0][3])
        L = np.eye(4); L[:3, :3] = SR._qmat(q); L[3, :3] = t
        par = oidx.get(b['parent']) if i else None
        world[i] = L @ W(par) if par is not None and par != i else L
        return world[i]
    return {b['name']: W(i) for i, b in enumerate(obones)}
BASE = worlds(OC, OF)
Mg = np.diag([-OS, OS, -OS, 1.0])
foot = min(skinned(o, {b['name']: b['inv'] @ BASE[b['name']] for b in obones})[0][:, 1].min() for o in om['objs'] if smfw.tris(o) is not None and len(smfw.tris(o)) and o['hm'])
hands0 = np.array([(BASE[n] @ Mg)[3, :3] for n in ('Bip01 L Hand', 'Bip01 R Hand')])
OZ = DZ - hands0[:, 2].mean(); OY = DECK + 1.5 - foot * OS
Mg[3, :3] = (0, OY, OZ)
BASEs = {n: W @ Mg for n, W in BASE.items()}
sh = {s: BASEs['Bip01 %s UpperArm' % s][3, :3] for s in 'LR'}
GX = {s: sh[s][0] + np.sign(sh[s][0]) * 22 for s in 'LR'}           # grip x under each shoulder (a little wide)
HY = np.mean([BASEs['Bip01 %s Hand' % s][3, 1] for s in 'LR'])
WY, WZ, CR = HY - 6, DZ - 10, 15.0                                  # drum axis height / position, crank radius
print('shoulders', sh, 'grips x', GX, 'drum', WY, WZ)
def rot_a_to_b(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))
def rigid(R, C):                    # row-vector 4x4: rotate by column-matrix R about point C
    T = np.eye(4); T[:3, :3] = R.T; T[3, :3] = C - C @ R.T; return T
def rotx(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def apply(Wd, names, T):
    for n in names: Wd[n] = Wd[n] @ T
def grips(theta):
    out = {}
    for s in 'LR':
        a = math.radians(theta + (0 if s == 'L' else 180))
        out[s] = np.array([GX[s], WY + CR * math.cos(a), WZ + CR * math.sin(a)])
    return out
def orc_pose(theta):
    Wd = dict(BASEs); g = grips(theta)
    # body rocks with the crank: lean in as the grips come forward
    sp = Wd['Bip01 Spine1'][3, :3]
    apply(Wd, subtree('Bip01 Spine1'), rigid(rotx(5 * math.sin(math.radians(theta))), sp))
    for s in 'LR':
        U, F, H = ('Bip01 %s %s' % (s, k) for k in ('UpperArm', 'Forearm', 'Hand'))
        Sx, E0, H0 = Wd[U][3, :3], Wd[F][3, :3], Wd[H][3, :3]
        a, b = np.linalg.norm(E0 - Sx), np.linalg.norm(H0 - E0)
        t = g[s] + np.array([0, 3, 5]); d = t - Sx; L = np.linalg.norm(d); L = min(max(L, abs(a - b) + 1), a + b - 0.5)
        dn = d / np.linalg.norm(d); t = Sx + dn * L
        pole = (E0 - Sx) - ((E0 - Sx) @ dn) * dn; pole /= np.linalg.norm(pole) + 1e-9
        x = (a * a - b * b + L * L) / (2 * L); y = math.sqrt(max(a * a - x * x, 0))
        E = Sx + dn * x + pole * y
        R1 = rot_a_to_b(E0 - Sx, E - Sx); apply(Wd, subtree(U), rigid(R1, Sx))
        H1 = Wd[H][3, :3]; R2 = rot_a_to_b(H1 - E, t - E); apply(Wd, subtree(F), rigid(R2, E))
    global RESID; RESID = max(np.linalg.norm(Wd['Bip01 %s Hand' % s_][3, :3] - (g[s_] + np.array([0, 3, 5]))) for s_ in 'LR')
    global ORC_WD; ORC_WD = Wd
    sk = {b['name']: b['inv'] @ Wd[b['name']] for b in obones}
    outs = []
    for o in om['objs']:
        T = smfw.tris(o)
        if T is None or len(T) == 0 or not o['hm']: continue
        P, N = skinned(o, sk); outs.append((P, N))
    return outs
OOBJ = [o for o in om['objs'] if smfw.tris(o) is not None and len(smfw.tris(o)) and o['hm']]
for o in OOBJ:
    tn = smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0].lower()
    for ext in ('.dds', '.tga'):
        d_ = pk.read(tn + ext)
        if d_ is not None: texs[tn] = np.array(I.open(io.BytesIO(d_)).convert('RGBA')); break

# ---------------- simple geometry builders (P, uv, T)
class Geo:
    def __init__(s): s.P = []; s.uv = []; s.T = []
    def quad(s, a, b, c, d, uvq=None):
        n = len(s.P); s.P += [a, b, c, d]; s.uv += uvq or [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]; s.T += [[n, n + 1, n + 2], [n, n + 2, n + 3]]
    def box(s, x0, x1, y0, y1, z0, z1, uvq=None):
        c = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]
        for f in ((0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)): s.quad(*[c[i] for i in f], uvq=uvq)
    def prism(s, p0, p1, r, n=8, uvq=None):
        p0 = np.array(p0, float); p1 = np.array(p1, float); ax = p1 - p0; ax /= np.linalg.norm(ax)
        u = np.cross(ax, [0, 1, 0] if abs(ax[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
        ring = [r * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
        for k in range(n):
            c0, c1 = ring[k], ring[(k + 1) % n]; s.quad(list(p0 + c0), list(p1 + c0), list(p1 + c1), list(p0 + c1), uvq)
        for p in (p0, p1):
            for k in range(1, n - 1): s.quad(list(p + ring[0]), list(p + ring[k]), list(p + ring[k + 1]), list(p + ring[k + 1]), uvq)
    def sphere(s, c, r, uvq):
        c = np.array(c, float); n = 8
        for i in range(n):
            for j in range(n * 2):
                def pt(i, j):
                    th = math.pi * i / n; ph = math.pi * j / n
                    rr = r * (1 + 0.12 * math.sin(3 * th + 2 * ph) * math.cos(2 * ph))      # lumpy rock
                    return list(c + rr * np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)]))
                s.quad(pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1), uvq)
    def arr(s): return np.array(s.P, float), np.array(s.uv, float), np.array(s.T, int)

RB = ZA + 60
def static_winch():
    g = Geo()
    for s_ in 'LR':
        x = GX[s_] - np.sign(GX[s_]) * 14
        g.box(x - 6, x + 6, DECK, WY + 8, WZ - 7, WZ + 7)                           # posts
    g.box(-10, 10, DECK, DECK + 16, RB - 10, RB + 10)                                # turning block at the back
    g.prism([0, DECK + 6, WZ - 24], [0, DECK + 6, RB], 3, 6, ROPE_UV)                 # rope along the deck
    g.prism([0, WY - 18, WZ - 6], [0, DECK + 6, WZ - 24], 3, 6, ROPE_UV)              # rope off the drum
    return g.arr()
def spin_x(P, theta):
    R = rotx(theta); c = np.array([0, WY, WZ]); return (P - c) @ R.T + c
def drum_geo():
    g = Geo(); xl = min(abs(GX['L']), abs(GX['R'])) - 20
    g.prism([-xl - 6, WY, WZ], [xl + 6, WY, WZ], 11)
    g.prism([-xl + 8, WY, WZ], [xl - 8, WY, WZ], 16, 10, ROPE_UV)
    for s_ in 'LR':                                                                   # crank arms (rotate with the drum)
        x = GX[s_]; xi = x - np.sign(x) * 8; a = 0 if s_ == 'L' else 180
        e = np.array([0, CR * math.cos(math.radians(a)), CR * math.sin(math.radians(a))])
        g.prism([xi - np.sign(x) * 14, WY, WZ], [xi, WY, WZ], 3.5)
        g.prism([xi, WY, WZ], [xi, WY + e[1], WZ + e[2]], 3)
        g.prism([xi, WY + e[1], WZ + e[2]], [x + np.sign(x) * 8, WY + e[1], WZ + e[2]], 3.6)
    return g.arr()
DRUM = drum_geo(); WSTAT = static_winch()
# ---------------- dressing (USER 06:59): team-coloured orc banners either side facing out, the hut's skulls, orc board shields
def tuv(x0, y0, x1, y1): return [[x0 / 256, y0 / 256], [x1 / 256, y0 / 256], [x1 / 256, y1 / 256], [x0 / 256, y1 / 256]]
BZ, BTOP = -140.0, 482.0
def dress_wood():
    g = Geo()
    for sx in (-1, 1):
        px = sx * (hw(BZ) + 12)
        g.prism([px, bodyy(hw(BZ), BZ) - 10, BZ], [px, BTOP + 18, BZ], 5.5, 8)                       # pole, down the skirt
        g.prism([px, BTOP, BZ - 46], [px, BTOP, BZ + 46], 3.5, 6)                                       # crossbar along the side
        for yy in (DECK - 30, DECK + 4):                                                                 # lashed to the skirt
            g.prism([px - sx * 10, yy, BZ - 7], [px + sx * 3, yy, BZ - 7], 2.2, 5, ROPE_UV); g.prism([px - sx * 10, yy, BZ + 7], [px + sx * 3, yy, BZ + 7], 2.2, 5, ROPE_UV)
        g.prism([px, BTOP + 18, BZ], [px, BTOP + 34, BZ], 2.5, 4)                                        # spike on top
        for z0 in (-46.0, 46.0):                                                                          # skull strings
            g.prism([px, BTOP - 2, BZ + z0 * 0.92], [px, BTOP - 26, BZ + z0 * 0.92], 0.9, 4, ROPE_UV)
    return g.arr()
def dress_cloth():
    P, UV, T = [], [], []
    nz, ny = 6, 12
    for sx in (-1, 1):
        x0 = sx * (hw(BZ) + 17); base = len(P)
        for j in range(ny + 1):
            for i in range(nz + 1):
                fz, fy = i / nz, j / ny
                y = BTOP - 6 - fy * 170
                if fy == 1 and 0 < i < nz: y += 26 * (1 - abs(fz - 0.5) * 2)                          # swallowtail
                z = BZ - 38 + fz * 76
                x = x0 + sx * (3.5 * math.sin(fy * 5.0 + fz * 2.0) * fy)                                  # a little ripple
                P.append([x, y, z]); UV.append([(34 + fy * 176) / 256, (217 + fz * 31) / 256])
        for j in range(ny):
            for i in range(nz):
                a_ = base + j * (nz + 1) + i; T += [[a_, a_ + 1, a_ + nz + 2], [a_, a_ + nz + 2, a_ + nz + 1]] if sx > 0 else [[a_, a_ + nz + 2, a_ + 1], [a_, a_ + nz + 1, a_ + nz + 2]]
        # both faces
        n0 = len(P)
        for k in range(base, n0): P.append(P[k]); UV.append(UV[k])
        T += [[t_[0] + n0 - base, t_[2] + n0 - base, t_[1] + n0 - base] for t_ in T[-nz * ny * 2:]]
    return np.array(P, float), np.array(UV, float), np.array(T, int)
def dress_shields():
    g = Geo()
    for sx in (-1, 1):
        for zc in (-40.0, 45.0):
            w = hw(zc); x = sx * (w + 9); yc = (DECK - 6 + bodyy(w, zc)) / 2 + 8; h = 28
            a_, b_ = [x, yc - h, zc - h], [x, yc - h, zc + h]; c_, d_ = [x + sx * 2, yc + h, zc + h], [x + sx * 2, yc + h, zc - h]
            uv = tuv(46, 2, 126, 58)
            g.quad(a_, b_, c_, d_, [uv[3], uv[2], uv[1], uv[0]]) if sx > 0 else g.quad(a_, d_, c_, b_, [uv[3], uv[0], uv[1], uv[2]])
    return g.arr()
def dress_skulls():
    sk_ = smfw.read(pk.read('C_DU_SP.SMFX'))['objs'][0]; nn = domb(sk_); Pk = sk_['vb'][:, :3].astype(float); Tk = smfw.tris(sk_)
    out_P, out_uv, out_T = [], [], []
    tg = [(sx, z0) for sx in (-1, 1) for z0 in (-46.0, 46.0)]
    for (sx, z0), bn in zip(tg, ('Bone56', 'Bone59', 'Bone62', 'Bone65')):
        sel = nn == bn; tri = Tk[sel[Tk].all(1)]; vv = np.unique(tri); c = Pk[vv].mean(0)
        dst = np.array([sx * (hw(BZ) + 12), BTOP - 36, BZ + z0 * 0.92]); remap = {v: k + len(out_P) for k, v in enumerate(vv)}
        out_P += list(Pk[vv] - c + dst); out_uv += list(sk_['vb'][vv, 6:8]); out_T += [[remap[v] for v in t_] for t_ in tri]
    return np.array(out_P, float), np.array(out_uv, float), np.array(out_T, int)
DRESS = os.environ.get('DRESS') == '1'

def rope_up(hook, attached):
    g = Geo(); a = np.array([0, DECK + 14, RB])
    if attached: g.prism(a, hook, 2.6, 6, ROPE_UV)
    else: g.prism(a, a + np.array([0, 2, -40]), 2.6, 6, ROPE_UV)                      # slack, lying on the deck
    return g.arr()
ROCK_UV = None
def stone_geo(c, show):
    g = Geo()
    if show: g.sphere(c, 13, [[0.30, 0.30], [0.34, 0.30], [0.34, 0.34], [0.30, 0.34]])
    else: g.sphere([0, -5000, 0], 1, [[0.3, 0.3]] * 4)
    return g.arr()
# stone path: in the cup until the release, then flies on with the cup's speed and gravity
STONE = []; vel = None; pos = None
for i in range(NF):
    st = cats[i][3]
    if i < REL: STONE.append((st, True))
    elif i == REL:
        vel = np.array([0, 2.0, 42.0]); pos = st.copy()     # flat and fast, under the stinger; STONE.append((pos.copy(), True))
    elif i < RL1: pos = pos + vel; vel = vel + np.array([0, -0.9, 0]); STONE.append((pos.copy(), pos[1] > -200))
    else: STONE.append((st, True))                                               # loaded again
ATTACH = [not (REL - 2 <= i < RL0 + 6) for i in range(NF)]

# ---------------- render
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh_ = sc.display.shading; sh_.light = 'STUDIO'; sh_.color_type = 'TEXTURE'; sh_.show_specular_highlight = True; sh_.show_cavity = True; sh_.cavity_type = 'WORLD'
sc.display.render_aa = '8'; sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.32, 0.34, 0.38)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
def conv(P): P = np.asarray(P, float) * 0.01; return np.c_[-P[:, 0], -P[:, 2], P[:, 1]]
imgs = {}; mats = {}
def material(tn):
    if tn in mats: return mats[tn]
    tex = texs.get(tn); mat = bpy.data.materials.new(tn); mat.use_nodes = True
    if tex is not None:
        a = tex if tex.shape[2] == 4 else np.dstack([tex, np.full(tex.shape[:2], 255, np.uint8)])
        im = bpy.data.images.new(tn, a.shape[1], a.shape[0], alpha=True); im.pixels.foreach_set((np.flipud(a).astype(np.float32) / 255).ravel())
        nt = mat.node_tree; tnode = nt.nodes.new('ShaderNodeTexImage'); tnode.image = im
        nt.links.new(tnode.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        if (a[..., 3] < 128).any():
            nt.links.new(tnode.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
            try: mat.blend_method = 'CLIP'
            except Exception: pass
    mats[tn] = mat; return mat
def mesh(name, P, uv, T, tn):
    me = bpy.data.meshes.new(name); T = np.asarray(T)[:, [0, 2, 1]]
    me.from_pydata(conv(P).tolist(), [], T.tolist()); me.update()
    uvl = me.uv_layers.new(); uvs = np.asarray(uv)[T.ravel()]; uvl.data.foreach_set('uv', np.c_[uvs[:, 0], 1 - uvs[:, 1]].ravel())
    for p in me.polygons: p.use_smooth = True
    me.materials.append(material(tn)); ob_ = bpy.data.objects.new(name, me); sc.collection.objects.link(ob_); return me
def setco(me, P): me.vertices.foreach_set('co', conv(P).ravel()); me.update()
if os.environ.get('BLACK') == '1': texs['c_du_sc_body'] = np.array(I.open(os.environ.get('BLACKTEX', '/home/claude/work/scorpcat/C_DU_SC_Body_black.png')).convert('RGBA'))
for k, b in enumerate(body): mesh('body%d' % k, b['P'], b['uv'], b['T'], 'c_du_sc_body' if os.environ.get('BLACK') == '1' else b['tex'])
mesh('deck', deck['P'], deck['uv'], deck['T'], deck['tex'])
texs['winch_wood'] = np.clip(texs['c_hu_cp_body'].astype(np.float32) * np.array([1.45, 1.35, 1.2, 1]), 0, 255).astype(np.uint8)
mesh('wstat', WSTAT[0], WSTAT[1], WSTAT[2], 'winch_wood')
if DRESS:
    texs['c_du_on_team'] = np.array(I.open(io.BytesIO(pk.read('C_DU_ON_team.dds'))).convert('RGBA'))
    for nm_, g_, tn_ in (('dwood', dress_wood(), 'c_hu_cp_body'), ('dcloth', dress_cloth(), 'c_du_on_team'), ('dshield', dress_shields(), 'c_du_on_team'), ('dskull', dress_skulls(), 'c_du_sp_body')):
        mesh(nm_, g_[0], g_[1], g_[2], tn_)
m_cat = mesh('cat', cats[0][0], cat['uv'], cat['T'], 'c_hu_cp_body')
m_drum = mesh('drum', DRUM[0], DRUM[1], DRUM[2], 'winch_wood')
r0 = rope_up(cats[0][4], True); m_rope = mesh('rope', r0[0], r0[1], r0[2], 'winch_wood')
s0 = stone_geo(STONE[0][0], True); m_stone = mesh('stone', s0[0], s0[1], s0[2], 'c_du_sp_body')
op0 = orc_pose(0.0); m_orc = []
for k, (o, (P, N)) in enumerate(zip(OOBJ, op0)):
    m_orc.append(mesh('orc%d' % k, P, o['vb'][:, 6:8], smfw.tris(o), smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0].lower()))
# camera
cam = bpy.data.cameras.new('c'); cam.lens = 40; co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
tgt = bpy.data.objects.new('t', None); sc.collection.objects.link(tgt)
if SHOT == 'A':   # wide three-quarter from the front-left, above
    TG, CP = tuple(eval(os.environ.get('TG','(0,330,-60)'))), tuple(eval(os.environ.get('CP','(-1500,700,700)')))
else:             # close on the orc and the winch
    TG, CP = tuple(eval(os.environ.get('TG','(0,335,-10)'))), tuple(eval(os.environ.get('CP','(-420,480,330)')))
tgt.location = conv([TG])[0]; co_.location = conv([CP])[0]
c_ = co_.constraints.new('TRACK_TO'); c_.target = tgt; c_.track_axis = 'TRACK_NEGATIVE_Z'; c_.up_axis = 'UP_Y'
os.makedirs(OUT, exist_ok=True)
frames = STILLS if STILLS is not None else range(int(os.environ.get('F0', 0)), int(os.environ.get('F1', NF)))
for i in frames:
    setco(m_cat, cats[i][0])
    setco(m_drum, spin_x(DRUM[0], THETA[i]))
    rp = rope_up(cats[i][4], ATTACH[i])
    if len(rp[0]) == len(m_rope.vertices): setco(m_rope, rp[0])
    st = stone_geo(*STONE[i]); setco(m_stone, st[0])
    for me, (P, N) in zip(m_orc, orc_pose(THETA[i])): setco(me, P)
    print('frame', i, 'theta %.0f' % THETA[i], 'hand miss %.1f' % RESID)
    sc.render.filepath = os.path.join(OUT, 'f%04d.jpg' % i); bpy.ops.render.render(write_still=True)
print('frames', NF, 'done')
