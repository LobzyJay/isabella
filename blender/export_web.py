"""Web export of the full cast: optimised GLB (Draco + instanced garden + baked AO) for three.js.

    Blender -b blender/work/full_cast.blend --python blender/export_web.py -- desktop
    Blender -b blender/work/full_cast.blend --python blender/export_web.py -- mobile
    options: --no-ao (skip the bake), --keep (save the export state to blender/work/web_<tier>.blend)

Never saves over the source .blend. Works on copies in a 'web_export' collection:
 1. copies every visible, render-enabled mesh with its modifiers applied
 2. cuts triangles where it can't be seen at hero distance (strap collapse, slab planar dissolve, rails)
 3. garden props that share a mesh stay shared and export as GPU instances (EXT_mesh_gpu_instancing)
 4. everything else is merged by material (slabs stay their own group: the web slab shader needs slab_* names)
 5. bakes ambient occlusion (Cycles, distance AO_DIST) into a second UV set 'AO', wired to the glTF
    occlusion slot, so three.js loads it as aoMap on uv1 (it darkens only ambient/env light: live lights
    and material changes on the web side keep working)
 6. exports public/assets/3d/web/tower_<tier>.glb (Draco, WebP textures)
Material names survive (a per-object copy is 'name.001'; the web library strips the suffix).
"""
import bpy, bmesh, sys, os, re, math, time
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TIER = next((a for a in argv if not a.startswith('--')), 'desktop')
DO_AO = '--no-ao' not in argv
KEEP = '--keep' in argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'public', 'assets', '3d', 'web')
WORK = os.path.join(ROOT, 'blender', 'work')

TIERS = {
    #           strap collapse  slab dissolve  rail collapse  fill shrubs  AO texel (m)  AO max px  AO samples
    'desktop': dict(ribbon=0.33, slab=0.5, rail=0.5, fill=True, other=1.0, ao_texel=0.10, ao_max=4096, ao_samples=96),
    'mobile':  dict(ribbon=0.17, slab=0.3, rail=0.3, fill=False, other=0.35, ao_texel=0.20, ao_max=2048, ao_samples=48),
}[TIER]
AO_DIST = 4.0   # metres: contact shadows (under straps, slabs over glass, planters), not whole-building darkening
# lit / see-through materials get no AO
NO_AO = re.compile(r'^(glass_|mullion|lobby_mullion|medallion|podium_screen|dark_fin|lobby_glass|interior|edge_light|deck_light|lobby_band_lit|terrace_downlight|terrace_glass_lit|rg_lamp|rg_fire|rg_pool_water|pool|helipad)')
# objects matched by name on the web side (src/hero3d/materials.ts OBJECT_MATERIALS, lookdev 'ground')
KEEP_NAMES = {'ground', 'helipad_disc', 'roof_deck_planting', 'podium_deck_light', 'roof_pavilion_roof'}

t0 = time.time()
def log(*a): print('[web]', f'{time.time() - t0:6.1f}s', *a, flush=True)

scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
lib = bpy.data.collections.get('roof_garden_lib')
src = [o for o in scene.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render
       and not (lib and lib in o.users_collection)]
if not TIERS['fill']:
    src = [o for o in src if not o.name.startswith('rg_fill_')]
log(TIER, 'source meshes', len(src))

out = bpy.data.collections.new('web_export'); scene.collection.children.link(out)
inst_root = bpy.data.objects.new('garden_instances', None); out.objects.link(inst_root)
shared_cache, objs = {}, []
for o in src:
    garden = o.name.startswith('rg_') or 'roof_garden' in [c.name for c in o.users_collection]
    shared = garden and o.data.users > 1 and not o.modifiers
    if shared:
        me = shared_cache.get(o.data.name)
        if me is None:
            me = shared_cache[o.data.name] = o.data.copy()
    else:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    n = bpy.data.objects.new(o.name, me)   # Blender adds .001 since the source still exists; renamed after
    n['src'] = o.name; n['shared'] = bool(shared)
    out.objects.link(n)
    if shared:
        n.parent = inst_root
    n.matrix_world = o.matrix_world.copy()
    objs.append(n)
for o in src:
    o.hide_render = True   # originals out of the AO bake (coincident copies would self-occlude)
    o.name = o.name + '~src'   # frees the clean names for the exported copies
