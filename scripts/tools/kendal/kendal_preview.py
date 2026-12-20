#!/usr/bin/env python3
"""Preview renders for the Kendal look: posed through C_KENDAL.SAF with the engine's rules (smfx_render.pose_skin), all bone
weights blended (linear skinning), drawn with Blender Workbench (textured, studio light), many figures in one picture.
  figures = [(smfx_bytes, {material texture base name -> RGB(A) uint8 array}, clip or None, frame, yaw_deg, label), ...]"""
import sys, os, io, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, os.path.join(HERE, '..'))
import smfw, smfx_render as SR

def posed(smfx, saf_d, clip, frame):
    m = smfw.read(smfx); saf = SR.parse_saf(saf_d); sk = SR.pose_skin(saf, clip, frame)
    outs = []
    for o in m['objs']:
        t = smfw.tris(o)
        if len(t) == 0 or not o['hm']: continue
        P = o['vb'][:, :3].astype(float); N = o['vb'][:, 3:6].astype(float); uv = o['vb'][:, 6:8].astype(float)
        if o['flags'] and o['w'] is not None and len(o['w']):
            Q = np.zeros_like(P); NN = np.zeros_like(N); Ph = np.c_[P, np.ones(len(P))]
            for b in range(len(o['bones'])):
                sel = o['w']['b'] == b
                if not sel.any(): continue
                Mb = sk.get(o['bones'][b], np.eye(4)); v = o['w']['v'][sel]; w = o['w']['w'][sel][:, None]
                np.add.at(Q, v, w * (Ph[v] @ Mb)[:, :3]); np.add.at(NN, v, w * (N[v] @ Mb[:3, :3]))
            P, N = Q, NN
        outs.append(dict(P=P, N=N, uv=uv, T=t, tex=smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0].lower()))
    return outs

def render(figures, out_png, W=1800, H=760, spacing=150, labels=True, zoom=None, transparent=False, bg=(0.32, 0.34, 0.38)):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_specular_highlight = True
    sh.show_cavity = True; sh.cavity_type = 'WORLD'
    sc.display.render_aa = '8'
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.film_transparent = transparent
    sc.world = bpy.data.worlds.new('w'); sc.world.color = bg
    sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    imgs = {}
    for k, (objs, texs, label) in enumerate(figures):
        for j, o in enumerate(objs):
            P = o['P'] * 0.01; P = np.c_[-P[:, 0], -P[:, 2], P[:, 1]]                 # Heroes (left-handed, y up) -> Blender
            yaw = math.radians(o.get('yaw', 0)); c, s = math.cos(yaw), math.sin(yaw)
            P = P @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T; P[:, 0] += k * spacing * 0.01
            T = o['T'][:, [0, 2, 1]]
            me = bpy.data.meshes.new('m%d_%d' % (k, j)); me.from_pydata(P.tolist(), [], T.tolist()); me.update()
            uvl = me.uv_layers.new(); uvs = o['uv'][T.ravel()]; uvs = np.c_[uvs[:, 0], 1 - uvs[:, 1]]
            uvl.data.foreach_set('uv', uvs.ravel())
            for p in me.polygons: p.use_smooth = True
            ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob)
            tex = texs.get(o['tex'])
            if tex is not None:
                key = o['tex'] + '_%x' % id(tex)
                if key not in imgs:
                    a = tex if tex.shape[2] == 4 else np.dstack([tex, np.full(tex.shape[:2], 255, np.uint8)])
                    im = bpy.data.images.new(key, a.shape[1], a.shape[0], alpha=True)
                    im.pixels.foreach_set((np.flipud(a).astype(np.float32) / 255).ravel()); imgs[key] = im
                mat = bpy.data.materials.new(key); mat.use_nodes = True
                nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = imgs[key]; tn.interpolation = 'Closest' if False else 'Linear'
                nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
                if tex.shape[2] == 4 and (tex[..., 3] < 128).any():
                    nt.links.new(tn.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
                    try: mat.blend_method = 'CLIP'
                    except Exception: pass
                me.materials.append(mat)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'
    n = len(figures); span = (n - 1) * spacing * 0.01
    cam.ortho_scale = max(span + 2.2, 2.6 * W / H)
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = (span / 2, -12, 1.18); co.rotation_euler = (math.radians(90), 0, 0)
    if zoom: cam.ortho_scale = zoom[2]; co.location = (zoom[0], -12, zoom[1]); labels = False   # (x, z, width) in metres
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    if labels:
        from PIL import Image, ImageDraw
        im = Image.open(out_png).convert('RGB'); d = ImageDraw.Draw(im)
        px = W / cam.ortho_scale
        for k, (_, _, label) in enumerate(figures):
            x = W / 2 + (k * spacing * 0.01 - span / 2) * px
            d.text((x - 3.2 * len(label), H - 22), label, fill=(235, 235, 235))
        im.save(out_png)

def weapon(smfx, saf_d, clip, frame, bone):
    """a rigid weapon mesh at a bone's posed world matrix (the K2A equipment attach)"""
    m = smfw.read(smfx); saf = SR.parse_saf(saf_d); sk = SR.pose_skin(saf, clip, frame)
    inv = {b['name']: b['inv'] for b in saf['bones']}
    Wm = np.linalg.inv(inv[bone]) @ sk[bone]
    outs = []
    for o in m['objs']:
        t = smfw.tris(o)
        if len(t) < 2 or not o['hm']: continue
        P = (np.c_[o['vb'][:, :3], np.ones(len(o['vb']))] @ Wm)[:, :3]; N = o['vb'][:, 3:6] @ Wm[:3, :3]
        outs.append(dict(P=P, N=N, uv=o['vb'][:, 6:8].astype(float), T=t, tex=smfw.mat_tex(o['mat'], 0).rsplit('.', 1)[0].lower()))
    return outs
