"""Dwarf Battle Tank - the model (original design; concept v3 approved by the USER 2026-12-18 14:31), built in Blender from script.
Used by tank_gen.py (bake + export); run alone it renders preview shots like the concept.
Blender coords: X right, -Y front, Z up (game = (x, z_b, -y_b)). Units = game units.
Run: python3 concept.py OUT_PREFIX"""
import sys, os, math, io
sys.path.insert(0, '/home/claude/battle-for-bersia-mp/tools/looks')
import numpy as np, bpy, bmesh
from mathutils import Vector, Matrix
import pack, smf
from PIL import Image

PK = pack.Pack('/mnt/user-data/uploads/data1.dat')
S = float(os.environ.get('WS', '1.85'))          # wheel scale

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('BLS', '32')); sc.cycles.use_denoising = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.42, 0.45, 0.5, 1); bg.inputs[1].default_value = 0.55
    sc.view_settings.view_transform = 'Standard'
    return sc

# ---------------------------------------------------------------- materials
_M = {}
GRIT = float(os.environ.get('TANK_GRIT', '1'))   # Test 61f (USER 08:15 "publish the new tank look"): 1 = the grit layers; 0 = the Test 61 look
def noise_mat(name, col, metal, rough, ncol=None, nscale=0.02, bump=0.15):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Metallic'].default_value = metal; bs.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = nscale; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = tuple(ncol or [c * 0.55 for c in col]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(col) + (1,)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bs.inputs['Base Color'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = nscale * 12
        nt.links.new(tc.outputs['Object'], nz2.inputs['Vector']); nt.links.new(nz2.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    _M[name] = m; return m

def worn_mat(name, base, grime, edge, dirt, metal, rough, nscale=0.012, edge_amt=1.0, patina=None):
    """game albedo (the game has no metal shading: colours are what it shows) = base / grime by noise, pale worn edges
    (pointiness), dust towards the ground (world z), optional patina specks; small bump for the concept renders."""
    key = 'w_' + name
    if key in _M: return _M[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Metallic'].default_value = metal; bs.inputs['Roughness'].default_value = rough
    L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord')
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = nscale; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.62
    L(tc.outputs['Object'], nz.inputs['Vector'])
    r1 = N('ShaderNodeValToRGB'); r1.color_ramp.elements[0].position = 0.38; r1.color_ramp.elements[1].position = 0.66
    r1.color_ramp.elements[0].color = tuple(grime) + (1,); r1.color_ramp.elements[1].color = tuple(base) + (1,)
    L(nz.outputs['Fac'], r1.inputs['Fac'])
    # fine streaks (vertical rust / soot runs): stretched noise
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.08, 0.08, 0.008); L(tc.outputs['Object'], mp.inputs['Vector'])
    nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 1.0; nz2.inputs['Detail'].default_value = 6
    L(mp.outputs['Vector'], nz2.inputs['Vector'])
    r2 = N('ShaderNodeMapRange'); r2.inputs['From Min'].default_value = 0.5; r2.inputs['From Max'].default_value = 0.75
    r2.inputs['To Min'].default_value = 0.0; r2.inputs['To Max'].default_value = 0.35; L(nz2.outputs['Fac'], r2.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    L(r2.outputs['Result'], mx.inputs['Factor']); L(r1.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (0.45, 0.4, 0.36, 1)
    cur = mx.outputs[2]
    # worn edges
    if edge_amt:
        geo = N('ShaderNodeNewGeometry')
        r3 = N('ShaderNodeMapRange'); r3.inputs['From Min'].default_value = 0.53; r3.inputs['From Max'].default_value = 0.62
        r3.inputs['To Max'].default_value = edge_amt; L(geo.outputs['Pointiness'], r3.inputs['Value'])
        me_ = N('ShaderNodeMix'); me_.data_type = 'RGBA'; L(r3.outputs['Result'], me_.inputs['Factor']); L(cur, me_.inputs[6])
        me_.inputs[7].default_value = tuple(edge) + (1,); cur = me_.outputs[2]
    if patina:
        vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.06; L(tc.outputs['Object'], vo.inputs['Vector'])
        r5 = N('ShaderNodeMapRange'); r5.inputs['From Min'].default_value = 0.12; r5.inputs['From Max'].default_value = 0.0
        r5.inputs['To Max'].default_value = 0.85; L(vo.outputs['Distance'], r5.inputs['Value'])
        mp_ = N('ShaderNodeMix'); mp_.data_type = 'RGBA'; L(r5.outputs['Result'], mp_.inputs['Factor']); L(cur, mp_.inputs[6])
        mp_.inputs[7].default_value = tuple(patina) + (1,); cur = mp_.outputs[2]
    # dust towards the ground (world z 40 .. 190)
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs['Vector'])
    r4 = N('ShaderNodeMapRange'); r4.inputs['From Min'].default_value = 190; r4.inputs['From Max'].default_value = 40
    r4.inputs['To Max'].default_value = 0.4; L(sep.outputs['Z'], r4.inputs['Value'])
    md = N('ShaderNodeMix'); md.data_type = 'RGBA'; L(r4.outputs['Result'], md.inputs['Factor']); L(cur, md.inputs[6])
    md.inputs[7].default_value = tuple(dirt) + (1,); cur = md.outputs[2]
    if GRIT:   # Test 61e (USER 2026-12-19 07:38, Iddy's video: "needs some grit / detailing"): darker wear, rust runs, mud, scratches
        g = GRIT
        # 1 overall darker / dirtier: multiply by a second, coarser grime noise
        nzc = N('ShaderNodeTexNoise'); nzc.inputs['Scale'].default_value = nscale * 0.5; nzc.inputs['Detail'].default_value = 4
        L(tc.outputs['Object'], nzc.inputs['Vector'])
        rc = N('ShaderNodeMapRange'); rc.inputs['From Min'].default_value = 0.30; rc.inputs['From Max'].default_value = 0.60
        rc.inputs['To Min'].default_value = 1.0; rc.inputs['To Max'].default_value = 1.0 - 0.6 * g; L(nzc.outputs['Fac'], rc.inputs['Value'])
        mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs['Factor'].default_value = 1.0
        cv = N('ShaderNodeCombineXYZ'); L(rc.outputs['Result'], cv.inputs['X']); L(rc.outputs['Result'], cv.inputs['Y']); L(rc.outputs['Result'], cv.inputs['Z'])
        L(cur, mc.inputs[6]); L(cv.outputs['Vector'], mc.inputs[7]); cur = mc.outputs[2]
        # 2 rust runs: thin vertical streaks (noise stretched along z), rust brown, strongest high up (they start at the top edges)
        ms = N('ShaderNodeMapping'); ms.inputs['Scale'].default_value = (0.16, 0.16, 0.005); L(tc.outputs['Object'], ms.inputs['Vector'])
        ns_ = N('ShaderNodeTexNoise'); ns_.inputs['Scale'].default_value = 1.0; ns_.inputs['Detail'].default_value = 8; L(ms.outputs['Vector'], ns_.inputs['Vector'])
        rs = N('ShaderNodeMapRange'); rs.inputs['From Min'].default_value = 0.50; rs.inputs['From Max'].default_value = 0.66
        rs.inputs['To Max'].default_value = 0.85 * g; L(ns_.outputs['Fac'], rs.inputs['Value'])
        mr = N('ShaderNodeMix'); mr.data_type = 'RGBA'; L(rs.outputs['Result'], mr.inputs['Factor']); L(cur, mr.inputs[6])
        mr.inputs[7].default_value = (0.11, 0.042, 0.012, 1); cur = mr.outputs[2]
        # 3 mud splashed up the lower hull: blotchy noise, below z ~120
        nm = N('ShaderNodeTexNoise'); nm.inputs['Scale'].default_value = 0.05; nm.inputs['Detail'].default_value = 12; nm.inputs['Roughness'].default_value = 0.7
        L(tc.outputs['Object'], nm.inputs['Vector'])
        hz = N('ShaderNodeMapRange'); hz.inputs['From Min'].default_value = 165; hz.inputs['From Max'].default_value = 45; L(sep.outputs['Z'], hz.inputs['Value'])
        mm_ = N('ShaderNodeMath'); mm_.operation = 'ADD'; L(nm.outputs['Fac'], mm_.inputs[0]); L(hz.outputs['Result'], mm_.inputs[1])
        rm = N('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.9; rm.inputs['From Max'].default_value = 1.15
        rm.inputs['To Max'].default_value = 0.92 * g; L(mm_.outputs['Value'], rm.inputs['Value'])
        mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; L(rm.outputs['Result'], mu.inputs['Factor']); L(cur, mu.inputs[6])
        mu.inputs[7].default_value = (0.075, 0.055, 0.034, 1); cur = mu.outputs[2]
        # 4 scratches: fine bright lines (thin bands of a high-frequency noise), only on the clean metal
        nk = N('ShaderNodeTexNoise'); nk.inputs['Scale'].default_value = 0.12; nk.inputs['Detail'].default_value = 1
        mk = N('ShaderNodeMapping'); mk.inputs['Scale'].default_value = (1.0, 0.08, 0.35); L(tc.outputs['Object'], mk.inputs['Vector']); L(mk.outputs['Vector'], nk.inputs['Vector'])
        rk = N('ShaderNodeMapRange'); rk.inputs['From Min'].default_value = 0.494; rk.inputs['From Max'].default_value = 0.5
        rk.inputs['To Min'].default_value = 0.0; rk.inputs['To Max'].default_value = 0.6 * g; rk.clamp = True; L(nk.outputs['Fac'], rk.inputs['Value'])
        rk2 = N('ShaderNodeMapRange'); rk2.inputs['From Min'].default_value = 0.5; rk2.inputs['From Max'].default_value = 0.506
        rk2.inputs['To Min'].default_value = 0.6 * g; rk2.inputs['To Max'].default_value = 0.0; rk2.clamp = True; L(nk.outputs['Fac'], rk2.inputs['Value'])
        ka = N('ShaderNodeMath'); ka.operation = 'MINIMUM'; L(rk.outputs['Result'], ka.inputs[0]); L(rk2.outputs['Result'], ka.inputs[1])
        mkx = N('ShaderNodeMix'); mkx.data_type = 'RGBA'; L(ka.outputs['Value'], mkx.inputs['Factor']); L(cur, mkx.inputs[6])
        mkx.inputs[7].default_value = tuple(edge) + (1,); cur = mkx.outputs[2]
        # shine follows the wear: dull where grimy, rusty or muddy (tank_bake multiplies its spec value by 'spec_mask')
        sm1 = N('ShaderNodeMath'); sm1.operation = 'MULTIPLY'; L(rc.outputs['Result'], sm1.inputs[0]); sm1.inputs[1].default_value = 1.0
        inv_r = N('ShaderNodeMath'); inv_r.operation = 'SUBTRACT'; inv_r.inputs[0].default_value = 1.0; L(rs.outputs['Result'], inv_r.inputs[1])
        inv_m = N('ShaderNodeMath'); inv_m.operation = 'SUBTRACT'; inv_m.inputs[0].default_value = 1.0; L(rm.outputs['Result'], inv_m.inputs[1])
        sm2 = N('ShaderNodeMath'); sm2.operation = 'MULTIPLY'; L(sm1.outputs['Value'], sm2.inputs[0]); L(inv_r.outputs['Value'], sm2.inputs[1])
        sm3 = N('ShaderNodeMath'); sm3.operation = 'MULTIPLY'; L(sm2.outputs['Value'], sm3.inputs[0]); L(inv_m.outputs['Value'], sm3.inputs[1])
        sm3.name = 'spec_mask'
    L(cur, bs.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], bs.inputs['Normal'])
    _M[key] = m; return m

# colours are LINEAR (Blender); the baked texture is the sRGB of these (comments: sRGB)
DUST = (0.26, 0.20, 0.12)                                                                    # sRGB .55 .48 .38
def IRON(): return worn_mat('iron', (0.15, 0.155, 0.165), (0.05, 0.047, 0.043), (0.34, 0.34, 0.35), DUST, 0.75, 0.55)   # .42 / .25 / .62
def DARKIRON(): return worn_mat('darkiron', (0.065, 0.065, 0.07), (0.02, 0.019, 0.018), (0.21, 0.21, 0.21), DUST, 0.8, 0.5, 0.02, 0.45)
def BRONZE(): return worn_mat('bronze', (0.45, 0.23, 0.05), (0.12, 0.06, 0.013), (0.83, 0.60, 0.23), DUST, 1.0, 0.32, 0.02, 0.4, (0.10, 0.26, 0.20))
def TEAM(): return noise_mat('team', (0.10, 0.22, 0.62), 0.0, 0.6, (0.06, 0.12, 0.38), 0.03, 0.05)
def SOOT(): return noise_mat('soot', (0.05, 0.045, 0.04), 0.3, 0.8, (0.02, 0.02, 0.02), 0.05, 0.0)
def EMBER():
    if 'ember' in _M: return _M['ember']
    m = bpy.data.materials.new('ember'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (1.0, 0.35, 0.05, 1); bs.inputs['Emission Color'].default_value = (1.0, 0.3, 0.03, 1)
    bs.inputs['Emission Strength'].default_value = 3.0; _M['ember'] = m; return m

def tex_mat(dds, metal=False):
    key = dds + ('#m' if metal else '')
    if key in _M: return _M[key]
    im = Image.open(io.BytesIO(PK.read(dds))).convert('RGBA'); w, h = im.size
    bi = bpy.data.images.new(dds, w, h, alpha=True)
    bi.pixels.foreach_set((np.asarray(im, np.float32)[::-1] / 255.0).ravel()); bi.pack()
    m = bpy.data.materials.new(dds); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bi
    if metal:   # wood -> dark iron: grey, darker, metallic
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.08; hs.inputs['Value'].default_value = 0.85
        nt.links.new(t.outputs['Color'], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value = 0.8; bs.inputs['Roughness'].default_value = 0.5
    else:
        nt.links.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.7
    _M[key] = m; return m

# ---------------------------------------------------------------- mesh helpers
def obj_from_bm(bm, name, mat, smooth=False, bevel=0.0, segs=2):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    if bevel:
        md = ob.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = segs; md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(30)
    for p in me.polygons: p.use_smooth = smooth
    if smooth or bevel:
        try: me.set_sharp_from_angle(angle=math.radians(35))
        except Exception: pass
    return ob

def loft(rings, name, mat, cap0=True, cap1=True, **kw):
    """rings: list of (N,3) closed loops (same N) -> quad strip, optional end caps."""
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs[:-1], vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap0: bm.faces.new(list(reversed(vs[0])))
    if cap1: bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name, mat, **kw)

def octo(hw, zf, zb, c, z, cf=None):
    """plan loop (x, y) of a chamfered rectangle: half width hw, front y=-zf, back y=+zb, chamfer c (front cf)."""
    cf = c if cf is None else cf
    pts = [(-hw + cf, -zf), (hw - cf, -zf), (hw, -zf + cf), (hw, zb - c), (hw - c, zb), (-hw + c, zb), (-hw, zb - c), (-hw, -zf + cf)]
    return np.array([(x, y, z) for x, y in pts], float)

def box(c, s, name, mat, rot=None, **kw):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if rot is not None:
        for v in bm.verts: v.co = rot @ v.co
    for v in bm.verts: v.co += Vector(c)
    return obj_from_bm(bm, name, mat, **kw)

def cyl(p0, p1, r0, r1=None, n=16, name='cyl', mat=None, caps=True, **kw):
    r1 = r0 if r1 is None else r1
    p0 = np.array(p0, float); p1 = np.array(p1, float); ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
    up = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, up); u /= np.linalg.norm(u); v = np.cross(ax, u)
    ring = lambda c, r: np.array([c + r * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    return loft([ring(p0, r0), ring(p1, r1)], name, mat, caps, caps, **kw)

def lathe(prof, c, ax, n=20, name='lathe', mat=None, **kw):
    """prof: list of (r, h) along axis ax from centre c -> surface of revolution."""
    c = np.array(c, float); ax = np.array(ax, float); ax /= np.linalg.norm(ax)
    up = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, up); u /= np.linalg.norm(u); v = np.cross(ax, u)
    rings = [np.array([c + h * ax + r * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]) for r, h in prof]
    return loft(rings, name, mat, False, True, **kw)

def spike(base, d, L, r, n=6, name='spike'):
    base = np.array(base, float); d = np.array(d, float); d /= np.linalg.norm(d)
    return cyl(base, base + d * L, r, 0.6, n, name, DARKIRON(), smooth=False)

def rivets(pts, nrm, r=5.0, name='riv'):
    bm = bmesh.new()
    for p, nm in zip(pts, nrm):
        nm = Vector(nm).normalized(); res = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=r, radius2=r * 0.35, depth=r * 0.8)
        q = nm.to_track_quat('Z', 'Y').to_matrix()
        for v in res['verts']: v.co = q @ (v.co + Vector((0, 0, r * 0.4))) + Vector(p)
    return obj_from_bm(bm, name, DARKIRON())

def from_game(o, sel, scale, centre_game, dest, mat, name):
    """copy vertices sel of a game SMF object, scaled about centre_game, moved to dest (blender coords)."""
    v = o['verts']; t = o['tris']; keep = np.zeros(len(v), bool); keep[sel] = True
    tt = t[keep[t].all(1)]; idx = -np.ones(len(v), int); idx[np.where(keep)[0]] = np.arange(keep.sum())
    P = (v[keep] - centre_game) * scale; P = np.c_[P[:, 0], -P[:, 2], P[:, 1]] + np.array(dest)
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], idx[tt].tolist()); me.update()
    uv = o['uvs'][keep]; ul = me.uv_layers.new(); loops = idx[tt].ravel()
    ul.data.foreach_set('uv', np.c_[uv[loops, 0], 1 - uv[loops, 1]].ravel())
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    return ob

