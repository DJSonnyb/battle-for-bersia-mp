# Kendal.blend -> kuf2_weapons.npz: the KUF2 mace e_esh_kd000 / warhammer e_esh_kd010 in their own coordinates + their world matrix (bpy)
import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath='/mnt/user-data/uploads/11707ff6-Kendal.blend')
out={}
for name in ['e_esh_kd000','e_esh_kd010']:
    o=bpy.data.objects[name]; me=o.data; me.calc_loop_triangles()
    P=np.array([v.co[:] for v in me.vertices]); uvl=me.uv_layers.active.data
    lv=[];luv=[];lnr=[]
    for t in me.loop_triangles:
        for k in range(3): li=t.loops[k]; lv.append(t.vertices[k]); luv.append(uvl[li].uv[:]); lnr.append(t.split_normals[k][:])
    out[name+'/P']=P; out[name+'/lv']=np.array(lv); out[name+'/luv']=np.array(luv); out[name+'/lnr']=np.array(lnr); out[name+'/M']=np.array(o.matrix_world)
    print(name,'local min',P.min(0).round(3),'max',P.max(0).round(3),'scale',o.scale[:])
np.savez_compressed('kuf2_weapons.npz',**out)
