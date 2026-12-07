"""Bronze cast finish: fuse the strap suit and the crown ring into ONE casting with filleted Y-joins.

Called at the end of build_tower.py:  cast_suit(globals())

Why: the suit runs are boolean-unioned, which leaves sharp creases where branches meet. The physical
model and facade p.7 read as one sculpted bronze casting: every fork swells into a smooth fillet.
Steps: join ribbon_suit + crown_loop -> voxel remesh (watertight, one surface) -> Laplacian smooth
weighted toward the graph's junction/crown nodes (fills each crotch with a fillet) -> light global
smooth (kills voxel stair-steps, keeps the flat band faces) -> decimate to the web budget.
"""
import bpy, json, os, math
from mathutils import Vector
from mathutils.kdtree import KDTree

CAST_VOXEL = 0.085        # m; the band is 0.6 m deep -> ~7 voxels through
CAST_JOIN_R = 5.0         # m; fillet influence radius around each node (~3 strap widths)
CAST_FILLET_IT = 24       # Laplacian iterations at the joins
CAST_FACES = 90000        # web budget for the whole cast
CAST_PARTS = ('ribbon_suit', 'crown_loop')


def cast_suit(g):
    parts = [bpy.data.objects.get(n) for n in CAST_PARTS]
    parts = [o for o in parts if o is not None and o.type == 'MESH']
    if not parts:
        print('CAST skipped: no suit'); return
    mat = parts[0].material_slots[0].material if parts[0].material_slots else None
    col = parts[0].users_collection[0]
    # bake transforms + modifiers into one new mesh
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    bm = bmesh.new()
    for o in parts:
        me = o.evaluated_get(dg).to_mesh()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        o.evaluated_get(dg).to_mesh_clear()
    me = bpy.data.meshes.new('ribbon_cast'); bm.to_mesh(me); bm.free()
    for o in parts:
        bpy.data.objects.remove(o, do_unlink=True)
    ob = bpy.data.objects.new('ribbon_suit', me); col.objects.link(ob)
    if mat: me.materials.append(mat)

    # junction nodes: suit graph nodes that join >= 2 runs, crown landings, and where runs meet the ring
    nodes = []
    path = g.get('SUIT_JSON')
    if path and os.path.exists(path):
        G = json.load(open(path))
        deg = {}
        for e in G['edges']:
            for k in (e['a'], e['b']): deg[k] = deg.get(k, 0) + 1
        for k, n in G['nodes'].items():
            if n.get('kind') in ('junction', 'crown', 'roof') or deg.get(k, 0) >= 2:
                if n.get('kind') != 'podium':
                    nodes.append(Vector(n['p']))

    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True)

    m = ob.modifiers.new('remesh', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = CAST_VOXEL; m.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=m.name)

    vg = ob.vertex_groups.new(name='join')
    if nodes:
        kd = KDTree(len(nodes))
        for i, p in enumerate(nodes): kd.insert(p, i)
        kd.balance()
        for v in me.vertices:
            _, _, d = kd.find(v.co)
            w = max(0.0, 1.0 - d / CAST_JOIN_R)
            if w > 0: vg.add([v.index], w * w * (3 - 2 * w), 'REPLACE')
    m = ob.modifiers.new('fillet', 'LAPLACIANSMOOTH'); m.iterations = CAST_FILLET_IT; m.lambda_factor = 1.0
    m.lambda_border = 0.0; m.use_volume_preserve = True; m.use_normalized = True; m.vertex_group = 'join'
    bpy.ops.object.modifier_apply(modifier=m.name)
    m = ob.modifiers.new('polish', 'SMOOTH'); m.factor = 0.5; m.iterations = 3
    bpy.ops.object.modifier_apply(modifier=m.name)
    n0 = len(me.polygons)
    if n0 > CAST_FACES:
        m = ob.modifiers.new('budget', 'DECIMATE'); m.ratio = CAST_FACES / n0
        bpy.ops.object.modifier_apply(modifier=m.name)
    for p in me.polygons: p.use_smooth = True
    print('CAST one casting: %d parts, %d join nodes, %d -> %d faces' % (len(parts), len(nodes), n0, len(me.polygons)))
