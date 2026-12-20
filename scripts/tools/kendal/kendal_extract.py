# Kendal.blend (KUF2, USER upload 2026-12-19) -> kuf2.npz + tex/ (packed textures). Run with Blender's Python module (bpy): python3 -c "exec(open('kendal_extract.py').read())" in the output folder.
import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath='/mnt/user-data/uploads/11707ff6-Kendal.blend')
out={}
for name in ['c_esh_kd000','c_esh_kd000_mantle','c_esh_kd000_l_mantle','c_esh_kd000_r_mantle','c_esh_kd000_tail','e_esh_kd000','e_esh_kd010']:
    o=bpy.data.objects[name]; me=o.data
    me.calc_loop_triangles()
    M=np.array(o.matrix_world)
    P=np.array([v.co[:] for v in me.vertices]); P=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]
    uvl=me.uv_layers.active.data
    tris=[]; mats=[]; luv=[]; lnr=[]; lv=[]
    for t in me.loop_triangles:
        for k in range(3):
            li=t.loops[k]; lv.append(t.vertices[k]); luv.append(uvl[li].uv[:]); lnr.append(t.split_normals[k][:])
        mats.append(t.material_index)
    lv=np.array(lv); luv=np.array(luv); lnr=np.array(lnr)
    lnr=lnr@M[:3,:3].T
    gn=[g.name for g in o.vertex_groups]
    wv=[];wb=[];ww=[]
    for v in me.vertices:
        for g in v.groups:
            if g.weight>1e-4: wv.append(v.index); wb.append(g.group); ww.append(g.weight)
    key=name
    out[key+'/P']=P; out[key+'/lv']=lv; out[key+'/luv']=luv; out[key+'/lnr']=lnr; out[key+'/mat']=np.array(mats)
    out[key+'/wv']=np.array(wv,int); out[key+'/wb']=np.array(wb,int); out[key+'/ww']=np.array(ww)
    out[key+'/groups']=np.array(gn); out[key+'/mats']=np.array([m.name for m in me.materials])
    print(name,len(P),len(mats),np.bincount(mats))
# images
import os
os.makedirs('tex',exist_ok=True)
for im in bpy.data.images:
    if im.packed_file:
        open('tex/'+im.name,'wb').write(im.packed_file.data)
np.savez_compressed('kuf2.npz',**out)
