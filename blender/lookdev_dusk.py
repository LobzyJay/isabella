"""Warm dusk lighting + final material pass for the Isabella tower (target: docs/refs/hero/hero_dusk.webp).

Run:  Blender -b blender/work/full_cast.blend --python blender/lookdev_dusk.py   (saves in place; rerunnable)
Lights it adds live in the `lookdev_lights` collection and are rebuilt each run. Material changes are absolute
values (not increments), so running twice gives the same result.
"""
import bpy, math
from mathutils import Vector

sc = bpy.context.scene
P = lambda m: m.node_tree.nodes.get('Principled BSDF') if m and m.use_nodes else None

def setp(name, **kw):
    m = bpy.data.materials.get(name); b = P(m)
    if not b: return
    for k, v in kw.items():
        sock = {'col': 'Base Color', 'rough': 'Roughness', 'metal': 'Metallic', 'emit': 'Emission Color',
                'estr': 'Emission Strength', 'alpha': 'Alpha', 'trans': 'Transmission Weight', 'coat': 'Coat Weight'}[k]
        b.inputs[sock].default_value = (*v, 1) if isinstance(v, tuple) else v

# ---------------------------------------------------------------- 1. one material per look: fold transplant duplicates (.001) into their originals
merged = []
for m in list(bpy.data.materials):
    base = m.name.rsplit('.', 1)[0] if m.name[-4:-3] == '.' and m.name[-3:].isdigit() else None
    if base and base in bpy.data.materials and P(m) and P(bpy.data.materials[base]):
        m.user_remap(bpy.data.materials[base]); merged.append(m.name)
for n in merged:
    if bpy.data.materials.get(n) and bpy.data.materials[n].users == 0: bpy.data.materials.remove(bpy.data.materials[n])

# ---------------------------------------------------------------- 2. materials
setp('roof_deck', col=(0.70, 0.57, 0.43), rough=0.42)                 # warm stone deck (hero), was pale grey
setp('roof_planter_stone', col=(0.74, 0.64, 0.52), rough=0.5)
setp('rg_stone_coping', col=(0.80, 0.70, 0.57), rough=0.35)
setp('slab_white', col=(0.84, 0.80, 0.74), rough=0.32)                # warm white bands
setp('glass_balustrade', col=(0.55, 0.62, 0.66), rough=0.04, alpha=0.28)
gb = bpy.data.materials.get('glass_balustrade')
if gb:
    for a, v in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED'), ('use_backface_culling', False)):
        if hasattr(gb, a):
            try: setattr(gb, a, v)
            except Exception: pass
setp('glass_navy', col=(0.012, 0.025, 0.05), rough=0.06, metal=0.55, emit=(1.0, 0.66, 0.36), estr=0.04)   # hint of warm interiors behind
setp('interior', emit=(1.0, 0.68, 0.38), estr=0.45)                   # lit apartments read through the bands
setp('terrace_glass_lit', estr=1.6); setp('lobby_glass', estr=0.7); setp('lobby_band_lit', estr=0.7)
setp('podium_screen', estr=0.45); setp('terrace_soffit', estr=2.2); setp('deck_light', estr=8.0)
setp('bronze', col=(0.80, 0.55, 0.32), rough=0.22, metal=1.0)
setp('rg_pool_water', col=(0.02, 0.40, 0.50), rough=0.03, emit=(0.10, 0.78, 0.88), estr=1.6)
setp('pool', emit=(0.10, 0.78, 0.88), estr=1.6)
setp('rg_lamp', estr=30.0); setp('rg_fire', estr=60.0)
setp('rg_groundcover', col=(0.05, 0.17, 0.04), rough=0.9)
# glTF props come in 40 % metallic with glossy leaves: plants are dielectric and matte
for m in bpy.data.materials:
    if any(k in m.name for k in ('Leaves', 'Flowers', 'PalmTree', 'leafs', 'woodBark', 'Bush')):
        setp(m.name, metal=0.0, rough=0.85)

