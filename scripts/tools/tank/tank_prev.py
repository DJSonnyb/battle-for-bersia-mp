"""Preview the exported Dwarf Battle Tank (tank_bake npz, or the finished SMFX + dds) the way the game draws it: the diffuse
texture (x AO when from the npz) on a matte surface with a little spec, team texture on the flag / shields.
  tank_prev.py NPZ OUT.png [team texture name] [SHOTS env]"""
import sys, os, io, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'looks'))
import numpy as np, bpy
from mathutils import Vector
from PIL import Image
import pack

def img(name, arr):
    h, w = arr.shape[:2]; a = np.ones((h, w, 4), np.float32); a[..., :3] = arr[..., :3]
    if arr.shape[2] == 4: a[..., 3] = arr[..., 3]
    im = bpy.data.images.new(name, w, h, alpha=True); im.pixels.foreach_set(a[::-1].ravel()); im.pack(); return im

def mat(name, im, spec=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6; bs.inputs['Metallic'].default_value = 0.0
    if spec is not None:
        s = nt.nodes.new('ShaderNodeTexImage'); s.image = spec; s.image.colorspace_settings.name = 'Non-Color'
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(s.outputs['Color'], inv.inputs[1]); nt.links.new(inv.outputs[0], bs.inputs['Roughness'])
    return m

def mesh(name, vb, tr, m):
    P = vb[:, :3].astype(float); P = np.c_[P[:, 0], -P[:, 2], P[:, 1]]
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], tr.tolist()); me.update()
    ul = me.uv_layers.new(); loops = tr.ravel(); uv = vb[:, 6:8]
    ul.data.foreach_set('uv', np.c_[uv[loops, 0], 1 - uv[loops, 1]].ravel())
    N = vb[:, 3:6].astype(float); N = np.c_[N[:, 0], -N[:, 2], N[:, 1]]
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set_from_vertices(N.tolist())
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def main(npz, out, team='C_HU_W1_Team.dds'):
    import tank_model as TM
    TM.reset()
    D = np.load(npz)
    col = D['col'] * (0.35 + 0.65 * D['ao'])
    A = mat('atlas', img('col', col), img('spec', D['spec']))
    pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
    tt = np.asarray(Image.open(io.BytesIO(pk.read(team))).convert('RGBA'), np.float32) / 255
    T = mat('team', img('team', tt))
    mesh('tank', D['vbA'], D['trA'], A); mesh('team', D['vbT'], D['trT'], T)
    TM.lights(); TM.ground()
    sc = bpy.context.scene; sc.render.resolution_x = int(os.environ.get('RW', 900)); sc.render.resolution_y = int(os.environ.get('RH', 640))
    shots = eval(os.environ.get('SHOTS', "[('34',-40,15),('side',-90,5),('rear34',140,18),('front',0,8)]"))
    ims = []
    for nm, yaw, pit in shots:
        for o in [o for o in bpy.data.objects if o.name == 'cam']: bpy.data.objects.remove(o)
        TM.camera((0, 0, 250), float(os.environ.get('DIST', 1900)), yaw, pit)
        p = out.replace('.png', '_%s.png' % nm); sc.render.filepath = p; bpy.ops.render.render(write_still=True); ims.append(p)
    W, H = sc.render.resolution_x, sc.render.resolution_y; cols = 2 if len(ims) > 1 else 1
    sheet = Image.new('RGB', (W * cols, H * ((len(ims) + cols - 1) // cols)))
    for i, p in enumerate(ims): sheet.paste(Image.open(p).convert('RGB'), ((i % cols) * W, (i // cols) * H))
    sheet.save(out)

if __name__ == '__main__':
    main(*sys.argv[1:])
