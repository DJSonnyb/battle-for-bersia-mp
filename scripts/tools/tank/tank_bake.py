"""Dwarf Battle Tank, stage 1 (Blender): build the model (tank_model.build), bake its procedural / borrowed materials into one
texture atlas and write the game-space geometry.

  tank_bake.py OUT.npz OUTDIR_PNG [RES]

Groups: 'atlas' (everything but the team parts: one object, its own texture C_HU_DT0_body / _spec), 'team' (the flag and the
four hull shields: texture C_HU_W1_Team, the Battaloon's team-coloured cloth - its UVs come from tank_model). Each Blender object
is bound to one catapult bone (C_CATAPULT.SAF): wheels BoxBone01-04 (by their name), barrels + collars BoxBone06 (recoil),
the rest BoxBone05 (chassis). Game space = (x, z_b, -y_b) (game +z = front = Blender -y)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, bpy, bmesh
import tank_model as TM

def bone_of(name):
    for b in ('BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04'):
        if name.startswith('wheel_' + b): return b
    if name.startswith('barrel') or name.startswith('collar'): return 'BoxBone06'
    return 'BoxBone05'
TEAMNAMES = ('flag', 'shield')
SMALL = ('riv', 'spike', 'tooth', 'grillebar', 'band', 'ring', 'hatchbar', 'seam', 'joint', 'slit', 'hub', 'finial', 'pole',
         'axle', 'floor', 'hammer', 'collar', 'boilerband', 'stackcap')
def uv_scale(name):
    n = name.lower()
    if n.startswith('floor'): return 0.15
    return 0.4 if n.startswith(SMALL) else 1.0

def baked(objs):
    """apply modifiers: one new mesh object per input (evaluated), keeping materials and UVs"""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        oe = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(oe, depsgraph=dg)
        n = bpy.data.objects.new(o.name + '_e', me); bpy.context.scene.collection.objects.link(n); n.matrix_world = o.matrix_world
        n['bone'] = bone_of(o.name); out.append(n)
    for o in objs: bpy.data.objects.remove(o)
    return out

def tag_bone_layer(o):
    """store the bone index (0..5) in a per-vertex int attribute so it survives the join"""
    BN = ['BoxBone05', 'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone06']
    a = o.data.attributes.new('bone', 'INT', 'POINT'); k = BN.index(o['bone'])
    a.data.foreach_set('value', [k] * len(o.data.vertices))

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name
    return o

def rewire_emit(mat, what):
    """route a material's base colour (what='col'), or its spec value (what='spec'), into an Emission shader for an EMIT bake"""
    nt = mat.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'bake_emit'
    metal = bs.inputs['Metallic'].default_value; rough = bs.inputs['Roughness'].default_value
    if what == 'col':
        src = bs.inputs['Base Color']
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        # the game lights metal by its spec map only: brighten metal albedo so it does not read black (dark iron stays dark)
        k = 1.0   # tank_model's colours are the game albedo
        mul.inputs[7].default_value = (k, k, k, 1)
        if src.is_linked: nt.links.new(src.links[0].from_socket, mul.inputs[6])
        else: mul.inputs[6].default_value = src.default_value
        nt.links.new(mul.outputs[2], em.inputs['Color'])
    else:
        v = min(1.0, 0.15 + 0.55 * metal + 0.35 * (1 - rough))
        mk = nt.nodes.get('spec_mask')
        if mk is not None and TM.GRIT:   # Test 61e: lower, broken-up shine (the flat panels flared white in game)
            v *= 1.0 - 0.45 * TM.GRIT
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = v
            nt.links.new(mk.outputs['Value'], mul.inputs[0])
            cv = nt.nodes.new('ShaderNodeCombineXYZ')
            for c_ in ('X', 'Y', 'Z'): nt.links.new(mul.outputs['Value'], cv.inputs[c_])
            nt.links.new(cv.outputs['Vector'], em.inputs['Color'])
        else:
            em.inputs['Color'].default_value = (v, v, v, 1)
    old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].is_linked else None
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return old

def bake_target(objs, img):
    for o in objs:
        for m in o.data.materials:
            nt = m.node_tree
            t = nt.nodes.get('bake_target') or nt.nodes.new('ShaderNodeTexImage'); t.name = 'bake_target'; t.image = img
            nt.nodes.active = t

def fix_image_uvs(objs, layer):
    """image texture nodes of the borrowed materials read the object's original UVs (layer), not the atlas"""
    for o in objs:
        for m in o.data.materials:
            nt = m.node_tree
            for n in list(nt.nodes):
                if n.type == 'TEX_IMAGE' and n.name != 'bake_target' and not n.inputs['Vector'].is_linked:
                    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = layer; nt.links.new(uv.outputs['UV'], n.inputs['Vector'])

