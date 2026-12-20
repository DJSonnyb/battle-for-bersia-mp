# Scorpion bodies (work/scorpcat/body_build.py's .blend files) -> game-space mesh data for the SMFX writer.
# usage (Blender's python module): python3 body_export.py BLEND OUT.npz
# OUT: P (n,3) game space, N (n,3), UV (n,2) (the unique layout, v flipped back to the file's), T (m,3), and the skin as
#      bones (list of names) + per-vertex up to 3 (bone index, weight); vertices are split where the UV or normal differs.
import sys, numpy as np, bpy
BLEND, OUT = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=BLEND)
ob = bpy.data.objects['body']; me = ob.data
me.calc_loop_triangles()
uv = me.uv_layers['uniq'].data
try: cn = me.corner_normals                     # Blender 4.1+
except AttributeError: me.calc_normals_split(); cn = None
gnames = [g.name for g in ob.vertex_groups]
def b2g(p): return np.array([-p[0], p[2], -p[1]]) * 100.0      # Blender (x, y, z) = (-gx, -gz, gy) / 100
key = {}; P = []; N = []; UV = []; SK = []; T = []
for lt in me.loop_triangles:
    tri = []
    for li, vi in zip(lt.loops, lt.vertices):
        u = uv[li].uv; n = cn[li].vector if cn is not None else me.loops[li].normal
        k = (vi, round(u[0], 6), round(u[1], 6), round(n[0], 3), round(n[1], 3), round(n[2], 3))
        if k not in key:
            key[k] = len(P); v = me.vertices[vi]
            P.append(b2g(v.co)); N.append(np.array([-n[0], n[2], -n[1]])); UV.append((u[0], 1 - u[1]))
            ws = sorted(((g.weight, g.group) for g in v.groups if g.weight > 1e-4), reverse=True)[:3]
            s = sum(w for w, _ in ws) or 1.0
            SK.append([(gi, w / s) for w, gi in ws])
        tri.append(key[k])
    T.append(tri[::-1])                                   # winding back to the game's (x mirrored + axes swapped)
P = np.array(P, np.float32); N = np.array(N, np.float32); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
sk_b = np.full((len(SK), 3), -1, np.int32); sk_w = np.zeros((len(SK), 3), np.float32)
for i, s in enumerate(SK):
    for j, (gi, w) in enumerate(s): sk_b[i, j] = gi; sk_w[i, j] = w
np.savez_compressed(OUT, P=P, N=N, UV=np.array(UV, np.float32), T=np.array(T, np.int32), bones=np.array(gnames), sk_b=sk_b, sk_w=sk_w)
print('exported', len(P), 'verts', len(T), 'tris', len(gnames), 'groups', 'max influences', int((sk_b >= 0).sum(1).max()))
