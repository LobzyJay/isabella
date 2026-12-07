"""Crown roof garden (plan: docs/roof-garden-plan.md, layout: docs/cast/roof_garden_layout_v0.jpg).

Run:  Blender -b blender/work/full_cast.blend --python blender/roof_garden.py   (saves in place)
Rerunnable: everything lives in the `roof_garden` collection (+ hidden `roof_garden_lib` for the shared
prop meshes), which is rebuilt each run. The touch-up's 5 simple palms are hidden, not deleted.
Props come from public/assets/3d/props; meshopt-compressed ones are decoded copies in blender/props
(node blender/props/demeshopt.mjs <in.glb> <out.glb>). No dining set (p.7 alternative) by design.
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROPS = os.path.join(ROOT, 'public', 'assets', '3d', 'props')
DEC = os.path.join(ROOT, 'blender', 'props')

# ---------------------------------------------------------------- collections
def fresh(name, hide=False):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    c.hide_render = hide; c.hide_viewport = hide
    return c
GARDEN = fresh('roof_garden'); LIB = fresh('roof_garden_lib', hide=True)
for m in [m for m in bpy.data.meshes if m.users == 0]: bpy.data.meshes.remove(m)

# ---------------------------------------------------------------- deck height (sloped roof)
DECK = bpy.data.objects['roof_deck']; DINV = DECK.matrix_world.inverted()
OFF_DECK = []
def deck_z(x, y):
    d = (DINV.to_3x3() @ Vector((0, 0, -1))).normalized()
    for k in range(12):                       # near the curved edge: step in toward the roof's spine
        xx = x - math.copysign(min(abs(x), 0.3 * k), x)
        ok, loc, *_ = DECK.ray_cast(DINV @ Vector((xx, y, 300)), d)
        if ok:
            if k: OFF_DECK.append((round(x, 1), round(y, 1), round(0.3 * k, 1)))
            return (DECK.matrix_world @ loc).z
    raise RuntimeError('no deck under (%.1f, %.1f)' % (x, y))

# ---------------------------------------------------------------- clearance from the crown loop + straps
LOOP = np.load(os.path.join(ROOT, 'blender', 'work', 'loop_rings.npy')).mean(1)
LOOP_D = np.vstack([a + (b - a) * t for a, b in zip(LOOP, np.roll(LOOP, -1, 0)) for t in np.linspace(0, 1, 8, endpoint=False)])
CLEAR = []
def inner_x(y, side, margin):
    """x just inside the loop arm on `side` (-1 west / +1 east) at height y, `margin` m clear of the 3.1 m band."""
    sel = LOOP_D[(np.abs(LOOP_D[:, 1] - y) < 0.6) & (np.sign(LOOP_D[:, 0] - 0.0) == side)]
    edge = sel[:, 0].max() if side < 0 else sel[:, 0].min()
    return float(edge - side * (1.55 + margin))
def check(name, x, y, r):
    d = float(np.min(np.hypot(LOOP_D[:, 0] - x, LOOP_D[:, 1] - y))) - 1.55 - r
    CLEAR.append((round(d, 2), name))

# ---------------------------------------------------------------- materials
def mat(name, col, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return m
M = dict(
    white=mat('rg_white_frame', (0.86, 0.84, 0.80), 0.45),
    fabric=mat('rg_fabric', (0.93, 0.90, 0.84), 0.8),
    stone=mat('rg_stone_coping', (0.78, 0.70, 0.60), 0.35),
    water=mat('rg_pool_water', (0.02, 0.38, 0.48), 0.04, emit=(0.10, 0.75, 0.85), estr=0.6),
    lawn=mat('rg_lawn', (0.10, 0.32, 0.07), 0.9),
    soil=mat('rg_bed_soil', (0.10, 0.07, 0.05), 0.95),
    timber=mat('rg_timber', (0.42, 0.26, 0.15), 0.55),
    bronze=bpy.data.materials.get('bronze') or mat('bronze', (0.80, 0.55, 0.32), 0.22, 1.0),
    lamp=mat('rg_lamp', (1.0, 0.8, 0.55), 0.4, emit=(1.0, 0.72, 0.42), estr=12.0),
    fire=mat('rg_fire', (1.0, 0.5, 0.15), 0.5, emit=(1.0, 0.45, 0.10), estr=25.0),
)

def link(ob, coll=None):
    (coll or GARDEN).objects.link(ob); return ob

def mesh_obj(name, verts, faces, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))

def box(name, c, size, m, rz=0.0):
    sx, sy, sz = (s / 2 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, m); ob.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z'); return ob

def prism(name, ring, z0, z1, m, cap_top=True, cap_bot=False, smooth=False):
    """Vertical extrusion of a closed 2D ring (list of (x, y)) from z0 to z1 (scalars)."""
    n = len(ring); v = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if cap_top: f.append(tuple(range(n, 2 * n)))
    if cap_bot: f.append(tuple(reversed(range(n))))
    return mesh_obj(name, v, f, m, smooth)

def annulus(name, outer, inner, z, m):
    n = len(outer); v = [(x, y, z) for x, y in outer] + [(x, y, z) for x, y in inner]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_obj(name, v, f, m)

def ring_xy(cx, cy, rx, ry, n=48, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n; x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + c * x - s * y, cy + s * x + c * y))
    return out

def footprint_z(ring, pad=0.0):
    zs = [deck_z(x, y) for x, y in ring]; return min(zs), max(zs)

# ---------------------------------------------------------------- library props (shared meshes)
LIBRARY = {}
def load(key, path, names=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        LIB.objects.link(o)
    for o in new:
        if o.type == 'MESH' and (names is None or o.name.split('.')[0] in names or o.name in names):
            LIBRARY[(key, o.name.split('.')[0])] = o
    return new

def place(key, part, x, y, h=None, scale=1.0, rz=0.0, name=None, z=None):
    """Instance a library mesh standing on the deck at (x, y); h = target height (m) or scale factor."""
    src = LIBRARY[(key, part)]; me = src.data
    L = src.matrix_world.to_3x3().to_4x4()          # keep the import's rotation (glTF Y-up) and scale, drop its offset
    co = np.array([(L @ v.co)[:] for v in me.vertices]); lo, hi = co.min(0), co.max(0)
    s = (h / (hi[2] - lo[2])) if h else scale
    base = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    R = Matrix.Rotation(rz, 4, 'Z'); zz = deck_z(x, y) if z is None else z
    ob = bpy.data.objects.new(name or f'rg_{part}', me)
    ob.matrix_world = Matrix.Translation((x, y, zz)) @ R @ Matrix.Scale(s, 4) @ Matrix.Translation(-base) @ L
    link(ob); restyle(ob)
    return ob

# props keep their own textures (palms, bushes, fire pit); furniture is re-dressed in the garden palette
RESTYLE = {'carpet': 'fabric', 'carpetBlue': 'fabric', 'wood': 'timber', 'metal': 'bronze', 'mat22': 'white', 'mat11': 'fabric'}
def restyle(ob):
    for i, m in enumerate(ob.data.materials):
        k = m and RESTYLE.get(m.name.split('.')[0])
        if k:
            ob.material_slots[i].link = 'OBJECT'; ob.material_slots[i].material = M[k]

load('palm', os.path.join(DEC, 'palm_trees_5var.glb'))
load('chaise', os.path.join(DEC, 'lounger_chaise.glb'))
load('hedge', os.path.join(DEC, 'hedge.glb'))
load('bflow', os.path.join(DEC, 'bush_flowers.glb'))
load('bush3', os.path.join(DEC, 'bushes_3var.glb'))
load('bush', os.path.join(DEC, 'bush.glb'))
K = os.path.join(PROPS, 'furniture', 'kenney_lounge')
for k in ('loungeSofa', 'loungeSofaCorner', 'tableCoffee'): load(k, os.path.join(K, k + '.glb'))
load('firepit', os.path.join(PROPS, 'furniture', 'stone_fire_pit', 'stone_fire_pit_1k.gltf'))

def lib_group(key):
    return [o for (k, _), o in LIBRARY.items() if k == key]

def place_group(key, x, y, length=None, rz=0.0, name=None):
    """Place a multi-part library prop (all its meshes keep their relative layout), scaled to `length` (m, longest xy side)."""
    parts = lib_group(key)
    W = [o.matrix_world for o in parts]
    co = np.vstack([np.array([(Wm @ v.co)[:] for v in o.data.vertices]) for o, Wm in zip(parts, W)])
    lo, hi = co.min(0), co.max(0); s = (length / max(hi[0] - lo[0], hi[1] - lo[1])) if length else 1.0
    base = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    T = Matrix.Translation((x, y, deck_z(x, y))) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-base)
    out = []
    for o, Wm in zip(parts, W):
        ob = bpy.data.objects.new(name or f'rg_{key}', o.data); ob.matrix_world = T @ Wm; out.append(link(ob)); restyle(ob)
    return out

# ---------------------------------------------------------------- 1. palms: 11 (5 touch-up planter spots swapped + 6 new)
PALM_PARTS = ['PalmTree_1', 'PalmTree_2', 'PalmTree_4', 'PalmTree_3', 'PalmTree_1', 'PalmTree_2']
kept = []
for o in bpy.data.objects:
    if o.name.startswith('roof_palm_'):
        o.hide_render = True; o.hide_viewport = True
        soil = bpy.data.objects.get(o.name.replace('roof_palm_', 'crown_planter_soil_'))
        c = (soil or o).matrix_world @ (sum((Vector(b) for b in (soil or o).bound_box), Vector()) / 8)
        kept.append((o.name, c.x, c.y, (soil.matrix_world @ Vector(soil.bound_box[0])).z if soil else None))
NEW_PALMS = [(15.3, -6.0), (15.5, 0.0), (15.0, 6.0), (inner_x(-4.0, -1, 1.0), -4.0), (inner_x(3.0, -1, 1.0), 3.0), (6.5, -11.0)]
heights = [6.4, 5.6, 6.8, 5.2, 6.0, 4.6, 6.2, 5.8, 6.6, 5.4, 4.8]
spots = [(n, x, y, z) for n, x, y, z in kept] + [(f'new_{i}', x, y, None) for i, (x, y) in enumerate(NEW_PALMS)]
for i, (n, x, y, z) in enumerate(spots):
    place('palm', PALM_PARTS[i % len(PALM_PARTS)], x, y, h=heights[i], rz=1.3 * i, name=f'rg_palm_{i:02d}', z=z)
    check(f'palm {n}', x, y, 0.4)

# ---------------------------------------------------------------- 2. two-lobe pool (level, on a stone plinth on the sloped deck)
def two_lobe(cx, cy, n=72):
    lobes = [(-2.2, 0.4, 2.6, 2.0), (2.0, -0.3, 2.9, 2.3)]          # (dx, dy, rx, ry) in pool frame
    rot = math.radians(20); c, s = math.cos(rot), math.sin(rot)
    f = lambda px, py: min(((px - dx) / rx) ** 2 + ((py - dy) / ry) ** 2 for dx, dy, rx, ry in lobes) - 1
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n; d = (math.cos(t), math.sin(t)); lo_, hi_ = 0.0, 8.0
        for _ in range(40):
            mid = (lo_ + hi_) / 2
            if f(d[0] * mid, d[1] * mid) < 0: lo_ = mid
            else: hi_ = mid
        px, py = d[0] * lo_, d[1] * lo_; pts.append((cx + c * px - s * py, cy + s * px + c * py))
    return pts
def offset(ring, d):
    n = len(ring); out = []
    for i in range(n):
        a, b = Vector(ring[i - 1]), Vector(ring[(i + 1) % n]); t = (b - a).normalized(); nn = Vector((t.y, -t.x))
        out.append((ring[i][0] + nn.x * d, ring[i][1] + nn.y * d))
    return out
PX, PY = -1.5, 3.0
water = two_lobe(PX, PY); coping = offset(water, 0.45)
zlo, zhi = footprint_z(coping); top = zhi + 0.35
prism('rg_pool_plinth', coping, zlo - 0.05, top - 0.02, M['stone'], cap_top=False)
annulus('rg_pool_coping', coping, water, top, M['stone'])
prism('rg_pool_wall', water, top - 0.9, top, M['water'], cap_top=False)
mesh_obj('rg_pool_water', [(x, y, top - 0.08) for x, y in water], [tuple(range(len(water)))], M['water'])
for x, y in water[::12]: check('pool', x, y, 0.45)

# ---------------------------------------------------------------- 3. round jacuzzi
JX, JY = 3.5, -9.0
jw = ring_xy(JX, JY, 1.45, 1.45, 40); jc = ring_xy(JX, JY, 1.85, 1.85, 40)
zlo, zhi = footprint_z(jc); top = zhi + 0.5
prism('rg_jacuzzi_rim', jc, zlo - 0.05, top - 0.02, M['stone'], cap_top=False)
annulus('rg_jacuzzi_coping', jc, jw, top, M['stone'])
mesh_obj('rg_jacuzzi_water', [(x, y, top - 0.1) for x, y in jw], [tuple(range(len(jw)))], M['water'])
check('jacuzzi', JX, JY, 1.85)

# ---------------------------------------------------------------- 4. fire pit with ring seating (gap facing the pool)
FX, FY = -4.0, -9.0
place('firepit', 'stone_fire_pit', FX, FY, scale=1.35, name='rg_firepit')
zf = deck_z(FX, FY)
box('rg_fire_glow', Vector((FX, FY, zf + 0.42)), (0.7, 0.7, 0.12), M['fire'])
seg = []
a0, a1 = math.radians(115), math.radians(115 + 300)
for k in range(41):
    t = a0 + (a1 - a0) * k / 40; seg.append((FX + 2.5 * math.cos(t), FY + 2.5 * math.sin(t)))
inner = [(FX + 1.85 * (x - FX) / 2.5, FY + 1.85 * (y - FY) / 2.5) for x, y in seg]
ring = seg + inner[::-1]
zlo, zhi = footprint_z(ring)
prism('rg_fire_bench', ring, zlo - 0.05, zhi + 0.42, M['fabric'])
check('fire pit', FX, FY, 2.5)

# ---------------------------------------------------------------- 5. flower lawn island
LX, LY = -3.5, 12.0
lawn = ring_xy(LX, LY, 3.0, 1.75, 48)
zlo, zhi = footprint_z(lawn)
prism('rg_lawn', lawn, zlo - 0.05, zhi + 0.12, M['lawn'])
annulus('rg_lawn_edge', offset(lawn, 0.12), lawn, zhi + 0.12, M['stone'])
prism('rg_lawn_edge_side', offset(lawn, 0.12), zlo - 0.05, zhi + 0.12, M['stone'], cap_top=False)
for i, (dx, dy) in enumerate([(-1.0, 0.2), (0.0, -0.3), (1.0, 0.25), (-0.4, 0.55), (0.5, -0.6)]):
    place('bflow', 'Bush_Common_Flowers', LX + dx, LY + dy, h=0.7 + 0.1 * (i % 2), rz=i, name=f'rg_lawn_flowers_{i}', z=zhi + 0.12)
check('lawn', LX, LY, 3.0)

# ---------------------------------------------------------------- 6. pergolas (white frame, slatted roof)
def pergola(tag, cx, cy, w, d, rz, h=2.8):
    R = Matrix.Rotation(rz, 3, 'Z'); pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = Vector((cx, cy, 0)) + R @ Vector((sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0)); pts.append(p)
    zs = [deck_z(p.x, p.y) for p in pts]; zt = max(zs) + h
    for i, (p, z) in enumerate(zip(pts, zs)):
        box(f'rg_{tag}_post_{i}', Vector((p.x, p.y, (z + zt) / 2)), (0.16, 0.16, zt - z), M['white'], rz)
    for sy in (-1, 1):
        p = Vector((cx, cy, 0)) + R @ Vector((0, sy * (d / 2 - 0.1), 0))
        box(f'rg_{tag}_beam_{sy}', Vector((p.x, p.y, zt + 0.1)), (w + 0.3, 0.18, 0.22), M['white'], rz)
    n = int(w / 0.35)
    for i in range(n + 1):
        p = Vector((cx, cy, 0)) + R @ Vector((-w / 2 + i * w / n, 0, 0))
        box(f'rg_{tag}_slat_{i:02d}', Vector((p.x, p.y, zt + 0.27)), (0.07, d + 0.3, 0.12), M['white'], rz)
    for sx in (-1, 1):
        p = Vector((cx, cy, 0)) + R @ Vector((sx * (w / 2 + 0.05), 0, 0))
        box(f'rg_{tag}_curtain_{sx}', Vector((p.x, p.y, (max(zs) + zt) / 2 + 0.05)), (0.03, d - 0.4, zt - max(zs) - 0.2), M['fabric'], rz)
    check(tag, cx, cy, math.hypot(w, d) / 2)
    return zt

AX, AY, AR = -7.4, -6.0, math.radians(-10)
pergola('pergola_A', AX, AY, 4.4, 4.0, AR)
zA = deck_z(AX, AY)
box('rg_daybed_A', Vector((AX, AY, zA + 0.25)), (2.4, 2.2, 0.5), M['fabric'], AR)
box('rg_daybed_A_base', Vector((AX, AY, zA + 0.08)), (2.6, 2.4, 0.16), M['timber'], AR)
for i, dx in enumerate((-0.6, 0.0, 0.6)):
    p = Vector((AX, AY, 0)) + Matrix.Rotation(AR, 3, 'Z') @ Vector((dx, 0.85, 0))
    box(f'rg_daybed_A_pillow_{i}', Vector((p.x, p.y, zA + 0.62)), (0.5, 0.18, 0.35), M['fabric'], AR)

BX, BY, BR = 2.8, -3.0, math.radians(80)
pergola('pergola_B', BX, BY, 4.2, 3.4, BR)
for i, d in enumerate((-1.15, 0.0, 1.15)):
    p = Vector((BX, BY, 0)) + Matrix.Rotation(BR, 3, 'Z') @ Vector((d, 0, 0))
    place_group('chaise', p.x, p.y, length=2.0, rz=BR + math.pi / 2, name=f'rg_chaise_B{i}')

# ---------------------------------------------------------------- 7. sail-canopy lounge (east strip)
SX, SY = 12.2, 2.0
anchors = [(SX - 2.9, SY - 2.2, 2.6), (SX + 2.7, SY - 1.6, 3.4), (SX + 0.2, SY + 2.6, 3.0)]
zs = [deck_z(x, y) for x, y, _ in anchors]
for i, ((x, y, h), z) in enumerate(zip(anchors, zs)):
    box(f'rg_sail_mast_{i}', Vector((x, y, z + (h + 0.3) / 2)), (0.12, 0.12, h + 0.3), M['white'])
A = [Vector((x, y, z + h)) for (x, y, h), z in zip(anchors, zs)]
n = 12; verts = []; faces = []; idx = {}
cen = (A[0] + A[1] + A[2]) / 3
for i in range(n + 1):
    for j in range(n + 1 - i):
        k = n - i - j; u, v, w = i / n, j / n, k / n
        p = A[0] * u + A[1] * v + A[2] * w
        sag = 0.55 * (27 * u * v * w)               # hyperbolic-ish dip in the middle
        idx[(i, j)] = len(verts); verts.append((p.x, p.y, p.z - sag))
for i in range(n):
    for j in range(n - i):
        faces.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
        if j < n - i - 1: faces.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
sail = mesh_obj('rg_sail', verts, faces, M['fabric'], smooth=True)
sail.data.materials[0].use_backface_culling = False
for i, (dx, dy, r) in enumerate([(-1.0, -0.2, math.pi / 2), (1.2, 0.3, -math.pi / 2)]):
    place('loungeSofa', 'loungeSofa(Clone)', SX + dx, SY + dy, scale=2.1, rz=r, name=f'rg_sail_sofa_{i}')
place('tableCoffee', 'tableCoffee(Clone)', SX + 0.1, SY + 0.05, scale=1.8, rz=math.pi / 2, name='rg_sail_table')
check('sail lounge', SX, SY, 3.0)

# ---------------------------------------------------------------- 8. planting: ground-cover beds hugging the loop + edges, shrubs in them
def clearance(x, y):
    return float(np.min(np.hypot(LOOP_D[:, 0] - x, LOOP_D[:, 1] - y))) - 1.55
def nudge(x, y, need):
    """Push a point straight away from the loop band until it is `need` m clear (and still on the deck)."""
    for _ in range(40):
        if clearance(x, y) >= need: break
        j = int(np.argmin(np.hypot(LOOP_D[:, 0] - x, LOOP_D[:, 1] - y))); v = np.array([x, y]) - LOOP_D[j, :2]
        v /= np.linalg.norm(v) + 1e-9; x, y = x + 0.2 * v[0], y + 0.2 * v[1]
    return float(x), float(y)

GROUND = mat('rg_groundcover', (0.06, 0.20, 0.05), 0.9)
BEDS = []   # (tag, ring, top z) of every planting bed, filled with shrubs at the end
def strip(tag, side, y0, y1, m0, m1, gaps=()):
    """Bed following the inside of one loop arm, from m0 to m1 metres clear of the band."""
    ys = [y for y in np.arange(y0, y1 + 1e-6, 0.8) if not any(g0 <= y <= g1 for g0, g1 in gaps)]
    runs, cur = [], []
    for y in ys:
        if cur and y - cur[-1] > 0.81: runs.append(cur); cur = []
        cur.append(y)
    if cur: runs.append(cur)
    for r, run in enumerate(runs):
        if len(run) < 2: continue
        a = [(inner_x(y, side, m0), y) for y in run]; b = [(inner_x(y, side, m1), y) for y in run]
        ring = a + b[::-1]; zlo, zhi = footprint_z(ring)
        prism(f'rg_bed_{tag}_{r}', ring, zlo - 0.05, zhi + 0.25, GROUND); BEDS.append((f'{tag}_{r}', ring, zhi + 0.25))
        prism(f'rg_bed_{tag}_{r}_kerb', ring, zlo - 0.05, zhi + 0.22, M['stone'], cap_top=False)
strip('west', -1, -12.0, 14.0, 0.15, 1.9, gaps=((-8.2, -3.8),))       # gap at pergola A
strip('east', +1, -5.5, 12.0, 0.15, 1.5, gaps=((-5.5, -0.6),))        # gap at pergola B

def edge_bed(tag, pts, kerb=False):
    pts = [nudge(x, y, 0.3) for x, y in pts]
    zlo, zhi = footprint_z(pts)
    prism(f'rg_bed_{tag}', pts, zlo - 0.05, zhi + 0.25, GROUND); BEDS.append((tag, pts, zhi + 0.25))
    if kerb: prism(f'rg_bed_{tag}_kerb', offset(pts, 0.08), zlo - 0.05, zhi + 0.22, M['stone'], cap_top=False)
def sector(cx, cy, r0, r1, a0, a1, n=20):
    """Curved bed: annular sector round (cx, cy), radii r0..r1, angles a0..a1 (deg)."""
    A = np.radians(np.linspace(a0, a1, n))
    return [(cx + r1 * math.cos(t), cy + r1 * math.sin(t)) for t in A] + [(cx + r0 * math.cos(t), cy + r0 * math.sin(t)) for t in A[::-1]]
def band(ring, d0, d1, i0, i1):
    """Bed following part of a closed outline (e.g. the pool), d0..d1 m outside it, outline points i0..i1."""
    a, b = offset(ring, d0), offset(ring, d1); n = len(ring); idx = [(i0 + k) % n for k in range((i1 - i0) % n + 1)]
    return [b[i] for i in idx] + [a[i] for i in idx[::-1]]
edge_bed('east_s', [(12.0, -12.5), (16.4, -9.5), (16.6, -4.0), (14.0, -3.6), (12.6, -8.0)])
edge_bed('east_n', [(13.0, 6.2), (16.4, 6.0), (16.0, 12.5), (13.2, 14.6), (12.0, 10.5)])

# hero-style beds framing every feature (denser planting, v2)
edge_bed('pool_n', band(water, 0.75, 2.3, 8, 34), kerb=True)          # north-west of the pool
edge_bed('pool_s', band(water, 0.75, 1.7, 44, 66), kerb=True)          # south-east, short of pergola B
edge_bed('jacuzzi', sector(JX, JY, 2.15, 3.1, -40, 150), kerb=True)
edge_bed('firepit', sector(FX, FY, 2.85, 3.9, 165, 245), kerb=True)
edge_bed('lawn', band(lawn, 0.25, 1.3, 30, 66), kerb=True)            # wraps the lawn's north side
edge_bed('drum_w', [(-11.2, -14.0), (-7.2, -14.2), (-7.4, -12.6), (-11.0, -12.2)], kerb=True)
edge_bed('pergolaA', [(-9.8, -9.0), (-5.6, -9.6), (-5.6, -8.7), (-9.6, -8.1)], kerb=True)

beds = []
for i, y in enumerate(np.arange(-12.0, 14.0, 1.5)):
    if -8.2 <= y <= -3.8 or any(abs(y - py) < 1.0 for py in (-4.0, 3.0)): continue
    beds.append(('hedge' if i % 3 else 'bflow', 'Bush_2x2' if i % 3 else 'Bush_Common_Flowers', inner_x(y, -1, 1.0), y, 0.9 + 0.25 * (i % 2)))
for i, y in enumerate(np.arange(-0.2, 12.0, 1.6)):
    beds.append(('bush3', ['Bush', 'Bush_Flowers', 'Plant_1'][i % 3], inner_x(y, +1, 0.8), y, 0.8))
for i, (x, y) in enumerate([(13.4, -10.5), (15.4, -8.0), (15.6, -5.0), (14.8, 7.4), (15.2, 10.6), (13.6, 12.8)]):
    beds.append(('bflow', 'Bush_Common_Flowers', x, y, 0.95))
for i, (x, y) in enumerate([(-6.2, 0.5), (-5.8, 6.2), (2.8, 6.5), (3.6, 1.2), (-0.5, -3.2), (-10.5, 17.5), (10.5, 17.0)]):
    beds.append(('bush', 'Bush_Large', x, y, 0.85))
for i, (k, part, x, y, h) in enumerate(beds):
    x, y = nudge(x, y, 0.5)
    place(k, part, x, y, h=h, rz=0.9 * i, name=f'rg_shrub_{i:02d}')
    check(f'shrub {i}', x, y, 0.5)

# fill every bed: shrubs at ~1 per 1.8 m², low-poly mix, kept 0.9 m from each other and from the shrubs above
rng = np.random.default_rng(7)
def inside(pt, ring):
    x, y = pt; c = False; n = len(ring)
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
MIX = [('bush3', 'Bush', 0.75), ('bush3', 'Plant_1', 0.65), ('bush', 'Bush_Large', 0.7), ('bush3', 'Bush_Flowers', 0.7),
       ('bush3', 'Bush', 0.6), ('bflow', 'Bush_Common_Flowers', 0.85)]
taken = [(o.matrix_world.translation.x, o.matrix_world.translation.y) for o in GARDEN.objects if o.name.startswith(('rg_shrub_', 'rg_palm_'))]
fill = 0
for tag, ring, ztop in BEDS:
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    area = 0.5 * abs(sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(ring))))
    want = max(1, int(area / 1.8)); tries = 0; got = 0
    while got < want and tries < want * 40:
        tries += 1
        p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
        if not inside(p, ring) or any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < 0.81 for q in taken): continue
        k, part, h = MIX[(fill + got) % len(MIX)]
        place(k, part, p[0], p[1], h=h * rng.uniform(0.8, 1.2), rz=rng.uniform(0, 6.28), name=f'rg_fill_{tag}', z=ztop)
        taken.append(p); got += 1
    fill += got
print('GARDEN beds', len(BEDS), 'fill shrubs', fill)

# ---------------------------------------------------------------- 9. warm path lights (14)
lights = [(-10.0, -10.5), (-10.5, -1.0), (-9.5, 8.0), (-6.0, -2.5), (-6.8, 9.5), (-0.5, 9.0), (2.5, 9.5), (5.4, 4.5),
          (0.5, -6.0), (-1.5, -12.5), (9.0, -6.5), (11.0, -3.8), (10.5, 7.8), (11.8, 12.5)]
for i, (x, y) in enumerate(lights):
    x, y = nudge(x, y, 0.4); z = deck_z(x, y)
    box(f'rg_light_{i:02d}', Vector((x, y, z + 0.3)), (0.12, 0.12, 0.6), M['white'])
    box(f'rg_light_{i:02d}_lens', Vector((x, y, z + 0.52)), (0.14, 0.14, 0.1), M['lamp'])
    check(f'light {i}', x, y, 0.1)

# ---------------------------------------------------------------- report
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in GARDEN.objects if o.type == 'MESH')
print('GARDEN objects', len(GARDEN.objects), 'tris', tris)
print('GARDEN counts palms', len([o for o in GARDEN.objects if o.name.startswith('rg_palm_')]),
      'chaises', len({o.name.split('.')[0] for o in GARDEN.objects if o.name.startswith('rg_chaise_')}),
      'shrubs', len(beds), 'lights', len(lights))
print('GARDEN off-deck points (x, y, stepped in m):', OFF_DECK)
print('GARDEN tightest loop clearances (m, negative = overlaps the 3.1 m loop band):', sorted(CLEAR)[:8])
bpy.ops.wm.save_mainfile()
