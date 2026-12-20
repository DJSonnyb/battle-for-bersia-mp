"""shared: bone groups, dominant bone per vertex"""
import numpy as np
GROUPS = {'torso': ['Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 Head'],
          'Lua': ['Bip01 L UpperArm'], 'Rua': ['Bip01 R UpperArm'], 'Lfa': ['Bip01 L Forearm'], 'Rfa': ['Bip01 R Forearm'],
          'Lh': ['Bip01 L Hand'], 'Rh': ['Bip01 R Hand'], 'Lth': ['Bip01 L Thigh'], 'Rth': ['Bip01 R Thigh'], 'Lc': ['Bip01 L Calf'],
          'Rc': ['Bip01 R Calf'], 'Lf': ['Bip01 L Foot'], 'Rf': ['Bip01 R Foot']}
G_OF = {b: g for g, bs in GROUPS.items() for b in bs}
def dom(o):
    v = o['vb']; d = np.zeros(len(v), int); wm = np.zeros(len(v))
    for a, b, w in o['w']:
        if w > wm[a]: wm[a] = w; d[a] = b
    return np.array(o['bones'])[d]
NW = 4.0          # facing weight: a point of the orc facing the other way counts as up to 2 * NW units further
