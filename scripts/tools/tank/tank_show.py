"""Share render of the finished tank (assets/tank/units): front / rear / side at 1400 x 1000.  python3 tank_show.py OUTDIR"""
import sys, os
T = '/home/claude/battle-for-bersia-mp/scripts/tools/tank'; sys.path.insert(0, T); sys.path.insert(0, '/home/claude/battle-for-bersia-mp/tools/looks')
import numpy as np, bpy, io
from PIL import Image
import pack, saf, smfw, tank_prev as TP, tank_model as TM
units = os.environ.get('TANK_UNITS', '/home/claude/battle-for-bersia-mp/assets/tank/units')
def dds(p): return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255
m = smfw.read(open(os.path.join(units, 'C_HU_DT0.SMFX'), 'rb').read()); fr, B = saf.read_saf(open(os.path.join(units, 'C_CATAPULT.SAF'), 'rb').read())
Bd = {b['name']: b for b in B}; pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
tt = np.asarray(Image.open(io.BytesIO(pk.read('C_HU_W1_Team.dds'))).convert('RGBA'), np.float32) / 255
out = sys.argv[1]
SHOTS = [('front', 10, 0, -40, 2350, 14, 250), ('rear', 10, 0, 140, 2200, 16, 260), ('side', 10, 0, -90, 2500, 8, 250)]
for name, mo, f, yaw, dist, pitch, tz in [x for x in SHOTS if x[0] in os.environ.get('TANK_SHOTS', 'front,rear,side').split(',')]:
    TM.reset(); TM._M.clear(); W = saf.pose(B, mo, f)
    A = TP.mat('a', TP.img('col', dds(os.path.join(units, 'C_HU_DT0_body.dds'))), TP.img('spec', dds(os.path.join(units, 'C_HU_DT0_spec.dds'))))
    T_ = TP.mat('t', TP.img('team', tt))
    for o, mt in zip(m['objs'], (A, T_)):
        v = np.c_[o['vb'][:, :3], np.ones(len(o['vb']))]; P = np.zeros((len(v), 3))
        for b, bn in enumerate(o['bones']):
            s = o['w']['b'] == b; P[s] = (v[s] @ (Bd[bn]['ib'] @ W[bn]))[:, :3]
        vb = o['vb'].copy(); vb[:, :3] = P
        TP.mesh(o['name'], vb, smfw.tris(o), mt)
    TM.lights(); TM.ground()
    sc = bpy.context.scene; sc.render.resolution_x = 1400; sc.render.resolution_y = 1000
    TM.camera((0, 0, tz), dist, yaw, pitch)
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
