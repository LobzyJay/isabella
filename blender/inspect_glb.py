import bpy, sys, math
from mathutils import Vector
src, out = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
meshes = [o for o in sc.objects if o.type == 'MESH']
tris = sum(len(o.data.polygons) for o in meshes)
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print('INFO objects', len(meshes), 'faces', tris, 'min', tuple(round(v,3) for v in mn), 'max', tuple(round(v,3) for v in mx),
      'mats', [m.name for o in meshes for m in o.data.materials][:5], 'uv', [len(o.data.uv_layers) for o in meshes][:3])
size = mx - mn; c = (mn + mx)/2
clay = bpy.data.materials.new('c'); clay.use_nodes = True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.62,0.6,0.57,1)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35,0.36,0.38,1)
for name, loc, rot, e in [('k', (-1,-1.2,1.2), (0.9,0,-0.7), 4), ('r', (1,1,1), (-0.9,0,2.4), 2)]:
    d = bpy.data.lights.new(name, 'SUN'); d.energy = e; o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.rotation_euler = rot
cd = bpy.data.cameras.new('c'); cd.lens = 165; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
H = max(size); cd.clip_end = H*100
r = sc.render; r.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y = 700, 1100
for tag, ang in [('a', 0), ('b', 1.57), ('c', 3.14), ('d', 4.71)]:
    up_is_z = size.z >= size.y
    d = H*11
    if up_is_z:
        cam.location = c + Vector((math.sin(ang)*d, -math.cos(ang)*d, 0))
    else:
        cam.location = c + Vector((math.sin(ang)*d, 0, math.cos(ang)*d))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Z' if up_is_z else 'Y').to_euler()
    sc.view_layers[0].material_override = clay
    r.filepath = f'{out}_{tag}.png'; bpy.ops.render.render(write_still=True)