# ---------------------------------------------------------------- the tank
def wheels():
    o = smf.read_smf(PK.read('C_HU_CP.SMFX'))[0]; w = o['weights']; B = o['bones']
    dom = {}
    for vi, b, wt in w:
        if vi not in dom or wt > dom[vi][0]: dom[vi] = (wt, B[b])
    out = []
    # BoxBone01 rear right, 02 front left, 03 front right, 04 rear left (game z front)
    for bn in ('BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04'):
        sel = np.array([vi for vi, (wt, b) in dom.items() if b == bn])
        c = o['verts'][sel]; cen = np.array([0, 58.0, (c[:, 2].min() + c[:, 2].max()) / 2]); cen[0] = np.sign(c[:, 0].mean()) * 176
        side = np.sign(cen[0]); front = cen[2] > 0
        dest = (side * WX, -WZF if front else WZB, 58 * S)
        out.append(from_game(o, sel, S, cen, dest, tex_mat('C_HU_CP_body.dds', True), 'wheel_' + bn))
    return out

WX, WZF, WZB = 196.0, 190.0, 182.0     # wheel centres (blender: x, -y front, y back)

def barrel_pair():
    o = smf.read_smf(PK.read('C_HU_W1.SMFX'))[0]; v = o['verts']; t = o['tris']
    # the four cannon barrels: z 179..290, |x| 57..82, y -282..-218 (ext.py components 0,1,2,8)
    sel = np.where((v[:, 2] >= 178) & (np.abs(v[:, 0]) >= 56) & (np.abs(v[:, 0]) <= 83) & (v[:, 1] <= -217) & (v[:, 1] >= -283))[0]
    upper = sel[v[sel, 1] > -250]                       # the top pair
    out = []
    for sx in (-1, 1):
        s = upper[np.sign(v[upper, 0]) == sx]
        cen = np.array([sx * 69.5, -230.0, 179.0])
        out.append(from_game(o, s, BS, cen, (sx * BX, -BY0, BZ), tex_mat('C_HU_W1_Body.dds'), 'barrel%d' % sx))
    return out