def export(o, uvname):
    """game-space vertex buffer: per-loop split by (position, normal, uv); tris; bone index per vertex"""
    me = o.data; me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    P = np.array([v.co for v in me.vertices]); P = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
    R = M[:3, :3]
    bone = np.zeros(len(me.vertices), int)
    if 'bone' in me.attributes: me.attributes['bone'].data.foreach_get('value', bone)
    uvl = me.uv_layers[uvname].data
    try: ln = np.array([l.vector for l in me.corner_normals])
    except Exception: ln = np.array([me.loops[i].normal for i in range(len(me.loops))])
    key = {}; vb = []; vbone = []; tris = []
    for lt in me.loop_triangles:
        tri = []
        for li in lt.loops:
            vi = me.loops[li].vertex_index; n = R @ ln[li]; n /= max(1e-9, np.linalg.norm(n)); uv = uvl[li].uv
            k = (vi, round(n[0], 3), round(n[1], 3), round(n[2], 3), round(uv[0], 5), round(uv[1], 5))
            if k not in key:
                key[k] = len(vb); p = P[vi]
                vb.append([p[0], p[2], -p[1], n[0], n[2], -n[1], uv[0], 1 - uv[1]]); vbone.append(bone[vi])
            tri.append(key[k])
        tris.append(tri)
    return np.array(vb, np.float32), np.array(tris, np.int64), np.array(vbone, np.int32)

def main(out_npz, outdir, res):
    parts = TM.build()
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    objs = baked(objs)
    for o in objs: tag_bone_layer(o)
    team = [o for o in objs if o.name.split('_e')[0].rstrip('.0123456789').startswith(TEAMNAMES)]
    atl = [o for o in objs if o not in team]
    for o in atl:
        if 'UVMap' not in o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        else: o.data.uv_layers['UVMap'].name = 'UVMap'
    for o in team:
        if o.data.uv_layers: o.data.uv_layers[0].name = 'UVMap'
    # atlas UVs, object by object: small repeated parts (rivets, spikes, cog teeth, bars) get a quarter of the texel density
    for o in atl:
        al = o.data.uv_layers.new(name='atlas'); o.data.uv_layers.active = al
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        al = o.data.uv_layers['atlas']                     # re-fetch: edit mode reallocates the layer
        k = uv_scale(o.name)
        if k != 1.0:
            uv = np.zeros(len(o.data.loops) * 2); al.data.foreach_get('uv', uv); al.data.foreach_set('uv', uv * k)
        # area of the object in 3D vs UV: smart_project normalises each object to the unit square - bring it back to world scale
        a3 = sum(p.area for p in o.data.polygons); uv = np.zeros(len(o.data.loops) * 2); al.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        a2 = 0.0
        for p in o.data.polygons:
            q = uv[list(p.loop_indices)]; a2 += 0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1)))
        if a2 > 0: al.data.foreach_set('uv', (uv * (k * math.sqrt(a3 / a2) / 1000.0)).ravel())
    for o in atl: o.data.uv_layers.active = o.data.uv_layers['atlas']
    A = join(atl, 'tank_atlas'); T = join(team, 'tank_team')
    A.data.uv_layers.active = A.data.uv_layers['atlas']
    bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); bpy.context.view_layer.objects.active = A
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    fix_image_uvs([A], 'UVMap')
    sc = bpy.context.scene; sc.cycles.samples = 1; sc.render.bake.margin = 6; sc.render.bake.use_clear = True
    imgs = {}
    for what in ('col', 'spec'):
        img = bpy.data.images.new('bake_' + what, res, res, alpha=False); imgs[what] = img
        saved = {}
        for m in A.data.materials: saved[m.name] = rewire_emit(m, what)
        bake_target([A], img)
        bpy.ops.object.bake(type='EMIT')
        for m in A.data.materials:   # back to the BSDF for the AO pass
            nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            if saved[m.name] is not None: nt.links.new(saved[m.name], out.inputs['Surface'])
            nt.nodes.remove(nt.nodes['bake_emit'])
    ao = bpy.data.images.new('bake_ao', res, res, alpha=False); imgs['ao'] = ao
    sc.cycles.samples = int(os.environ.get('AOS', '48')); sc.world.light_settings.distance = 120.0
    bake_target([A], ao); bpy.ops.object.bake(type='AO')
    os.makedirs(outdir, exist_ok=True)
    arr = {}
    for k, im in imgs.items():
        a = np.array(im.pixels[:], np.float32).reshape(res, res, 4)[::-1, :, :3]; arr[k] = a
        from PIL import Image
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(outdir, 'tank_%s.png' % k))
    vbA, trA, boA = export(A, 'atlas'); vbT, trT, boT = export(T, 'UVMap')
    np.savez(out_npz, vbA=vbA, trA=trA, boA=boA, vbT=vbT, trT=trT, boT=boT, col=arr['col'], spec=arr['spec'], ao=arr['ao'])
    print('atlas verts', len(vbA), 'tris', len(trA), '| team verts', len(vbT), 'tris', len(trT))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1024)
