"""Cast fillets at the suit's Y-joins (step 2 of 2: swap the patches into ribbon_suit, in Blender).

  Blender -b <file.blend> --python blender/suit_joins_stitch.py [-- joins.npy]

For each junction from blender/suit_joins.py: decimate the marching-cubes patch to the web budget, cut both
the suit and the patch with the same plane across every arm, delete the suit's faces inside the junction
region, keep the patch's faces inside it, join and weld the seams.
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else 'blender'
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
NPY = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1])), 'work', 'suit_joins.npy')
PATCH_EDGE = 0.12          # target edge length on the fillet patch (m)
WELD = 0.012               # seam weld distance (m)

J = np.load(NPY, allow_pickle=True).item()

suit = bpy.data.objects['ribbon_suit']
M = suit.matrix_world.copy(); Mi = M.inverted()
mat = suit.data.materials[0] if suit.data.materials else None


def classifier(jn, key='cls_l'):
    P, L = jn['cls_p'], jn[key]
    kd = KDTree(len(P))
    for i, p in enumerate(P): kd.insert(Vector(p), i)
    kd.balance()
    return lambda x: bool(L[kd.find(x)[1]])


def cut(bm, arms, near_r=1.45):
    for a in arms:
        co = Vector(a['p']); no = Vector(a['t'])
        vs = {v for v in bm.verts if (v.co - co).length < near_r + 2.0}
        fs = {f for f in bm.faces if any(v in vs for v in f.verts) and (f.calc_center_median() - co).length < near_r + 1.5}
        es = {e for f in fs for e in f.edges}
        vs = {v for e in es for v in e.verts}
        if fs:
            bmesh.ops.bisect_plane(bm, geom=list(fs) + list(es) + list(vs), dist=1e-5, plane_co=co, plane_no=no)


bm = bmesh.new(); bm.from_mesh(suit.data); bm.transform(M)
n_before = len(bm.faces)
report = []
for name, jn in J.items():
    # crown: fuse the loop into the suit first, and drop old landing connectors that no strap run explains
    for on in jn.get('join_objects', []):
        lo_ = bpy.data.objects.get(on)
        if lo_ is None: continue
        lm = lo_.data.copy(); lm.transform(lo_.matrix_world); bm.from_mesh(lm); bpy.data.meshes.remove(lm)
        bpy.data.objects.remove(lo_, do_unlink=True)
    if 'keep_p' in jn:
        kp_ = KDTree(len(jn['keep_p']))
        for i, p_ in enumerate(jn['keep_p']): kp_.insert(Vector(p_), i)
        kp_.balance()
        bm.faces.ensure_lookup_table()
        stray = [f for f in bm.faces if f.calc_center_median().z > jn['drop_above'] and kp_.find(f.calc_center_median())[2] > jn['drop_dist']]
        bmesh.ops.delete(bm, geom=stray, context='FACES')
        print('DROP stray landing faces', len(stray))
    inside = classifier(jn)
    # suit: cut, drop the junction region
    cut(bm, jn['arms'])
    bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if (f.calc_center_median() - Vector(jn['J'])).length < jn.get('delete_radius', 25) and inside(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    # patch: decimate, cut, keep the region
    me = bpy.data.meshes.new('patch_' + name)
    me.from_pydata([tuple(v) for v in jn['verts']], [], [tuple(int(i) for i in f) for f in jn['faces']])   # marching-cubes winding already faces out (reversing it turned patches inside-out)
    ob = bpy.data.objects.new('patch_' + name, me); bpy.context.scene.collection.objects.link(ob)
    area = sum(p.area for p in me.polygons); target = area / (PATCH_EDGE * PATCH_EDGE * 0.5)
    md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = min(1.0, target / len(me.polygons)); md.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); pm = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob, do_unlink=True)
    pb = bmesh.new(); pb.from_mesh(pm)
    keep = classifier(jn, 'cls_k')
    pb.faces.ensure_lookup_table()
    bmesh.ops.delete(pb, geom=[f for f in pb.faces if not keep(f.calc_center_median())], context='FACES')
    tmp = bpy.data.meshes.new('tmp'); pb.to_mesh(tmp); pb.free()
    if os.environ.get('JOIN_DEBUG'):
        for p_ in tmp.polygons: p_.material_index = 1
    nv0 = len(bm.verts); bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp); bpy.data.meshes.remove(pm)
    report.append((name, len(dead)))

# weld every open seam
# no weld: each patch overlaps the band past every cut, 1 cm inside it

# drop small loose crumbs the cuts leave behind (bm is in world space here)
MIN_PART = int(os.environ.get('MIN_PART', '400')); CRUMB_Z = float(os.environ.get('CRUMB_Z', '190'))
bm.faces.ensure_lookup_table(); seen = set(); crumbs = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; comp = []; seen.add(f.index)
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    if len(comp) < MIN_PART and max(g.calc_center_median().z for g in comp) > CRUMB_Z: crumbs += comp
if crumbs:
    bmesh.ops.delete(bm, geom=crumbs, context='FACES'); print('CRUMBS removed faces', len(crumbs))

open_edges = sum(1 for e in bm.edges if e.is_boundary)
bm.transform(Mi)
new = bpy.data.meshes.new('ribbon_suit'); bm.to_mesh(new); bm.free()
for p in new.polygons: p.use_smooth = True
old = suit.data; suit.data = new; bpy.data.meshes.remove(old)
if mat and not new.materials: new.materials.append(mat)
if os.environ.get('JOIN_DEBUG'):
    red = bpy.data.materials.new('dbg_red'); red.diffuse_color = (1, 0, 0, 1); red.use_nodes = True
    red.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 0, 0, 1)
    new.materials.append(red)
print('STITCH', report, 'faces', n_before, '->', len(new.polygons), 'open edges', open_edges)
bpy.ops.wm.save_mainfile()
