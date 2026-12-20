"""Render the finished tank files (assets/tank/units) posed in a motion frame, as tank_prev does (textures from the dds files).
  tank_pose.py UNITS_DIR OUT.png "[(motion, frame, label), ...]" """
import sys, os, io, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'looks'))
import numpy as np, bpy
from PIL import Image, ImageDraw
import pack, saf, smfw, tank_prev as TP, tank_model as TM
def dds(path): return np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
def main(units, out, shots):
    m = smfw.read(open(os.path.join(units, 'C_HU_DT0.SMFX'), 'rb').read()); fr, B = saf.read_saf(open(os.path.join(units, 'C_CATAPULT.SAF'), 'rb').read())
    Bd = {b['name']: b for b in B}; pk = pack.Pack('/mnt/user-data/uploads/data1.dat')
    tt = np.asarray(Image.open(io.BytesIO(pk.read('C_HU_W1_Team.dds'))).convert('RGBA'), np.float32) / 255
    ims = []
    for mo, f, lab in eval(shots):
        TM.reset(); TM._M.clear(); W = saf.pose(B, mo, f)
        A = TP.mat('a', TP.img('col', dds(os.path.join(units, 'C_HU_DT0_body.dds'))), TP.img('spec', dds(os.path.join(units, 'C_HU_DT0_spec.dds'))))
        T_ = TP.mat('t', TP.img('team', tt))
        for o, mt in zip(m['objs'], (A, T_)):
            v = np.c_[o['vb'][:, :3], np.ones(len(o['vb']))]; P = np.zeros((len(v), 3))
            for b, name in enumerate(o['bones']):
                s = o['w']['b'] == b; P[s] = (v[s] @ (Bd[name]['ib'] @ W[name]))[:, :3]
            vb = o['vb'].copy(); vb[:, :3] = P
            TP.mesh(o['name'], vb, smfw.tris(o), mt)
        TM.lights(); TM.ground()
        sc = bpy.context.scene; sc.render.resolution_x = 640; sc.render.resolution_y = 460
        yaw = float(os.environ.get('YAW', -55)); TM.camera((0, 0, 220), float(os.environ.get('DIST', 1700)), yaw, 10)
        p = out.replace('.png', '_%d_%d.png' % (mo, f)); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        im = Image.open(p).convert('RGB'); ImageDraw.Draw(im).text((8, 6), lab, fill=(255, 255, 255)); ims.append(im)
    cols = 3; sh = Image.new('RGB', (640 * cols, 460 * ((len(ims) + cols - 1) // cols)))
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 640, (i // cols) * 460))
    sh.save(out)
if __name__ == '__main__': main(*sys.argv[1:4])