# ---------------------------------------------------------------- 3. sky + sun: blue hour, sun just under the horizon glow
w = sc.world; bg = w.node_tree.nodes.get('Background')
if bg: bg.inputs['Strength'].default_value = 0.55
sun = bpy.data.objects.get('sun')
if sun:
    sun.data.energy = 1.1; sun.data.color = (1.0, 0.55, 0.30); sun.rotation_euler = (math.radians(82), 0, math.radians(215))
    sun.data.angle = math.radians(3.0)

# ---------------------------------------------------------------- 4. warm garden + crown lights (hero: lit palms, pergolas, fire, pools)
coll = bpy.data.collections.get('lookdev_lights')
if coll:
    for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
else:
    coll = bpy.data.collections.new('lookdev_lights'); sc.collection.children.link(coll)

def light(name, kind, loc, energy, color=(1.0, 0.70, 0.42), radius=0.2, rot=None, size=None):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if hasattr(d, 'shadow_soft_size'): d.shadow_soft_size = radius
    if size and kind == 'AREA': d.size = size
    o = bpy.data.objects.new(name, d); o.location = loc
    if rot: o.rotation_euler = rot
    coll.objects.link(o); return o

def center(o):
    return o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)

g = bpy.data.collections.get('roof_garden'); n = 0
if g:
    for o in g.objects:
        nm = o.name
        if nm.startswith('rg_palm_'):                      # uplight at each palm foot
            c = center(o); z = min((o.matrix_world @ Vector(b)).z for b in o.bound_box)
            light(f'up_{nm}', 'SPOT', (c.x + 0.6, c.y + 0.6, z + 0.3), 260, rot=(math.radians(-12), math.radians(12), 0), radius=0.1).data.spot_size = math.radians(70); n += 1
        elif nm in ('rg_pool_water', 'rg_jacuzzi_water'):
            c = center(o); light(f'glow_{nm}', 'AREA', (c.x, c.y, c.z - 0.25), 220 if 'pool' in nm else 90,
                                 color=(0.35, 0.85, 1.0), size=4.0 if 'pool' in nm else 2.2, rot=(math.pi, 0, 0)); n += 1
        elif nm == 'rg_fire_glow':
            c = center(o); light('fire_pit', 'POINT', (c.x, c.y, c.z + 0.5), 420, color=(1.0, 0.48, 0.18), radius=0.4); n += 1
        elif nm in ('rg_daybed_A', 'rg_sail'):
            c = center(o); light(f'canopy_{nm}', 'POINT', (c.x, c.y, c.z + (1.9 if 'daybed' in nm else -0.6)), 240, radius=0.5); n += 1
        elif nm.startswith('rg_light_') and nm.endswith('_lens'):
            c = center(o); light(f'path_{nm}', 'POINT', (c.x, c.y, c.z + 0.05), 18, radius=0.05); n += 1
    pb = [o for o in g.objects if o.name.startswith('rg_pergola_B_beam')]
    if pb:
        c = sum((center(o) for o in pb), Vector()) / len(pb); light('canopy_pergola_B', 'POINT', (c.x, c.y, c.z - 0.6), 240, radius=0.5); n += 1
# a soft warm wash from the helipad drum lounge onto the deck
drum = bpy.data.objects.get('crown_drum_glass')
if drum:
    c = center(drum); light('drum_lounge', 'POINT', (c.x + 6, c.y + 8, c.z - 1.0), 2500, radius=3.0); n += 1

# ---------------------------------------------------------------- 5. render settings
sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = 0.35
e = sc.eevee
for a, v in (('use_raytracing', True), ('use_shadows', True), ('use_fast_gi', True)):
    if hasattr(e, a): setattr(e, a, v)

print('LOOKDEV merged', len(merged), merged[:12], 'lights', n)
bpy.ops.wm.save_mainfile()