log('copied', len(objs), 'shared meshes', len(shared_cache))

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def apply_mod(o, **kw):
    m = o.modifiers.new('dec', 'DECIMATE')
    for k, v in kw.items(): setattr(m, k, v)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=m.name)

# --- 2. triangle cuts ---
slab_uv_err = []
for o in objs:
    if o['shared']: continue
    s, before = o['src'], tri_count(o)
    if s == 'ribbon_suit':
        apply_mod(o, decimate_type='COLLAPSE', ratio=TIERS['ribbon'])
    elif re.match(r'slab_\d+$', s):
        # collapse mostly removes vertices along the perimeter (low curvature); the nose profile V levels
        # (V across the profile drives the web LED line shader) are checked below
        levels = np.unique(np.round(np.array([d.uv[1] for d in o.data.uv_layers[0].data]), 3))
        apply_mod(o, decimate_type='COLLAPSE', ratio=TIERS['slab'])
        v = np.array([d.uv[1] for d in o.data.uv_layers[0].data])
        off = np.abs(v[:, None] - levels[None, :]).min(1)
        slab_uv_err.append(float((off > 0.01).mean()))
    elif re.match(r'det_(rail|posts|balustrade)_', s):
        apply_mod(o, decimate_type='COLLAPSE', ratio=TIERS['rail'])
    else:
        continue
    log('cut', s, before, '->', tri_count(o))
if slab_uv_err: log('slab UV V off-level loops: mean', round(np.mean(slab_uv_err), 4), 'max', round(max(slab_uv_err), 4))

# --- 3. first UV everywhere (the web side uses UV0 for tiling maps; AO goes on UV1) ---
for o in objs:
    me = o.data
    if o['shared'] and me.get('uv_done'): continue
    if not me.uv_layers:
        uv = me.uv_layers.new(name='UVMap')
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        co = co @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        p = co[li]   # same cheap projection as materials.ts (glTF x + z, y = Blender x - y, z)
        uv.data.foreach_set('uv', np.stack([(p[:, 0] - p[:, 1]) * 0.25, p[:, 2] * 0.25], 1).ravel())
    else:
        me.uv_layers[0].name = 'UVMap'
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    if o['shared']: me['uv_done'] = True

# --- 4. merge by material (split multi-material meshes first) ---
def split_by_material(o):
    if len(o.material_slots) < 2: return [o]
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [p for p in bpy.context.selected_objects]
    for p in parts:
        p['src'] = o['src']; p['shared'] = False
        used = {poly.material_index for poly in p.data.polygons}
        keep = sorted(used)[0] if used else 0
        mat = p.material_slots[keep].material
        p.data.materials.clear(); p.data.materials.append(mat)
    return parts

inst = [o for o in objs if o['shared']]
merged = []
plain = [o for o in objs if not o['shared']]
flat = []
for o in plain: flat += split_by_material(o)
groups = {}
for o in flat:
    base = re.sub(r'_\d+$', '', o['src'])
    if base in KEEP_NAMES or o['src'] in KEEP_NAMES:
        o.name = o['src']; merged.append(o); continue
    mat = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else 'none'
    key = ('slab' if re.match(r'slab_\d+$', o['src']) else 'web') + '|' + mat
    groups.setdefault(key, []).append(o)
for key, lst in groups.items():
    kind, mat = key.split('|', 1)
    act = lst[0]
    if len(lst) > 1:
        with bpy.context.temp_override(active_object=act, object=act, selected_objects=lst, selected_editable_objects=lst):
            bpy.ops.object.join()
    act.name = 'slab_00' if kind == 'slab' else 'web_' + re.sub(r'\.\d+$', '', mat)
    act['src'] = act.name
    merged.append(act)
# mobile: thin out the other big merged meshes too (slab_00 keeps its own cut: its UVs drive the LED shader)
if TIERS['other'] < 1:
    for o in merged:
        if o.name != 'slab_00' and o.name != 'web_bronze' and tri_count(o) > 4000:
            b = tri_count(o); apply_mod(o, decimate_type='COLLAPSE', ratio=TIERS['other']); log('cut', o.name, b, '->', tri_count(o))
log('merged into', len(merged), 'meshes;', 'instances', len(inst))

# --- 5. AO bake ---
def ensure_gltf_group():
    g = bpy.data.node_groups.get('glTF Material Output')
    if g: return g
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return g

def pow2(x, lo, hi):
    return int(min(hi, max(lo, 2 ** round(math.log2(max(x, 1))))))