BS, BX, BY0, BZ = 2.8, 50.0, 335.0, 205.0
TEAM_PLAIN = (10 / 256, 62 / 256, 30 / 256, 14 / 256)   # u0, v0, du, dv: plain team cloth below the winged emblem

def build():
    reset()
    I, D, Bz, T = IRON(), DARKIRON(), BRONZE(), TEAM()
    parts = []
    # chassis floor / axles (hidden mostly)
    parts.append(box((0, 0, 72), (300, 560, 40), 'floor', D))
    parts.append(cyl((-WX + 20, -WZF, 58 * S), (WX - 20, -WZF, 58 * S), 14, n=10, name='axleF', mat=D))
    parts.append(cyl((-WX + 20, WZB, 58 * S), (WX - 20, WZB, 58 * S), 14, n=10, name='axleB', mat=D))
    # lower hull: battered walls, chamfered plan, front glacis sloped back
    r0 = octo(246, 335, 320, 70, 56, 70); r1 = octo(244, 345, 322, 70, 160, 75)
    r2 = octo(200, 262, 292, 60, 272, 80)
    parts.append(loft([r0, r1, r2], 'hull', I, True, True, bevel=3.0))
    # bronze belt + top trim
    parts.append(loft([octo(247, 348, 325, 70, 156, 76), octo(247, 348, 325, 70, 174, 76)], 'belt', Bz, False, False, bevel=1.5))
    parts.append(loft([octo(204, 266, 296, 60, 268, 81), octo(204, 266, 296, 60, 282, 81)], 'rim', Bz, False, False, bevel=1.5))
    # upper keep (stepped tier) + its trim + flat roof plate
    k0 = octo(160, 175, 240, 50, 282); k1 = octo(146, 160, 226, 46, 372)
    parts.append(loft([k0, k1], 'keep', I, False, True, bevel=2.5))
    parts.append(loft([octo(150, 164, 230, 47, 362), octo(150, 164, 230, 47, 380)], 'keeprim', Bz, False, True, bevel=1.5))
    # raised roof plate with bronze rune band, lifting rings
    parts.append(loft([octo(112, 120, 185, 34, 380), octo(108, 116, 181, 32, 388)], 'roofplate', D, False, True, bevel=1.5))
    for x in (-1, 1):
        for yy in (-90, 170):
            parts.append(lathe([(9, 0), (9, 4), (0, 6)], (x * 128, yy, 380), (0, 0, 1), n=8, name='ringbase', mat=Bz))
            parts.append(cyl((x * 128 - 9, yy, 392), (x * 128 + 9, yy, 392), 4, n=6, name='ring', mat=D))
    # boiler drum on the rear deck between the stacks
    parts.append(cyl((-78, 262, 300), (78, 262, 300), 46, n=20, name='boiler', mat=D, smooth=True))
    for xx in (-78, -30, 30, 78): parts.append(cyl((xx - 4, 262, 300), (xx + 4, 262, 300), 49, n=20, name='boilerband', mat=Bz))
    parts.append(lathe([(46, 0), (40, 12), (24, 22), (0, 26)], (-78, 262, 300), (-1, 0, 0), n=20, name='boilerend', mat=Bz, smooth=True))
    parts.append(lathe([(46, 0), (40, 12), (24, 22), (0, 26)], (78, 262, 300), (1, 0, 0), n=20, name='boilerend', mat=Bz, smooth=True))
    # steam pipes from the boiler along the keep sides to the front
    for x in (-1, 1):
        pts = [np.array(p, float) for p in ((x * 70, 262, 336), (x * 150, 250, 300), (x * 170, 120, 292), (x * 170, -120, 292), (x * 150, -175, 286))]
        for a, b in zip(pts[:-1], pts[1:]): parts.append(cyl(a, b, 9, n=8, name='pipe', mat=Bz, smooth=True))
        for p in pts[1:-1]: parts.append(cyl(p - [0, 0, 0], p + [0, 0, 0.1], 12, n=8, name='joint', mat=D))
    # bronze cog wheels on the keep sides (engine)
    for x in (-1, 1):
        c = np.array([x * 152, 175, 322]); ax = np.array([x, 0, 0.0])
        prof = [(0, 0), (30, 0)]
        parts.append(cyl(c, c + ax * 8, 30, n=20, name='cog', mat=Bz))
        for k in range(12):
            a = 2 * math.pi * k / 12; d = np.array([0, math.cos(a), math.sin(a)])
            parts.append(box(c + ax * 4 + d * 33, (8, 9, 9), 'tooth', Bz))
        parts.append(cyl(c + ax * 8, c + ax * 14, 9, n=10, name='hub', mat=D))
    # roof hatch with ring handle
    parts.append(cyl((0, 50, 380), (0, 50, 394), 58, n=20, name='hatch', mat=D, bevel=2.0))
    parts.append(cyl((0, 50, 394), (0, 50, 400), 40, n=20, name='hatch2', mat=Bz))
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=12, radius=18)
    parts.append(cyl((-22, 50, 406), (22, 50, 406), 4, n=6, name='hatchbar', mat=Bz))
    bm.free()
    # vision slits on the keep (dark recess plates)
    for x in (-1, 1):
        for yy in (-90, 20, 130):
            parts.append(box((x * 150, yy, 335), (8, 52, 12), 'slit', SOOT()))
            parts.append(box((x * 152, yy, 343), (6, 66, 5), 'slitbrow', Bz))
    for xx in (-60, 60):
        parts.append(box((xx, -165, 335), (52, 8, 12), 'slitf', SOOT())); parts.append(box((xx, -167, 343), (66, 6, 5), 'slitbf', Bz))
    # twin exhaust stacks (rear corners of the keep), short, flared bronze caps
    for x in (-1, 1):
        base = np.array([x * 100, 205, 360]); top = base + np.array([x * 10, 26, 105])
        parts.append(cyl(base, top, 24, 22, n=14, name='stack', mat=D, bevel=1.0))
        parts.append(lathe([(22, 0), (30, 3), (30, 14), (36, 16), (30, 30), (16, 38), (0, 40)], top, top - base, n=14, name='stackcap', mat=Bz, smooth=True))
        for h in (0.25, 0.6):
            p = base + (top - base) * h
            parts.append(cyl(p, p + (top - base) / np.linalg.norm(top - base) * 8, 25, n=14, name='band', mat=Bz))
    # front: bronze gun mantlet (vertical half drum) + twin barrels from the Battaloon
    parts.append(lathe([(0, -46), (84, -46), (90, -38), (90, 38), (84, 46), (0, 46)], (0, -290, 205), (0, 0, 1), n=24, name='mantlet', mat=Bz, smooth=True))
    parts.extend(barrel_pair())
    for x in (-1, 1):
        parts.append(cyl((x * BX, -318, BZ), (x * BX, -352, BZ), 33, n=16, name='collar', mat=Bz, bevel=1.0))
    # ram / plough: chevron wedge at the front bottom with forward spikes
    bm = bmesh.new()
    P = [(-232, -340, 100), (232, -340, 100), (0, -440, 100), (-232, -340, 172), (232, -340, 172), (0, -410, 172)]
    V = [bm.verts.new(p) for p in P]
    for f in ((0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)): bm.faces.new([V[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(obj_from_bm(bm, 'ram', D, bevel=2.5))
    for k in range(-3, 4):
        t = k / 3.0; x = t * 200; y = -340 - (1 - abs(t)) * 86
        d = np.array([t * 0.5, -1, -0.1])
        parts.append(spike((x, y, 138), d, 80 - 14 * abs(t), 15))
    # side skirt spikes (melee spikes) along the belt
    for x in (-1, 1):
        for yy in np.linspace(-250, 250, 7):
            pass
            parts.append(spike((x * 247, yy, 112), (x, 0, -0.35), 46, 10))
    # rear firebox door with ember grille
    parts.append(box((0, 312, 200), (130, 10, 100), 'firedoor', D, bevel=2.0))
    for xx in np.linspace(-45, 45, 6): parts.append(box((xx, 318, 200), (8, 6, 72), 'grillebar', Bz))
    parts.append(box((0, 314, 200), (110, 4, 78), 'embers', EMBER()))
    # rear banner pole with the dwarves' winged emblem flag (the Battaloon / Bomber Wing banner art, team texture)
    parts.append(cyl((-140, 215, 372), (-140, 222, 660), 5, n=8, name='pole', mat=D))
    parts.append(lathe([(8, 0), (8, 6), (0, 12)], (-140, 222, 660), (0, 0.025, 1), n=8, name='finial', mat=Bz))
    me = bpy.data.meshes.new('flag'); V = []; F = []; UV = []
    NU, NV = 10, 4; W_, H_ = 132, 124; u0, u1, v0, v1 = 5 / 256, 57 / 256, 5 / 256, 55 / 256
    for i in range(NU + 1):
        u = i / NU
        for j in range(NV + 1):
            v = j / NV
            V.append((-134 + u * W_, 223 + 16 * math.sin(u * 3.4) * u, 652 - v * H_ - 6 * u))
            UV.append((u0 + (u1 - u0) * u, 1 - (v0 + (v1 - v0) * v)))
    for i in range(NU):
        for j in range(NV):
            a_ = i * (NV + 1) + j; F.append((a_, a_ + NV + 1, a_ + NV + 2, a_ + 1))
    me.from_pydata(V, [], F); me.update(); ul = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices: ul.data[li].uv = UV[me.loops[li].vertex_index]
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('flag', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(tex_mat('C_HU_W1_Team.dds'))
    sd = ob.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = 1.5
    parts.append(ob)
    # team-coloured shield plaques on the hull sides (rune shields, generic dwarf shield shape)
    for x in (-1, 1):
        for yy in (-150, 150):
            c = np.array([x * 226, yy, 214])
            bm = bmesh.new(); prof = [(-36, 40), (36, 40), (36, 0), (0, -46), (-36, 0)]
            V = [bm.verts.new((c[0] + x * 4, c[1] + a, c[2] + b)) for a, b in prof]
            V2 = [bm.verts.new((c[0] + x * 12, c[1] + a * 0.84, c[2] + b * 0.84)) for a, b in prof]
            bm.faces.new(V2 if x > 0 else list(reversed(V2)))
            for i in range(5): bm.faces.new((V[i], V[(i + 1) % 5], V2[(i + 1) % 5], V2[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            sh = obj_from_bm(bm, 'shield', tex_mat('C_HU_W1_Team.dds'))
            ul = sh.data.uv_layers.new()
            for poly in sh.data.polygons:
                for li in poly.loop_indices:
                    co = sh.data.vertices[sh.data.loops[li].vertex_index].co
                    ul.data[li].uv = (TEAM_PLAIN[0] + (co.y - c[1] + 40) / 80 * TEAM_PLAIN[2], 1 - (TEAM_PLAIN[1] + (40 - (co.z - c[2])) / 90 * TEAM_PLAIN[3]))
            parts.append(sh)
            # bronze war-hammer emblem (handle + head)
            parts.append(box((c[0] + x * 12, c[1], c[2] - 4), (3, 7, 50), 'hammerhandle', Bz))
            parts.append(box((c[0] + x * 13, c[1], c[2] + 22), (4, 34, 16), 'hammerhead', Bz))
    # rivet rows: along the belt top, the hull rim and the keep rim
    rp, rn = [], []
    loop = octo(237, 339, 319, 70, 170, 100)
    for ring, z, nz in ((octo(243, 344, 321, 70, 184, 75), 184, 0.0), (octo(203, 265, 295, 60, 262, 80), 262, 0.3), (octo(157, 172, 237, 49, 300), 300, 0.08)):
        for i in range(8):
            a, b = ring[i], ring[(i + 1) % 8]; L = np.linalg.norm(b - a); n = max(2, int(L // 46))
            nrm = np.cross(b - a, [0, 0, 1.0]); nrm /= np.linalg.norm(nrm); nrm = -nrm
            for t in np.linspace(0.06, 0.94, n):
                rp.append(a + (b - a) * t); rn.append(nrm + np.array([0, 0, nz]))
    parts.append(rivets(rp, rn, 5.5))
    # vertical plate seams on the hull (bronze strips) + rivets on them
    rp, rn = [], []
    for i in range(8):
        a0, b0 = r1[i], r2[i]
        parts.append(cyl(a0 + [0, 0, 18], b0 - [0, 0, 6], 5, n=6, name='seam', mat=Bz))
    for x in (-1, 1):
        for yy in (-75, 75):
            a0 = np.array([x * 240, yy, 176]); b0 = np.array([x * 204, yy, 266])
            parts.append(cyl(a0, b0, 4, n=6, name='seam', mat=D))
            for t in np.linspace(0.1, 0.9, 4): rp.append(a0 + (b0 - a0) * t + [x * 4, 0, 0]); rn.append([x, 0, 0.1])
    parts.append(rivets(rp, rn, 5))
    parts.extend(wheels())
    return parts

def camera(target, dist, yaw, pitch, lens=50):
    c = Vector(target); a, b = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)))   # yaw 0 = looking from the front
    eye = c - d * dist
    cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.clip_start = 1; cam.clip_end = 100000; ob = bpy.data.objects.new('cam', cam); bpy.context.scene.collection.objects.link(ob)
    ob.location = eye; ob.rotation_euler = (c - eye).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = ob

def lights():
    for nm, rot, e in (('key', (50, 0, 35), 3.4), ('fill', (65, 0, -150), 1.2), ('rim', (20, 0, 180), 1.5)):
        l = bpy.data.lights.new(nm, 'SUN'); l.energy = e; ob = bpy.data.objects.new(nm, l)
        ob.rotation_euler = tuple(math.radians(r) for r in rot); bpy.context.scene.collection.objects.link(ob)

def ground():
    m = noise_mat('ground', (0.36, 0.31, 0.22), 0.0, 0.95, (0.22, 0.2, 0.14), 0.01, 0.2)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3000); obj_from_bm(bm, 'ground', m)

if __name__ == '__main__':
    out = sys.argv[1]
    build(); lights(); ground()
    sc = bpy.context.scene; sc.render.resolution_x = int(os.environ.get('RW', 900)); sc.render.resolution_y = int(os.environ.get('RH', 640))
    shots = eval(os.environ.get('SHOTS', "[('34',-38,16),('side',-90,6),('rear34',145,18)]"))
    for nm, yaw, pit in shots:
        for o in [o for o in bpy.data.objects if o.name == 'cam']: bpy.data.objects.remove(o)
        camera((0, 0, 250), float(os.environ.get('DIST', 2300)), yaw, pit)
        sc.render.filepath = '%s_%s.png' % (out, nm); bpy.ops.render.render(write_still=True)
    print('verts', sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'))