if DO_AO:
    scene.render.engine = 'CYCLES'
    try:
        scene.cycles.device = 'GPU'
        bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'METAL'
        bpy.context.preferences.addons['cycles'].preferences.get_devices()
        for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = True
    except Exception as e:
        log('GPU setup failed, CPU bake', e)
    scene.cycles.samples = TIERS['ao_samples']
    scene.world.light_settings.distance = AO_DIST
    grp = ensure_gltf_group()
    os.makedirs(os.path.join(WORK, 'web_ao'), exist_ok=True)
    # glass, interiors and light strips don't block skylight: out of the bake as occluders
    see_through = [o for o in merged if o.material_slots and o.material_slots[0].material and NO_AO.match(o.material_slots[0].material.name)]
    for o in see_through: o.hide_render = True
    for o in merged:
        mat = o.material_slots[0].material if o.material_slots else None
        if not mat or NO_AO.match(mat.name) or not mat.use_nodes: continue
        area = sum(p.area for p in o.data.polygons) * np.linalg.det(np.array(o.matrix_world)[:3, :3]) ** (2 / 3)
        if area < 4: continue
        size = pow2(math.sqrt(area / 0.6) / TIERS['ao_texel'], 256, TIERS['ao_max'] // (4 if re.match(r'^(asphalt|pavement)', mat.name) else 1))
        me = o.data
        uv = me.uv_layers.new(name='AO'); me.uv_layers.active = uv
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
            bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True)
            bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new('AO_' + o.name, size, size, alpha=False, float_buffer=False)
        img.generated_color = (1, 1, 1, 1)
        m2 = mat.copy(); o.material_slots[0].material = m2
        nt = m2.node_tree
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; tn.interpolation = 'Linear'
        un = nt.nodes.new('ShaderNodeUVMap'); un.uv_map = 'AO'
        nt.links.new(un.outputs['UV'], tn.inputs['Vector'])
        for n in nt.nodes: n.select = False
        tn.select = True; nt.nodes.active = tn
        bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND', use_clear=True)
        # soften sampling noise inside islands, then write out
        px = np.array(img.pixels[:], np.float32).reshape(size, size, 4)
        a = px[..., 0]
        k = np.array([1, 4, 6, 4, 1], np.float32); k /= k.sum()
        b = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, a)
        b = np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, b)
        inside = a > 1e-3   # baked texels (the rest of the atlas is cleared to black)
        a = np.clip(b, 0, 1)
        px[..., 0] = px[..., 1] = px[..., 2] = a; px[..., 3] = 1
        img.pixels[:] = px.ravel()
        img.filepath_raw = os.path.join(WORK, 'web_ao', f'{TIER}_{o.name}.png'); img.file_format = 'PNG'; img.save()
        gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = grp
        nt.links.new(tn.outputs['Color'], gn.inputs['Occlusion'])
        log('AO', o.name, f'{size}px', f'{area:.0f} m2', 'mean', round(float(a[inside].mean()), 3), 'coverage', round(float(inside.mean()), 2))

if DO_AO:
    for o in see_through: o.hide_render = False

# --- 6. export ---
for o in inst: o.name = o['src']   # shared garden copies keep their source names
bpy.ops.object.select_all(action='DESELECT')
sel = merged + inst + [inst_root]
for o in sel: o.select_set(True)
os.makedirs(OUT_DIR, exist_ok=True)
path = os.path.join(OUT_DIR, f'tower_{TIER}.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False,
                          export_gpu_instances=True, export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=7, export_draco_position_quantization=15,
                          export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
                          export_image_format='WEBP', export_image_quality=80, export_cameras=False,
                          export_lights=False, export_extras=False, export_vertex_color='NONE',
                          export_attributes=False, export_yup=True)
tris = sum(tri_count(o) for o in merged)
inst_tris = sum(tri_count(o) for o in inst)
log('EXPORT', path, f'{os.path.getsize(path) / 1e6:.2f} MB', 'merged tris', tris, 'instanced tris', inst_tris,
    'meshes', len(merged), 'instances', len(inst), 'unique inst meshes', len(shared_cache))
if KEEP:
    for o in src: o.hide_render = False; o.name = o.name.replace('~src', '')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f'web_{TIER}.blend'), copy=True)
    log('kept', os.path.join(WORK, f'web_{TIER}.blend'))
