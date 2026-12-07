"""Isabella tower massing, built procedurally from the facade renders.
Run: Blender -b --python blender/build_tower.py -- <out_dir>
Units: metres. +Y = long axis of the plan; the double-lobed end faces +Y.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp'
os.makedirs(OUT, exist_ok=True)

# ---- proportions (traced from facade p.2 / p.7) ----
FLOORS      = 49          # tower floors above the podium (55 total incl. podium)
FLOOR_H     = 3.5
PODIUM_H    = 26.2        # T-019: 9.8 m double-height ground floor (~39 %, base5/base9) + 4 screen floors + glazed top floor
LOBBY_H     = 8.0         # double-height glazed band between podium and first slab
TILT        = 0.10        # roof slope above the sky terrace (rises towards -Y)
HALF_LONG   = 27.5        # plan half-length (Y)
HALF_SHORT  = 17.0        # plan half-width  (X)
SQUARENESS  = 3.2         # superellipse exponent
BALCONY     = 1.0         # slab projection beyond the glass
SLAB_T      = 0.30
NOSE_UP     = 0.60        # white upstand on the slab nose: total white band SLAB_T + NOSE_UP = 0.9 m
SKY_FLOOR   = 28          # terrace ceiling slab; open floors SKY_FLOOR-2, -1 (T-001: 3 floors, 10.5 m)
TER_FLOOR   = SKY_FLOOR - 3   # terrace floor slab
LOBE_Y0     = HALF_LONG - 9.5 # north lobes start here
LOBE_CC     = 0.485       # T-003: lobe-centre offset / half-width -> groove ~5.3 m deep at the slab nose
SOUTH_Y0    = HALF_LONG - 14.0
#         # sky terrace: a two-floor open cut-out on the lobed (north) end, ~60% up per the physical model
N           = 220         # points around the plan

def belly(z01):
    """Plan scale over height: slim base, fuller middle, tapering crown."""
    return 0.94 + 0.05 * math.sin(math.pi * min(1, z01 * 0.95)) - 0.02 * max(0, z01 - 0.85) / 0.15

def plan_pt(t, z01, inflate=0.0):
    """Slab-edge point at plan angle t. North end = two convex lobes with a ~4.6 m groove
    (T-003, t000); south end = one smooth round end (T-013, facade f01)."""
    c, s = math.cos(t), math.sin(t)
    e = 2 / SQUARENESS
    x = HALF_SHORT * math.copysign(abs(c) ** e, c)
    y = HALF_LONG * math.copysign(abs(s) ** e, s)
    n = Vector((x / HALF_SHORT ** 2, y / HALF_LONG ** 2)).normalized()
    tt = t % (2 * math.pi)
    # gentle wave on the long faces only; it fades out before the lobe / south-round junctions.
    # (Applied before the end mapping it pushed x past the junction clamp and made y jump 3-4.5 m:
    #  the "pale wedge" crease on the upper west face, drifting with height.)
    fade = max(0.0, min(1.0, (LOBE_Y0 - y) / 4.0)) * max(0.0, min(1.0, (y + SOUTH_Y0) / 4.0))
    fade = fade * fade * (3 - 2 * fade)
    x += n.x * fade * abs(c) ** 2 * 2.4 * math.sin(3.0 * tt + 7.0 * z01 + (0.8 if c > 0 else 2.3))
    def xe_at(yy): return HALF_SHORT * (1 - (yy / HALF_LONG) ** SQUARENESS) ** (1 / SQUARENESS)
    if y > LOBE_Y0:
        xe = xe_at(LOBE_Y0); cc = LOBE_CC * xe; r = xe - cc
        ax = min(abs(x), xe); dy = math.sqrt(max(0.0, r * r - (ax - cc) ** 2))
        x, y = math.copysign(ax, x), LOBE_Y0 + dy
        n = Vector((math.copysign(ax - cc, x), dy)).normalized()
    elif y < -SOUTH_Y0:
        xe = xe_at(SOUTH_Y0); a = HALF_LONG - SOUTH_Y0 + 2.0
        ax = min(abs(x), xe); q = math.sqrt(max(0.0, 1 - (ax / xe) ** 2))
        x, y = math.copysign(ax, x), -(SOUTH_Y0 + a * q)
        n = Vector((math.copysign(ax / xe ** 2, x), -max(q, 1e-3) / a)).normalized()
    k = belly(z01)
    return Vector(((x + n.x * inflate) * k, (y + n.y * inflate) * k))

# plan sampling: denser at the two ends (lobes, groove, south round), sparser on the long faces
TS = [u - 0.42 * math.sin(2 * (u - math.pi / 2)) / 2 for u in [2 * math.pi * i / N for i in range(N)]]

def plan(z01, inflate=0.0):
    return [plan_pt(TS[i], z01, inflate) for i in range(N)]

def offset_pts(pts, d):
    """Offset a closed plan polyline outwards by d (negative = inwards)."""
    out = []
    n = len(pts)
    for i in range(n):
        t = pts[(i + 1) % n] - pts[i - 1]
        nn = Vector((t.y, -t.x)).normalized()
        if nn.dot(pts[i]) < 0: nn = -nn
        out.append(pts[i] + nn * d)
    return out

def recess(p):
    """Sky-terrace inset (m) behind the slab edge: deep on the north lobes, wrapping onto the west face."""
    sm = lambda v: max(0.0, min(1.0, v)) ** 2 * (3 - 2 * max(0.0, min(1.0, v)))
    # west wrap reaches ~45 % across the west face (t095: opening from the north edge to about mid-face)
    return max(7.0 * sm((p.y - 6) / 8), (4.5 * sm((p.y + 10) / 6) if p.x < 0 else 0.0))

def shrink(p, d, ymin=-12.0, ymax=6.0):
    """Pull a plan point d metres towards the tower spine (the segment x = 0, ymin..ymax).
    Unlike a normal offset this never folds at the concave lobe groove (the old offset made
    self-intersecting outlines whose ngon caps rendered as torn, slanted sheets: T-020)."""
    c = Vector((0.0, max(ymin, min(ymax, p.y)))); v = p - c; L = v.length
    return c + v * (max(L - d, 0.5) / max(L, 1e-6))

def shear(y, z):
    """Above the sky terrace the floors tilt: the tower top leans into a sloped roof."""
    z0 = base_z + SKY_FLOOR * FLOOR_H
    w = max(0.0, min(1.0, (z - z0) / (top_z - z0)))
    return -TILT * y * w ** 1.5

def ring_mesh(name, rings, cap_top=True, cap_bot=True, uscale=1.0):
    """rings: list of (z, [Vector2]) -> lofted closed mesh."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [[bm.verts.new((p.x, p.y, z + shear(p.y, z))) for p in pts] for z, pts in rings]
    # UVs: U = metres along the edge (first ring), V = 0..1 across the profile (look-dev light strips)
    pts0 = rings[0][1]; cum = [0.0]
    for k in range(len(pts0)): cum.append(cum[-1] + (pts0[(k + 1) % len(pts0)] - pts0[k]).length)
    uvl = bm.loops.layers.uv.new('UVMap'); nr = max(1, len(vs) - 1)
    for r, (a, b) in enumerate(zip(vs, vs[1:])):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            for lp, (u, v) in zip(f.loops, ((cum[i], r / nr), (cum[i + 1], r / nr), (cum[i + 1], (r + 1) / nr), (cum[i], (r + 1) / nr))):
                lp[uvl].uv = (u * uscale, v)
    if cap_bot: bm.faces.new(list(reversed(vs[0])))
    if cap_top: bm.faces.new(vs[-1])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])   # plan clamps at the lobe ends give coincident points
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob

def mat(name, base, rough=0.4, metal=0.0, emit=None, estr=0.0, transm=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m

# ---- scene reset ----
bpy.ops.wm.read_factory_settings(use_empty=True)
WHITE = mat('slab_white', (0.82, 0.78, 0.72), 0.35)
GLASS = mat('glass_navy', (0.015, 0.03, 0.07), 0.08, 0.6, emit=(1.0, 0.62, 0.3), estr=0.04)
WARM  = mat('glass_lit', (0.05, 0.04, 0.03), 0.2, emit=(1.0, 0.66, 0.35), estr=6.0)
POD   = mat('podium_warm', (0.55, 0.40, 0.25), 0.5, emit=(1.0, 0.6, 0.3), estr=0.6)
GROUND= mat('ground', (0.03, 0.04, 0.03), 0.9)

base_z = PODIUM_H + LOBBY_H
top_z = base_z + FLOORS * FLOOR_H

# glass core: one loft through every floor, set back from the slab edge
def plan_recessed(z01, extra=0.0):
    out = []
    for i in range(N):
        t = TS[i]
        out.append(shrink(plan_pt(t, z01, -BALCONY), recess(plan_pt(t, z01)) + extra))
    return out

# three closed lofts (no zero-height rings: the old single loft had coincident rings at the
# terrace and recalc_face_normals flipped patches of it -> transparent slivers on the west face)
def loft(f0, f1, fn):
    return [(base_z + f * FLOOR_H, fn(f / FLOORS)) for f in range(f0, f1 + 1)]
core = ring_mesh('tower_glass', loft(0, TER_FLOOR, lambda z01: plan(z01, -BALCONY))); core.data.materials.append(GLASS)
up = ring_mesh('tower_glass_upper', loft(SKY_FLOOR, FLOORS, lambda z01: plan(z01, -BALCONY))); up.data.materials.append(GLASS)
tg = ring_mesh('tower_glass_terrace', loft(TER_FLOOR, SKY_FLOOR, plan_recessed), cap_top=False, cap_bot=False); tg.data.materials.append(GLASS)
TER_LIT = mat('terrace_glass_lit', (0.04, 0.035, 0.03), 0.1, 0.3, emit=(1.0, 0.66, 0.36), estr=0.9)
tg.data.materials.append(TER_LIT)       # lit set-back glazing where the terrace is open, navy elsewhere
for f_ in tg.data.polygons:
    c_ = f_.center
    if recess(Vector((c_.x, c_.y))) > 0.2 or c_.y > 10: f_.material_index = 1

# floor slabs: thin extruded plates with the full balcony edge; open terrace floors only reach the set-back glass
for f in range(1, FLOORS + 1):
    z01 = f / FLOORS
    z = base_z + f * FLOOR_H
    if TER_FLOOR < f < SKY_FLOOR:
        p = [shrink(q, (r + BALCONY) * min(1.0, r / 1.0)) for i in range(N)
             for q in [plan_pt(TS[i], z01)] for r in [recess(q)]]
    else:
        p = plan(z01)
    # rounded nose profile with a drip groove on the underside, plus a solid white upstand so the nose
    # reads as a ~0.9 m white band (physical model t9.5: white band ~1/3 of the floor pitch; look-dev f2)
    prof = [(-SLAB_T, -0.5), (-SLAB_T, -0.22), (-SLAB_T + 0.04, -0.18), (-SLAB_T, -0.14), (-SLAB_T + 0.06, -0.04),
            (-SLAB_T / 2, 0.0), (NOSE_UP - 0.06, 0.0), (NOSE_UP, -0.05), (NOSE_UP - 0.02, -0.16), (0.0, -0.18), (0.0, -0.5)]
    ob = ring_mesh(f'slab_{f:02d}', [(z + dz, offset_pts(p, d)) for dz, d in prof])
    ob.data.materials.append(WHITE)

PI = math.pi
# sky terrace (T-001/T-020): warm coved soffit as an open annulus (no ngon caps), downlights
zt0, zt1 = base_z + TER_FLOOR * FLOOR_H, base_z + SKY_FLOOR * FLOOR_H - SLAB_T
SOFFIT = mat('terrace_soffit', (0.75, 0.6, 0.45), 0.5, emit=(1.0, 0.72, 0.42), estr=1.4)
_zs = SKY_FLOOR / FLOORS
_out = plan(_zs, -0.55)
_gl = plan_recessed(_zs, -0.05)
_mid = [a.lerp(b, 0.35) for a, b in zip(_out, _gl)]
so_ = ring_mesh('terrace_soffit', [(zt1 - 0.02, _out), (zt1 - 0.12, _mid), (zt1 - 0.55, _gl)], cap_top=False, cap_bot=False)
so_.data.materials.append(SOFFIT)
DL = mat('terrace_downlight', (1, 0.9, 0.7), 0.4, emit=(1.0, 0.85, 0.6), estr=25.0)
me = bpy.data.meshes.new('terrace_downlights'); bm = bmesh.new()
for k in range(15):
    t = 0.85 + k * (PI - 1.7) / 14
    q0 = plan_pt(t, _zs); r = recess(q0)
    if r < 1.5: continue
    c = shrink(plan_pt(t, _zs, -0.55), (r + BALCONY) * 0.4)
    ring = [bm.verts.new((c.x + 0.22 * math.cos(a), c.y + 0.22 * math.sin(a), zt1 - 0.1)) for a in [2 * PI * j / 8 for j in range(8)]]
    bm.faces.new(ring[::-1])
bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('terrace_downlights', me); bpy.context.collection.objects.link(o); me.materials.append(DL)

# ---- bronze ribbons: flat straps riding just outside the slab edges ----
# Traced from the physical-model turntable (video 0-10 s, frames every 0.5 s):
# each long face carries a narrow leaf whose lower tip sits ~13% up the tower near
# the south edge; its strands sweep up to the sky terrace on the north edge, cross,
# and climb again in large crossing eye loops to the crown loop on the south corner.
BRONZE = mat('bronze', (0.55, 0.36, 0.2), 0.28, 1.0)
GAP = 0.35                     # clear stand-off between slab edge and strap back (T-007: <=1.5 m to the strap face)
STRAP_W, STRAP_T = 1.2, 0.4    # QA t000: strap reads 8-10 px = 0.8-1.0 m wide   # flat strap section (face width, depth)

def surf(t, z01, out=None):
    """Point on the strap skin at plan angle t, height fraction z01 (>1 = above roof)."""
    out = GAP + STRAP_T / 2 + 0.25 if out is None else out
    zc = min(max(z01, 0.0), 1.0)
    # outermost slab edge of the floors around this height, so no slab pokes through
    zs = [min(max(zc + d / FLOORS, 0), 1) for d in (-1, 0, 1)]
    q = max((plan_pt(t, z, out) for z in zs), key=lambda v: v.length)
    z = base_z + z01 * FLOORS * FLOOR_H
    return Vector((q.x, q.y, z + shear(q.y, min(z, top_z))))

def surf_n(t, z01):
    a, b = plan_pt(t - 0.01, min(max(z01, 0), 1)), plan_pt(t + 0.01, min(max(z01, 0), 1))
    d = b - a; return Vector((d.y, -d.x, 0)).normalized()

def catmull(ctrl, n=24, closed=False):
    P = ctrl + ctrl[:3] if closed else [ctrl[0]] + ctrl + [ctrl[-1]]
    out = []
    for k in range(len(P) - 3):
        p0, p1, p2, p3 = P[k:k + 4]
        for j in range(n):
            u = j / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    if not closed: out.append(P[-2])
    return out

def strap(name, pts, closed=False, normals=None, w=None, depth=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); secs = []
    for k, p in enumerate(pts):
        a = pts[(k - 1) % len(pts)] if (closed or k) else p
        b = pts[(k + 1) % len(pts)] if (closed or k < len(pts) - 1) else p
        T = (b - a).normalized()
        Nr = normals[k] if normals else Vector((p.x, p.y, 0)).normalized()
        B = T.cross(Nr).normalized(); Nn = B.cross(T).normalized()
        hw, d = (w or STRAP_W) / 2, (depth or STRAP_T) / 2
        secs.append([bm.verts.new(p + B * sx * hw + Nn * sy * d) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    rng = range(len(secs)) if closed else range(len(secs) - 1)
    for k in rng:
        A, Bq = secs[k], secs[(k + 1) % len(secs)]
        for i in range(4):
            bm.faces.new((A[i], A[(i + 1) % 4], Bq[(i + 1) % 4], Bq[i]))
    if not closed:
        bm.faces.new(secs[0][::-1]); bm.faces.new(secs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for f in me.polygons: f.use_smooth = True
    ob.data.materials.append(BRONZE); return ob

PI = math.pi
SKY = SKY_FLOOR / FLOORS

# crown (T-018): a big tilted bronze loop cantilevered off the south-west corner, helipad inside.
# Video t0 (looking south): the loop reads as a rounded triangle pointing west, tip ~6 m outside the
# west face and ~9-10 m above the roof; t9.5 (looking east): edge-on, rising towards the south.
CX, CY, CZ = -13.5, -HALF_LONG * belly(1.0) - 1.5, top_z + 4.0
CR_SCALE = 2.0                          # ribbon round: ring outline in held-out video frames 16/32 is ~2x the old loop
CRX, CRY, CTILT = 7.5 * CR_SCALE, 3.8 * CR_SCALE, 1.10        # loop radii and tilt (tilt/centre replaced by the V_crown_loop fit below)
CN = Vector((0.0, math.sin(CTILT), math.cos(CTILT)))     # loop-plane normal
_RJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ribbons_3d.json')
if os.path.exists(_RJ):   # ribbon round: centre and plane from the fitted V_crown_loop (already in this frame); size/shape kept
    import json as _json
    for _st in _json.load(open(_RJ)).get('straps', []):
        if _st.get('name') == 'V_crown_loop':
            _P = [Vector(tuple(map(float, q))) for q in _st['points']]
            _c = sum(_P, Vector()) / len(_P); CX, CY, CZ = _c
            _M = [[sum((q[i] - _c[i]) * (q[j] - _c[j]) for q in _P) for j in range(3)] for i in range(3)]
            _n = Vector((1, 1, 1))
            for _ in range(60):   # inverse iteration on the scatter matrix -> smallest-variance axis = plane normal
                _n = Matrix(_M).inverted_safe() @ _n; _n.normalize()
            CN = _n if _n.z > 0 else -_n
_E1 = (Vector((1, 0, 0)) - CN * CN.x).normalized(); _E2 = CN.cross(_E1)
def crown_pt(a):
    ca = math.cos(a)
    x = CRX * ca * (1 + 0.12 * max(0.0, ca))             # sharper, longer tip
    y = CRY * math.sin(a)
    return Vector((CX, CY, CZ)) + _E1 * x + _E2 * y + CN * (3.2 * CR_SCALE * max(0.0, ca) ** 3)
loop = [crown_pt(2 * PI * k / 64) for k in range(64)]
strap('crown_loop', loop, closed=True, w=3.0)   # broad flat band (t095 crop)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=0.6, location=(CX + 0.5, CY, CZ - 0.2))
d = bpy.context.object; d.name = 'helipad_disc'; d.scale = (CRX * 0.8, CRY * 0.8 * abs(_E2.y), 1)   # level deck kept inside the tilted ring's plan footprint
d.data.materials.append(mat('helipad', (0.03, 0.03, 0.035), 0.5))   # level deck (look-dev note), not tilted with the loop

def ribbon_th(name, th):
    """th: control points (plan angle, height fraction)."""
    samp = catmull([Vector((t, h, 0)) for t, h in th], 30)
    pts = [surf(q.x, q.y) for q in samp]
    nrm = [surf_n(q.x, q.y) for q in samp]
    for _ in range(4):   # smooth out the floor-to-floor jitter and the normal flips at the lobe groove
        pts = [pts[0]] + [(pts[i - 1] + 2 * pts[i] + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
        nrm = [nrm[0]] + [(nrm[i - 1] + 2 * nrm[i] + nrm[i + 1]).normalized() for i in range(1, len(nrm) - 1)] + [nrm[-1]]
    if th[0][1] > th[-1][1]: pts.reverse(); nrm.reverse()
    end = min(loop, key=lambda v: (v - pts[-1]).length)
    if max(th[0][1], th[-1][1]) >= 1.0 and (end - pts[-1]).length < 22:   # land on the crown loop
        mid = (pts[-1] + end) / 2 + Vector((0, 0, 1.5))
        for p in (mid, end):
            pts.append(p); nrm.append(nrm[-1])
    strap(name, pts, normals=nrm)

def ribbon(name, uh, side):
    """uh: (u across the long face 0=north edge .. 1=south edge, height fraction)."""
    ribbon_th(name, [((PI - 1.0 + 2.0 * u) if side == 'W' else (1.0 - 2.0 * u), h) for u, h in uh])

TER = TER_FLOOR / FLOORS
# west face, traced on the t=9.5 s overlay (u = 0 north edge .. 1 south edge; h = height fraction)
WEST = {
    'a': [(0.86, 0.13), (0.55, 0.24), (0.18, 0.38), (0.0, 0.48), (-0.03, SKY), (-0.01, 0.76), (0.08, 0.92), (0.22, 0.99)],
    'b': [(0.86, 0.13), (0.66, 0.30), (0.45, 0.45), (0.32, TER + 0.01), (0.22, 0.66), (0.10, 0.83), (0.14, 0.97), (0.40, 1.02)],
    'c': [(0.95, 1.04), (1.0, 0.88), (1.0, 0.62), (0.98, 0.36), (0.86, 0.13)],
    'd': [(0.16, 0.98), (0.40, 0.89), (0.62, 0.81), (0.84, 0.73), (0.98, 0.66), (1.0, 0.56)],
}
# east face, traced from brochure p.6 (orthographic east elevation, crown high on the left = south) (T-005)
EAST = {
    'a': [(1.0, 1.02), (1.03, 0.86), (1.02, 0.72), (0.90, SKY - 0.01)],              # crown peak down the south edge to the terrace band
    'b': [(0.0, SKY), (0.30, 0.50), (0.68, 0.33), (0.96, 0.22), (1.0, 0.26)],          # terrace north end diagonally down to a hook
    'c': [(0.10, 1.00), (0.0, 0.85), (-0.02, SKY + 0.01)],                            # north-top corner down the north edge
    'd': [(0.75, 1.00), (0.42, 0.88), (0.12, 0.72), (0.0, SKY)],                      # south-top diagonal to the north terrace
}
# Measured-ribbon hook (T-004): if blender/ribbons_3d.json exists, every strap is built from its
# reconstructed 3D control points instead of the hand-placed curves below. Accepted layouts:
#   {"straps": [{"name": "W1", "points": [[x, y, z], ...], "width_m": 1.0, "depth_m": 0.3, "closed": false}, ...]}
#   or the bare list, or {"W1": {...}, ...}. Points: metres, model world frame (+Y north, Z up, ground z = 0).
# Control points are Catmull-Rom interpolated (~0.5 m steps); strap normals point away from the tower axis.
RIB_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ribbons_3d.json')
_ENV = {}
def _envelope(f, clear):
    """Slab-nose outline of floor f grown by clear (m); cached."""
    key = (f, round(clear, 3))
    if key not in _ENV: _ENV[key] = plan(min(max(f, 0), FLOORS) / FLOORS, clear)
    return _ENV[key]

def _inside(q, poly):
    c = False; n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[i - 1]
        if (a.y > q.y) != (b.y > q.y) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x: c = not c
    return c

def _closest_on(q, poly):
    best, bd = None, 1e18
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]; ab = b - a
        u = max(0.0, min(1.0, (q - a).dot(ab) / max(ab.length_squared, 1e-12))); p = a + ab * u
        d = (p - q).length_squared
        if d < bd: best, bd = p, d
    return best

def keep_outside(pts, depth, clear=0.3):
    """Push strap centreline points out so the strap's back face stays >= clear m outside the slab-nose
    envelope (balcony edge + upstand) of the floors bracketing its height. Points below the first tower slab
    or above the roof are left alone."""
    out = []
    for q in pts:
        f = (q.z - base_z) / FLOOR_H
        if f < 0.5 or f > FLOORS + 0.5: out.append(q); continue
        p2 = Vector((q.x, q.y))
        off = clear + depth / 2 + 0.25                       # +0.25: strap edges on curved noses
        for fl in {int(math.floor(f)), int(math.ceil(f))}:
            raw = _envelope(fl, 0.0)
            if _inside(p2, raw) or _inside(p2, _envelope(fl, off)):
                c = _closest_on(p2, raw); dv = (c - p2) if _inside(p2, raw) else (p2 - c)
                if dv.length < 1e-6: dv = c - Vector((0, max(-12, min(12, c.y))))
                p2 = c + dv.normalized() * off               # outward from the nearest nose (works in the north notch too)
        out.append(Vector((p2.x, p2.y, q.z)))
    return out

RIB_SKIP = {'V_crown_loop', 'V_terrace', 'E_N_edge'}   # E_N_edge: no bronze on the north edge in video frames 16/32
RIB_CUT = {'E_low': 3, 'E_mid': 2, 'E_upper': 1}       # last JSON points project onto bare north facade in frames 16/32   # fits not trusted yet: hand-built crown_loop / ribbon_terrace stay
RIB_WMAX = 1.7                             # measured widths read slightly wide
FIT_PTS = []
def _trim_to_loop(pts):
    """Cut the arch where it first reaches the crown loop and land it on the loop's inner side."""
    cen = Vector((CX, CY, CZ)); dl = [min((q - v).length for v in loop) for q in pts]
    k = next((i for i in range(1, len(pts) - 1) if dl[i] < 2.5 and dl[i] <= dl[i + 1]), min(range(len(pts)), key=lambda i: dl[i]))
    if k < len(pts) // 3: return pts      # reaches the loop near its start: leave it
    v = min(loop, key=lambda v: (v - pts[k]).length); tgt = v + (cen - v).normalized() * 1.2
    return pts[:k] + [pts[k].lerp(tgt, 0.5), tgt]

def facade_n(q):
    """Outward facade normal at q: normal of the nearest slab-nose segment (radial-from-spine tilted straps into fins on the lobes)."""
    r = Vector((q.x, q.y - max(-12.0, min(12.0, q.y)), 0.0)); r = r.normalized() if r.length > 1e-6 else Vector((1, 0, 0))
    f = (q.z - base_z) / FLOOR_H
    if f < -0.6 or f > FLOORS + 0.5: return r
    poly = _envelope(int(round(max(0.0, min(FLOORS, f)))), 0.0); p2 = Vector((q.x, q.y)); n = len(poly)
    i = min(range(n), key=lambda i: (poly[i] - p2).length_squared)
    t = poly[(i + 2) % n] - poly[i - 2]; nn = Vector((t.y, -t.x, 0.0)).normalized()
    if nn.dot(r) < 0: nn = -nn
    return (nn * 0.85 + r * 0.15).normalized()      # a touch of radial keeps the face from flipping across the notch

def clear_edges(pts, w, depth, clear=0.3):
    """keep_outside works on the centreline; a wide flat strap in the north-lobe notch still caught the lobe noses
    with its edges. Push each point out along the spine normal until both strap edges clear the grown envelope."""
    out = []
    for i, q in enumerate(pts):
        f = (q.z - base_z) / FLOOR_H
        if f < -0.6 or f > FLOORS + 0.5: out.append(q); continue
        f = max(f, 0.0)
        tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); tg = tg.normalized() if tg.length > 1e-6 else Vector((0, 0, 1))
        n = Vector((q.x, q.y - max(-12.0, min(12.0, q.y)), 0.0)); n = n.normalized() if n.length > 1e-6 else Vector((1, 0, 0))
        side = tg.cross(n.to_3d()); sh = Vector((side.x, side.y)) * (w / 2)
        p2 = Vector((q.x, q.y)); polys = [_envelope(fl, clear + depth / 2) for fl in {int(math.floor(f)), int(math.ceil(f))}]
        for _ in range(20):
            if not any(_inside(p2 + sh, P) or _inside(p2 - sh, P) for P in polys): break
            p2 = p2 + n.to_2d() * 0.25
        if abs(p2.x) < 5.0 and p2.y > 12.0:      # north lobe notch: bridge it outside both lobe noses under the strap's span
            for fl in {int(math.floor(f)), int(math.ceil(f))}:
                span = [v.y for v in _envelope(fl, 0.0) if v.y > 0 and abs(v.x - p2.x) < w / 2 + 0.4]
                if span: p2 = Vector((p2.x, max(p2.y, max(span) + clear + depth / 2 + 0.2)))
        out.append(Vector((p2.x, p2.y, q.z)))
    return out

def ribbons_from_json(path):
    import json
    data = json.load(open(path))
    if isinstance(data, dict):
        data = data['straps'] if 'straps' in data else [dict(v, name=v.get('name', k)) for k, v in data.items()]
    for i, st in enumerate(data):
        if st.get('name') in RIB_SKIP: continue
        P = [Vector(tuple(map(float, q))) for q in st['points']]
        if st.get('name') in RIB_CUT: P = P[:-RIB_CUT[st['name']]]
        closed = bool(st.get('closed', False))
        if len(P) < 2: continue
        seg = max((P[k + 1] - P[k]).length for k in range(len(P) - 1))
        pts = catmull(P, max(2, int(seg / 0.5)), closed=closed) if len(P) > 2 else [P[0].lerp(P[1], j / 20) for j in range(21)]
        dep = float(st.get('depth_m', STRAP_T))
        wq = min(RIB_WMAX, float(st.get('width_m', STRAP_W)))
        p0 = pts; pts = clear_edges(keep_outside(p0, dep), wq, dep)
        for _ in range(2):   # push-out is per point (0.25 m steps): smooth the displacement, re-clear -> no jogs/twists
            dsp = [b_ - a_ for a_, b_ in zip(p0, pts)]
            for _ in range(12): dsp = [dsp[0]] + [(dsp[i - 1] + 2 * dsp[i] + dsp[i + 1]) / 4 for i in range(1, len(dsp) - 1)] + [dsp[-1]]
            pts = clear_edges(keep_outside([a_ + d_ * 1.15 for a_, d_ in zip(p0, dsp)], dep), wq, dep)
        if st.get('name') == 'V_crown_arch': pts = _trim_to_loop(pts)
        FIT_PTS.extend(pts)
        nrm = [facade_n(q) for q in pts]   # width lies in the facade: normal = outward normal of the nearest slab nose
        strap('ribbon_' + str(st.get('name', f'R{i:02d}')).removeprefix('ribbon_'), pts, closed=closed, normals=nrm,
              w=min(RIB_WMAX, float(st.get('width_m', STRAP_W))), depth=float(st.get('depth_m', STRAP_T)))
    print('RIBBONS from', path, len(data), 'straps')

# ---- bronze suit (strap round 2): ONE connected cast network, see blender/suit_fit.py ----
# suit_graph.json holds the strap graph (nodes: junctions / crown / podium / roof-ring landings; edges: smooth
# constant-standoff centrelines + band face normals). Every run is swept with one rounded-rectangle section
# (measured on the physical-model video: SUIT_W x SUIT_D, corner radius SUIT_R), branches taper in from inside
# the chain they leave, and all runs are fused into one mesh (Manifold boolean union) -> one cast piece.
SUIT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'suit_graph.json')
CROWN_ANCHORS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crown_anchors.json')
SUIT_W, SUIT_D, SUIT_R = 2.7, 0.8, 0.3      # 2026-12-07: was 1.5 x 0.6 x 0.22; video weight + matches the 3.1 m crown loop
SUIT_CORNER = 4                      # verts per rounded corner (0..90 deg)
SUIT_TAPER = (0.9, 5.0)              # branch section scale at its node, ramp length (m)
SUIT_LAND = 12.0                     # crown landing blend length (m)

def _suit_section(w, d, r, nc=SUIT_CORNER):
    cs = [(w / 2 - r, d / 2 - r, 0.0), (-(w / 2 - r), d / 2 - r, PI / 2), (-(w / 2 - r), -(d / 2 - r), PI), (w / 2 - r, -(d / 2 - r), 1.5 * PI)]
    out = []
    for cx, cy, a0 in cs:
        for j in range(nc):
            a = a0 + (PI / 2) * j / (nc - 1)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out

def _crown_targets():
    """Landing targets on the crown: crown_anchors.json (crown session) if present, else the current crown loop."""
    if os.path.exists(CROWN_ANCHORS):
        import json
        A = json.load(open(CROWN_ANCHORS)); A = A.get('anchors', A) if isinstance(A, dict) else A
        out = []
        for a in (A.values() if isinstance(A, dict) else A):
            p = Vector(a.get('p') or a.get('point') or a.get('position')); t = a.get('t') or a.get('tangent')
            out.append((p, Vector(t).normalized() if t else None))
        if out: return out
    return [(v, None) for v in loop]

def _land(pts, nrm, at_end, targets):
    """Carry a run from its fitted end (the video evidence stops at the roof lip) onto the crown: a cubic Hermite
    connector that leaves along the run's own tangent and joins the loop along the loop's tangent, so the strap
    merges into the crown band instead of butting into it. Band normals follow by parallel transport."""
    P = list(pts if at_end else pts[::-1]); Nn = list(nrm if at_end else nrm[::-1])
    p0 = P[-1]; T0 = (P[-1] - P[-4]).normalized()
    k = min(range(len(targets)), key=lambda i: (targets[i][0] - p0).length); tgt, tl = targets[k]
    if tl is None:
        tl = (targets[(k + 1) % len(targets)][0] - targets[k - 1][0]).normalized()
    if tl.dot(tgt - p0) < 0: tl = -tl
    D = (tgt - p0).length
    print('SUIT_LAND', 'end' if at_end else 'start', 'connector %.1f m' % D)
    if D > 0.3:
        # waypoint: out from the facade and up past the roof upstand + balustrade, then onto the loop
        zc = top_z + shear(p0.y, top_z) + 3.5
        q1 = p0 + Nn[-1] * 1.2 + Vector((0, 0, max(0.0, zc - p0.z)))
        C = catmull([P[-6], p0, q1, tgt, tgt + tl * 3.0], max(4, int(D / 2.0)))
        i = min(range(len(C)), key=lambda j: (C[j] - p0).length); jt = min(range(len(C)), key=lambda j: (C[j] - tgt).length)
        for q in C[i + 1:jt + 1] + [tgt + tl * 1.5]:
            t = (q - P[-1])
            if t.length < 0.05: continue
            t.normalize(); nv = Nn[-1] - t * Nn[-1].dot(t)
            P.append(q); Nn.append(nv.normalized() if nv.length > 1e-6 else Nn[-1])
        # resample the tail at 0.5 m and relax any bend tighter than 7 deg/section (radius >= ~4 m), tip pinned
        k0 = max(0, len(pts) - 40); head, tail, tn = P[:k0], P[k0:], Nn[k0:]
        L = [0.0] + [0.0] * (len(tail) - 1)
        for j in range(1, len(tail)): L[j] = L[j - 1] + (tail[j] - tail[j - 1]).length
        m = max(4, int(L[-1] / 0.5)); R_, RN = [], []
        for j in range(m + 1):
            u = L[-1] * j / m; a = max(i for i in range(len(L)) if L[i] <= u + 1e-9); b_ = min(a + 1, len(L) - 1)
            f = 0.0 if b_ == a else (u - L[a]) / max(L[b_] - L[a], 1e-9)
            R_.append(tail[a].lerp(tail[b_], f)); RN.append(tn[a])
        for _ in range(600):
            moved = False
            for j in range(2, len(R_) - 1):
                if math.degrees((R_[j] - R_[j - 1]).angle(R_[j + 1] - R_[j], 0.0)) > 7.0:
                    for jj in (j - 1, j, j + 1):
                        if 1 < jj < len(R_) - 1: R_[jj] = R_[jj].lerp((R_[jj - 1] + R_[jj + 1]) / 2, 0.4)
                    moved = True
            if not moved: break
        P, Nn = head + R_, Nn[:k0] + RN
    return (P, Nn) if at_end else (P[::-1], Nn[::-1])

def _decimate(P, N, closed):
    """Keep a section every <= 2.5 m, or sooner where the run turns/twists > 2.5 deg."""
    keep = [0]; acc_t = 0.0
    for i in range(1, len(P) - 1):
        a = (P[i] - P[keep[-1]]).length
        t0 = (P[i] - P[i - 1]).normalized(); t1 = (P[i + 1] - P[i]).normalized()
        acc_t += math.degrees(t0.angle(t1, 0.0)) + math.degrees(N[i].angle(N[i - 1], 0.0))
        if a >= 2.5 or acc_t >= 2.5: keep.append(i); acc_t = 0.0
    keep.append(len(P) - 1)
    return [P[i] for i in keep], [N[i] for i in keep]

def _sweep(name, P, N, closed, scale_fn, sec):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    n = len(P)
    for k in range(n):
        a = P[(k - 1) % n] if (closed or k) else P[k]; b = P[(k + 1) % n] if (closed or k < n - 1) else P[k]
        T = (b - a).normalized(); Nn = (N[k] - T * N[k].dot(T)).normalized(); B = T.cross(Nn).normalized()
        s = scale_fn(k)
        rings.append([bm.verts.new(P[k] + B * (x * s) + Nn * (y * s)) for x, y in sec])
    m = len(sec)
    for k in (range(n) if closed else range(n - 1)):
        A, Bq = rings[k], rings[(k + 1) % n]
        for i in range(m): bm.faces.new((A[i], A[(i + 1) % m], Bq[(i + 1) % m], Bq[i]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.data.materials.append(BRONZE)
    return ob

def _union(name, parts):
    """Fuse the runs into one cast mesh with a Geometry Nodes Mesh Boolean (Manifold, else Exact)."""
    host_me = bpy.data.meshes.new(name); host = bpy.data.objects.new(name, host_me); bpy.context.collection.objects.link(host)
    ng = bpy.data.node_groups.new(name + '_union', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    mb = ng.nodes.new('GeometryNodeMeshBoolean'); mb.operation = 'UNION'
    for sv in ('MANIFOLD', 'EXACT'):
        try: mb.solver = sv; break
        except Exception: pass
    for ob in parts:
        oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = ob; oi.transform_space = 'RELATIVE'
        ng.links.new(oi.outputs['Geometry'], mb.inputs['Mesh 2'] if 'Mesh 2' in mb.inputs else mb.inputs[1])
    ng.links.new(mb.outputs[0], go.inputs[0])
    md = host.modifiers.new('union', 'NODES'); md.node_group = ng
    dg = bpy.context.evaluated_depsgraph_get(); ev = host.evaluated_get(dg)
    new = bpy.data.meshes.new_from_object(ev); nf = len(new.polygons)
    host.modifiers.remove(md); host.data = new; bpy.data.meshes.remove(host_me); bpy.data.node_groups.remove(ng)
    print('SUIT_UNION', mb.solver if False else '', 'faces', nf, 'from', sum(len(o.data.polygons) for o in parts))
    if nf < 0.5 * sum(len(o.data.polygons) for o in parts):     # boolean failed: keep the separate runs
        bpy.data.objects.remove(host, do_unlink=True); return None
    if not host.data.materials: host.data.materials.append(BRONZE)
    for f in host.data.polygons: f.use_smooth = True
    try: host.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    for ob in parts: bpy.data.objects.remove(ob, do_unlink=True)
    return host

SUIT_STATS = {}
def build_suit(path):
    import json
    G = json.load(open(path)); sec = _suit_section(SUIT_W, SUIT_D, SUIT_R)
    targets = _crown_targets(); parts = []
    for e in G['edges']:
        P = [Vector(p) for p in e['pts']]; Nn = [Vector(n) for n in e['nrm']]
        if G['nodes'].get(e['a'], {}).get('kind') == 'crown': P, Nn = _land(P, Nn, False, targets)
        if G['nodes'].get(e['b'], {}).get('kind') == 'crown': P, Nn = _land(P, Nn, True, targets)
        closed = e.get('closed', False)
        if e.get('taper_a'):            # bury the branch start inside its parent chain
            t0 = (P[1] - P[0]).normalized(); P = [P[0] - t0 * 0.8] + P; Nn = [Nn[0]] + Nn
        if e.get('taper_b'):
            t1 = (P[-1] - P[-2]).normalized(); P = P + [P[-1] + t1 * 0.8]; Nn = Nn + [Nn[-1]]
        P, Nn = _decimate(P, Nn, closed)
        sl = [0.0]
        for i in range(1, len(P)): sl.append(sl[-1] + (P[i] - P[i - 1]).length)
        s0, Lr = SUIT_TAPER
        def sc(k, sl=sl, e=e):
            s = 1.0
            if e.get('taper_a'): s = min(s, s0 + (1 - s0) * min(1.0, sl[k] / Lr))
            if e.get('taper_b'): s = min(s, s0 + (1 - s0) * min(1.0, (sl[-1] - sl[k]) / Lr))
            return s
        parts.append(_sweep('ribbon_run_' + e['name'], P, Nn, closed, sc, sec))
        tmax = max((math.degrees((P[k] - P[k - 1]).angle(P[k + 1] - P[k], 0.0)) for k in range(1, len(P) - 1)), default=0.0)
        SUIT_STATS[e['name']] = dict(len=round(sl[-1], 1), sections=len(P), max_turn=round(tmax, 1))
    u = _union('ribbon_suit', parts)
    print('SUIT', len(G['edges']), 'runs', 'fused' if u else 'separate (boolean fallback)', SUIT_STATS)

if os.path.exists(SUIT_JSON):
    build_suit(SUIT_JSON)

if not os.path.exists(SUIT_JSON):   # legacy straps (pre-suit): kept only as a fallback
    if os.path.exists(RIB_JSON):
        ribbons_from_json(RIB_JSON)
    else:
        for k, uh in WEST.items(): ribbon(f'ribbon_W{k}', uh, 'W')
        for k, uh in EAST.items(): ribbon(f'ribbon_E{k}', uh, 'E')
        # north face (T-004, t000): one strap from the crown side (NW top) diagonally down to the groove at the terrace;
        # one rising from the lower east corner, over the terrace opening and down the west corner
        ribbon_th('ribbon_N1', [(2.25, 1.0), (2.0, 0.88), (1.75, 0.74), (1.60, SKY + 0.02)])
        ribbon_th('ribbon_N2', [(0.90, 0.30), (1.10, 0.44), (1.35, SKY + 0.03), (1.57, SKY + 0.05), (1.85, SKY + 0.03), (2.12, 0.46), (2.22, 0.30)])

    # terrace strap: lip band along the terrace floor edge round the north lobes
    tp = [Vector((0.75 + k * (PI - 1.5 + 0.55) / 40, TER + 0.002, 0)) for k in range(41)]
    _tp = [surf(q.x, q.y, GAP + 0.2) for q in tp]; _tn = [surf_n(q.x, q.y) for q in tp]
    for _end in (0, -1):          # close the gap from each terrace-strap end to the nearest fitted strap
        if not FIT_PTS: break
        e = _tp[_end]; q = min(FIT_PTS, key=lambda v: (v - e).length); g = (q - e).length
        if 0.3 < g < 12.0:
            ext = [e.lerp(q, j / max(2, int(g / 0.5))) for j in range(1, max(2, int(g / 0.5)) + 1)]
            ext = clear_edges(keep_outside(ext, STRAP_T), STRAP_W, STRAP_T)
            if _end == 0: _tp = ext[::-1] + _tp; _tn = [_tn[0]] * len(ext) + _tn
            else: _tp = _tp + ext; _tn = _tn + [_tn[-1]] * len(ext)
        print('TERRACE_END', _end, 'gap', round(g, 2))
    _tp = clear_edges(_tp, STRAP_W, STRAP_T)      # the hand-built strap also clipped the lobe noses in the notch
    strap('ribbon_terrace', _tp, normals=_tn)

    # roof-edge strap: runs round the top slab edge and into the crown
    re = [Vector((2 * PI * k / 96, 1.0, 0)) for k in range(96)]
    strap('ribbon_roof_edge', [surf(q.x, q.y, GAP + 0.2) for q in re], closed=True, normals=[surf_n(q.x, q.y) for q in re])
    # T-018: a second band just below the roof edge on the west face, and a sweep band rising from the
    # north-west roof corner over the roof lip into the crown loop (video t5 / t9.5 crown crops)
    wb = [Vector((PI - 1.25 + 2.5 * k / 40, 1.0 - 1.6 / FLOORS, 0)) for k in range(41)]
    strap('ribbon_roof_band', [surf(q.x, q.y, GAP + 0.2) for q in wb], normals=[surf_n(q.x, q.y) for q in wb], w=0.9)
    if not os.path.exists(RIB_JSON):   # fitted V_crown_arch replaces the hand-built sweep
        sw0 = [surf(PI - 1.0 + 0.9 * k / 8, 1.0, GAP + 0.3) + Vector((0, 0, 1.2 + 0.25 * k)) for k in range(9)]
        cn = min(loop, key=lambda v: (v - sw0[-1]).length)
        sw = catmull(sw0 + [cn], 6)
        strap('crown_sweep', sw, normals=[Vector((-1, 0, 0))] * len(sw), w=1.6)

# sky terrace furniture (T-001, suit round): columns, curved white planter lip, clustered planting.
# Columns measured on the physical-model video: 3 white columns (east lobe, west lobe, west wrap), ~1.4 m diameter
# (13-15 px against a 40 px floor pitch at t=4.0 / 9.5 s); plan angles from projecting the column pixels (frames 16, 38).
TER_COL_T = (1.26, 2.51, 2.88)
TER_COL_D = 1.4
GREEN = mat('planting', (0.08, 0.22, 0.06), 0.8)
zt0 = base_z + TER_FLOOR * FLOOR_H
for i, t in enumerate(TER_COL_T):
    q0 = plan_pt(t, TER); p = shrink(q0, (recess(q0) + BALCONY) * 0.45)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=TER_COL_D / 2, depth=3 * FLOOR_H - SLAB_T, location=(p.x, p.y, zt0 + (3 * FLOOR_H - SLAB_T) / 2))
    c = bpy.context.object; c.name = f'terrace_col_{i}'; c.data.materials.append(WHITE)
lip_t = [0.75 + k * 2.62 / 100 for k in range(101)]          # east lobe round to mid west face
me = bpy.data.meshes.new('terrace_planter_lip'); bm = bmesh.new(); prev = None
for t in lip_t:                                       # curved white planter: rounded top, follows the lobes
    q0 = plan_pt(t, TER); o_, i_ = shrink(q0, 0.15), shrink(q0, 1.6)
    m_ = o_.lerp(i_, 0.5)
    pr = [(o_, 0.0), (o_, 0.85), (o_.lerp(m_, 0.5), 1.05), (m_, 1.1), (m_.lerp(i_, 0.5), 1.05), (i_, 0.85), (i_, 0.0)]
    ring = [bm.verts.new((a.x, a.y, zt0 + z)) for a, z in pr]
    if prev:
        for k in range(len(ring) - 1): bm.faces.new((prev[k], prev[k + 1], ring[k + 1], ring[k]))
    prev = ring
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('terrace_planter_lip', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(WHITE)
for p_ in me.polygons: p_.use_smooth = True
shrub = bpy.data.meshes.new('shrub'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(shrub); bm.free()
# planting in clumps, not a row (video t=1.0 / 4.0 / 9.5 crops: dense mounds round each palm group, gaps between)
def _hash(k, s=0.0): return (math.sin(k * 12.9898 + s * 78.233) * 43758.5453) % 1.0
TER_CLUMPS = [(0.92, 1.0), (1.22, 1.3), (1.62, 0.8), (1.98, 1.2), (2.38, 1.1), (2.70, 1.4), (3.05, 0.9), (3.28, 0.7)]   # (plan angle, size)
TER_PALMS = [(0.95, 0.70), (1.30, 0.92), (1.36, 0.66), (2.02, 0.82), (2.36, 0.95), (2.74, 0.74), (2.80, 0.88)]       # (plan angle, scale): 7 palms
sk_ = 0
for c, (tc, sz) in enumerate(TER_CLUMPS):
    for j in range(3 + int(3 * sz)):
        t = tc + (_hash(c * 7 + j) - 0.5) * 0.16 * sz
        q = shrink(plan_pt(t, TER), 0.6 + 1.6 * _hash(c * 7 + j, 1.0)); r = (0.45 + 0.6 * _hash(c * 7 + j, 2.0)) * (0.7 + 0.4 * sz)
        ob = bpy.data.objects.new(f'terrace_shrub_{sk_:02d}', shrub); bpy.context.collection.objects.link(ob); sk_ += 1
        ob.location = (q.x, q.y, zt0 + 0.9 + r * 0.45); ob.scale = (r * 1.15, r, r * 0.75)
if not shrub.materials: shrub.materials.append(GREEN)

# roof (T-006): sloped parapet rising to the south, planted deck, no drum
rp = plan(1.0, -0.2)
me = bpy.data.meshes.new('roof_parapet'); bm = bmesh.new()
lo = [bm.verts.new((q.x, q.y, top_z + shear(q.y, top_z))) for q in rp]
hi = [bm.verts.new((q.x, q.y, top_z + shear(q.y, top_z) + 1.2 + max(0.0, -q.y - 4) * 0.22)) for q in rp]
uvl = bm.loops.layers.uv.new('UVMap'); cum = [0.0]
for i in range(N): cum.append(cum[-1] + (rp[(i + 1) % N] - rp[i]).length)
for i in range(N):
    j = (i + 1) % N; f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    for lp, uv in zip(f.loops, ((cum[i], 0), (cum[i + 1], 0), (cum[i + 1], 1), (cum[i], 1))): lp[uvl].uv = uv
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('roof_parapet', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(WHITE)
DECK = mat('roof_deck', (0.62, 0.58, 0.52), 0.7)
deck = ring_mesh('roof_deck', [(top_z + 0.02, plan(1.0, -0.5)), (top_z + 0.12, plan(1.0, -0.5))]); deck.data.materials.append(DECK)
PLANT = mat('roof_planters', (0.08, 0.22, 0.06), 0.8)
me = bpy.data.meshes.new('roof_planters'); bm = bmesh.new()
for k in range(8):                       # separate rounded beds round the deck edge (f06/f07)
    t = 2 * PI * (k + 0.5) / 8; q = plan_pt(t, 1.0, -4.0)
    r = 2.0 + 0.6 * math.sin(3 * k)
    zb = top_z + shear(q.y, top_z) + 0.12
    ring_lo = [bm.verts.new((q.x + r * 1.6 * math.cos(a), q.y + r * math.sin(a), zb)) for a in [2 * PI * j / 16 for j in range(16)]]
    ring_hi = [bm.verts.new((v.co.x, v.co.y, zb + 0.7)) for v in ring_lo]
    for j in range(16): bm.faces.new((ring_lo[j], ring_lo[(j + 1) % 16], ring_hi[(j + 1) % 16], ring_hi[j]))
    bm.faces.new(ring_hi); bm.faces.new(ring_lo[::-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('roof_planters', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(PLANT)
# T-006 (facade f06/f07): glazed, lit roof pavilion (restaurant ring) with a white overhanging roof disc,
# and shrubs on the planter beds so the roof reads as a planted deck rather than a white cap
pz = top_z + shear(6.0, top_z) + 0.12
pv = ring_mesh('roof_pavilion_glass', [(pz, [Vector((1.5 + 8.0 * math.cos(a), 6.0 + 6.0 * math.sin(a))) for a in [2 * PI * j / 48 for j in range(48)]]),
                                       (pz + 4.2, [Vector((1.5 + 8.0 * math.cos(a), 6.0 + 6.0 * math.sin(a))) for a in [2 * PI * j / 48 for j in range(48)]])])
pv.data.materials.append(WARM)
rf = ring_mesh('roof_pavilion_roof', [(pz + 4.2, [Vector((1.5 + 9.6 * math.cos(a), 6.0 + 7.4 * math.sin(a))) for a in [2 * PI * j / 48 for j in range(48)]]),
                                      (pz + 4.6, [Vector((1.5 + 9.6 * math.cos(a), 6.0 + 7.4 * math.sin(a))) for a in [2 * PI * j / 48 for j in range(48)]])])
rf.data.materials.append(WHITE)
for k in range(8):
    t = 2 * PI * (k + 0.5) / 8; q = plan_pt(t, 1.0, -4.0); zb = top_z + shear(q.y, top_z) + 0.82
    for j in range(3):
        o = bpy.data.objects.new(f'roof_shrub_{k}_{j}', shrub); bpy.context.collection.objects.link(o)
        o.location = (q.x + (j - 1) * 1.4, q.y + 0.5 * math.sin(j + k), zb + 0.4); o.scale = (0.9, 0.9, 0.7)

# struts from the south roof edge up to the crown loop
for a in (PI * 0.15, PI * 0.85, PI * 1.25, PI * 1.75):
    e = crown_pt(a)
    s0 = Vector((e.x * 0.6, max(e.y, -HALF_LONG * belly(1.0) + 3), top_z + shear(e.y, top_z)))
    strap(f'crown_strut_{a:.2f}', [s0, (s0 + e) / 2, e], w=1.2)

# lobby band: glazed double-height floor
lb = ring_mesh('lobby_glass', [(PODIUM_H, plan(0, -BALCONY - 0.5)), (base_z, plan(0, -BALCONY - 0.5))])
lb.data.materials.append(mat('lobby_band_lit', (0.05, 0.04, 0.03), 0.12, emit=(1.0, 0.68, 0.38), estr=0.3))   # base9: lit double-height lobby
# round 6 (t=8 face-on deck): the double-height lobby reads as two lit glazed storeys split by a white mezzanine
# slab with a rounded nose, and dark mullions ~2.3 m apart (not a flat wall)
LOB_MID = PODIUM_H + LOBBY_H / 2
ob = ring_mesh('lobby_mezzanine', [(LOB_MID - 0.25, plan(0, -BALCONY + 0.1)), (LOB_MID + 0.25, plan(0, -BALCONY + 0.1))]); ob.data.materials.append(WHITE)
_lp = plan(0, -BALCONY - 0.42); _ll = [0.0]
for a_, b_ in zip(_lp, _lp[1:] + _lp[:1]): _ll.append(_ll[-1] + (b_ - a_).length)
me = bpy.data.meshes.new('lobby_mullions'); bm = bmesh.new(); _nm = int(_ll[-1] / 2.3)
for k in range(_nm):
    s_ = _ll[-1] * k / _nm; i = max(j for j in range(len(_lp)) if _ll[j] <= s_); a_, b_ = _lp[i], _lp[(i + 1) % len(_lp)]
    c_ = a_.lerp(b_, (s_ - _ll[i]) / max(1e-6, _ll[i + 1] - _ll[i])); d_ = (b_ - a_).normalized(); n_ = Vector((d_.y, -d_.x))
    v = [bm.verts.new((c_.x + d_.x * qx * 0.09 + n_.x * qy * 0.14, c_.y + d_.y * qx * 0.09 + n_.y * qy * 0.14, z_))
         for z_ in (PODIUM_H, base_z) for qx, qy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for q in range(4): bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('lobby_mullions', me); bpy.context.collection.objects.link(ob)
ob.data.materials.append(mat('lobby_mullion', (0.03, 0.03, 0.035), 0.4))

# ---- podium: full rebuild from base1/base5/base9 (physical model) and facade f02/f08/f13/f14 ----
SCREEN = mat('podium_screen', (0.30, 0.19, 0.10), 0.45, 0.4, emit=(1.0, 0.6, 0.3), estr=0.25)
MEDAL  = mat('medallion', (0.62, 0.44, 0.24), 0.3, 0.9)
LOBBY  = mat('lobby_glass', (0.05, 0.04, 0.03), 0.12, emit=(1.0, 0.68, 0.38), estr=0.35)
WATER  = mat('pool', (0.05, 0.55, 0.6), 0.05, emit=(0.1, 0.7, 0.75), estr=1.2)
FIN    = mat('dark_fin', (0.03, 0.03, 0.035), 0.4)
PX, PY = 27.5, 37.5        # half extents of the straight faces (T-008: south end pulled in ~7 m)
PS = PY - 3.5              # T-008 round 3: south face a further 3.5 m in (base9 overlay)
POD_DY = 3.5               # T-008/T-009: podium centre sits north of the tower axis
# Plan traced as a control polygon (CCW, metres, before POD_DY). West face (-x) is the front:
# straight from the south corner, then the S: a concave tuck and a convex rounded NW nose (base5/base9).
# Round 5b (solved camera on the NW close-up, S-independent points): the tuck is a notch on the NORTH face just east of
# the corner (~(-24, PY-3)), the nose is the rounded NW corner itself, standing ~1 m proud of the west face.
# Round 5c: left of the notch the north face is a second convex lobe (~3 m proud, apex x ~-13) that every band follows.
POD_CTRL = [(-18, -PS), (0, -PS), (18, -PS), (PX - 2.5, -PS + 4.5), (PX, -PS + 12), (PX, 0), (PX, PY - 10),
            (PX - 2.5, PY - 3), (18, PY), (4, PY), (-5, PY + 1.4), (-13, PY + 2.8), (-19.5, PY + 1.6), (-23.6, PY - 2.4),
            (-26.6, PY - 3.2), (-PX - 1.0, PY - 5.6), (-PX - 0.4, PY - 9.8), (-PX, PY - 16), (-PX, PY - 27), (-PX, -10),
            (-PX, -PS + 12), (-PX + 2.5, -PS + 4.5)]

def _closed_catmull(ctrl, n):
    P = [Vector((x, y, 0)) for x, y in ctrl]
    return [q.to_2d() for q in catmull(P, n, closed=True)]
_dense = _closed_catmull(POD_CTRL, 40)
_cum = [0.0]
for a, b in zip(_dense, _dense[1:] + _dense[:1]): _cum.append(_cum[-1] + (b - a).length)
POD_LEN = _cum[-1]

def pod_pt(t, inflate=0.0, wave=1.0):
    """Podium edge at arc parameter t (0..2pi round the perimeter), offset outwards by inflate."""
    s_ = (t % (2 * math.pi)) / (2 * math.pi) * POD_LEN
    lo, hi = 0, len(_dense)
    while hi - lo > 1:
        m = (lo + hi) // 2
        if _cum[m] <= s_: lo = m
        else: hi = m
    a, b = _dense[lo % len(_dense)], _dense[(lo + 1) % len(_dense)]
    f = (s_ - _cum[lo]) / max(1e-6, _cum[lo + 1] - _cum[lo])
    p = a.lerp(b, f); d = (b - a).normalized(); n = Vector((d.y, -d.x))
    return Vector((p.x + n.x * inflate, p.y + n.y * inflate + POD_DY))

def pod_t_near(x, y):
    return min((2 * math.pi * i / 720 for i in range(720)), key=lambda t: (pod_pt(t) - Vector((x, y + POD_DY))).length)

def pod_plan(inflate=0.0, wave=1.0):
    return [pod_pt(2 * math.pi * i / N, inflate) for i in range(N)]

def perim_ts(spacing, inflate=0.0):
    n = max(4, int(POD_LEN / spacing))
    return [2 * math.pi * i / n for i in range(n)]

T_NOSE = pod_t_near(-PX - 1.0, PY - 5.6)
def nose_w(t, width=0.35):
    d = (t - T_NOSE + math.pi) % (2 * math.pi) - math.pi
    return math.exp(-(d / width) ** 2)

M_PER_T = POD_LEN / (2 * math.pi)
T_LIP = pod_t_near(14.0, PY)           # round 7: the band-0 cantilever is at the NE end of the north face (t=0 north view; t=5 close-up left edge under cam5b and cam5c)
def lip_w(t, north=8.0, south=6.0):
    """Cantilever window round the NW corner: long tail onto the north face, short towards the tuck/pier 0."""
    d = ((t - T_LIP + math.pi) % (2 * math.pi) - math.pi) * M_PER_T     # metres; + = towards the west face
    return math.exp(-(d / (south if d > 0 else north)) ** 2)
def band_mesh(name, zfun, profile, material, n=N, u_panels=None, extra=None):
    """Lofted band round the podium: profile = [(inflate, dz)], z per point = zfun(t) + dz.
    extra(t): additional outward offset (m) for every row that is not a tie-back row (inflate <= -1.9)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    ts = [2 * math.pi * i / n for i in range(n)]; ex = [extra(t) if extra else 0.0 for t in ts]
    for inf, dz in profile:
        rows.append([bm.verts.new((*pod_pt(t, inf + (e if inf > -1.9 else 0.0)), zfun(t) + dz)) for t, e in zip(ts, ex)])
    # UVs: U = panels round the perimeter (u_panels per lap, 0-1 per panel), V = 0..1 up the profile
    uvl = bm.loops.layers.uv.new('UVMap'); nr = max(1, len(rows) - 1); up = u_panels or POD_LEN
    for r, (A, B) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((A[i], A[j], B[j], B[i]))
            for lp, (u, v) in zip(f.loops, ((i / n, r / nr), ((i + 1) / n, r / nr), ((i + 1) / n, (r + 1) / nr), (i / n, (r + 1) / nr))):
                lp[uvl].uv = (u * up, v)
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    ob.data.materials.append(material); return ob

GROUND_H, FLOOR_P, N_SCREEN = 10.6, 2.85, 4  # round 6 (t=8 face-on west, column profile): band-0 centre 11.0 m, pitch 2.85 m
N_PANEL = max(4, int(POD_LEN / 2.0))   # medallion screen panels per lap (~2 m each)
BAND_T, BAND_OUT = 0.8, 1.6  # round 5 (NW close-up): band ~27 % of the 3 m screen-floor pitch, half-round nose
_r = BAND_T / 2
NOSE = [(BAND_OUT - _r + _r * math.cos(a), _r + _r * math.sin(a)) for a in [math.pi * (k / 8 - 0.5) for k in range(9)]]
NOSE = [(-2.0, 0.0)] + NOSE + [(-2.0, BAND_T)]          # half-round band nose, tied back to the floor plate
LIP_OUT = 3.2               # first band cantilevers ~3 m beyond the stack at the NW corner
GF_RECESS = 3.0             # and the ground-floor glass steps back under it (slim white columns at the lip)
def band_ripple(k):
    """Band k (1..top) is not parallel to its neighbours: a small, band-specific bulge round the corner."""
    A = (0.0, 0.55, -0.35, 0.7, 0.25, 0.45)[k]; ph = 0.05 * (k - 2)
    return lambda t: A * nose_w(t - ph, 0.3) + 0.35 * A * lip_w(t)

# plinth and entrance steps
band_mesh('podium_plinth', lambda t: 0.0, [(2.5, 0.0), (2.5, 0.45), (-3, 0.45)], WHITE)
T_ENT = pod_t_near(-PX, -6.0)
for k in range(3):
    p = pod_pt(T_ENT, 2.5 + 1.2 * (3 - k))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, 0.15 * k + 0.075))
    c = bpy.context.object; c.name = f'entrance_step_{k}'; c.scale = (1.2, 16.0 - 2 * k, 0.15); c.data.materials.append(WHITE)

# ground floor (base5/base9): tall warm glass close behind the band line; big dark piers that flare
# (a cove, vertical at the pier face, flat at the crown) into shallow arches edged by a thin white rim;
# the arch crown sits just under the first white band. The lowest band sweeps down at the NW nose.
SWEEP = 0.9                # round 6 (t=5 close-up, t=8 face-on): band 0 dips ~1 m at the NW nose, not 2.2
z_gf = lambda t: GROUND_H - SWEEP * nose_w(t)
ob = band_mesh('podium_ground_glass', lambda t: 0.45, [(-0.9, 0.0), (-0.9, GROUND_H - 0.45)], LOBBY, n=N * 2, extra=lambda t: -GF_RECESS * lip_w(t))
BAY = 15.0                 # piers on the east/south/north faces
# T-012 (base9): the west face reads as 3 tall arched glazed bays on the straight face plus the nose bay.
# Pier y (plan, before POD_DY) traced from base9 crop x 460 / 800 / 972 (x 255 = nose, 1125 = SW corner).
W_PIERS = [pod_t_near(-PX, y) for y in (13.3, -24.9)]   # round 6 (t=8 face-on): 2 piers, a 39 m shallow arch between them, a corner arch south
def _on_west(t): q = pod_pt(t); return q.x < -PX + 1.5 and -PY + 6 < q.y - POD_DY < PY - 12
# round 7: no dark piers or arches off the west face (t=0: the north face is glass with white columns; the east and
# south faces never show in the turntable, facade p.10 shows plain glazing). One pier closes the corner arch on the south.
SW_PIER = pod_t_near(-15.8, -PS)
cols = sorted(W_PIERS + [SW_PIER])
PIER_W = 3.0               # round 6 (t=8): dark piers 27-33 px at 10 px/m
FLARE_H, FLARE_L = 3.6, 4.6   # the pier flares into the arch: cove drop below the crown and its reach along the span
RIM_H, RIM_OUT = 0.4, 0.45    # thin white arch rim (archivolt) and its projection
for i, t in enumerate(cols):
    p, q = pod_pt(t, 0.3), pod_pt(t, -1.6); mid = (p + q) / 2; v = p - q; top = z_gf(t)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(mid.x, mid.y, (0.45 + top) / 2))
    f = bpy.context.object; f.name = f'podium_pier_{i:02d}'; f.scale = (v.length, PIER_W, top - 0.45)
    f.rotation_euler = (0, 0, math.atan2(v.y, v.x)); f.data.materials.append(FIN)
def arch_z(d, top, L=FLARE_L, H=FLARE_H):
    """Soffit height d metres from the pier face: quarter-ellipse cove from (top - H) up to the crown over reach L."""
    if d >= L: return top - RIM_H
    x = 1 - max(d, 0.0) / L
    return top - RIM_H - H * (1 - math.sqrt(max(0.0, 1 - x * x)))
# round 6 (t=8 face-on): the long west arch springs ~3 m above the ground at the north pier and rises over ~12 m
# to a flat crown; its south end drops short and steep into pier 2. The corner arch is a near-quarter circle.
def arch_flare(t0, t1, span):
    if span > 30: return (12.0, 7.0), (1.6, 3.5)
    if t0 == W_PIERS[1]: return (4.0, 6.5), (FLARE_L, FLARE_H)
    return (FLARE_L, FLARE_H), (FLARE_L, FLARE_H)
sp = bpy.data.meshes.new('podium_spandrels'); bs = bmesh.new()
rm = bpy.data.meshes.new('podium_arch_rims'); br = bmesh.new()
def _sweep(bm, secs):
    for A, B in zip(secs, secs[1:]):
        for k in range(4): bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    bm.faces.new(secs[0][::-1]); bm.faces.new(secs[-1])
for t0, t1 in zip(cols, cols[1:] + cols[:1]):
    dt = (t1 - t0) % (2 * math.pi); span = dt * M_PER_T
    if span > 44 or nose_w(t0 + dt / 2) > 0.3 or lip_w(t0 + dt / 2) > 0.3: continue
    s_sec, r_sec = [], []; F0, F1 = arch_flare(t0, t1, span)
    for j in range(97):
        s = PIER_W / 2 + (span - PIER_W) * j / 96; t = t0 + dt * s / span
        top = z_gf(t); zb = arch_z(s - PIER_W / 2, top, *F0) if s < span / 2 else arch_z(span - s - PIER_W / 2, top, *F1)
        po, pr, pb = pod_pt(t, 0.25), pod_pt(t, RIM_OUT), pod_pt(t, -0.8)
        s_sec.append([bs.verts.new((po.x, po.y, zb + RIM_H)), bs.verts.new((po.x, po.y, top)),
                      bs.verts.new((pb.x, pb.y, top)), bs.verts.new((pb.x, pb.y, zb + RIM_H))])
        r_sec.append([br.verts.new((pr.x, pr.y, zb)), br.verts.new((pr.x, pr.y, zb + RIM_H)),
                      br.verts.new((pb.x, pb.y, zb + RIM_H)), br.verts.new((pb.x, pb.y, zb))])
    _sweep(bs, s_sec); _sweep(br, r_sec)
    if span > 30:   # round 7 (t=8 face-on): a flat-roofed glass box fills the south 2/3 of the long arch, standing proud of the rim
        GB = bpy.data.meshes.new('podium_arch_glassbox'); bg = bmesh.new(); gsec, fsec = [], []
        for j in range(41):
            s = PIER_W / 2 + (span - PIER_W) * (0.333 + 0.654 * j / 40); t = t0 + dt * s / span
            zt = z_gf(t) - RIM_H - 0.75; a_, b_ = pod_pt(t, -0.9), pod_pt(t, 1.3)
            gsec.append([bg.verts.new((a_.x, a_.y, 0.45)), bg.verts.new((b_.x, b_.y, 0.45)), bg.verts.new((b_.x, b_.y, zt)), bg.verts.new((a_.x, a_.y, zt))])
            fsec.append([bg.verts.new((a_.x, a_.y, zt)), bg.verts.new((b_.x + 0.0, b_.y, zt)), bg.verts.new((b_.x, b_.y, zt + 0.3)), bg.verts.new((a_.x, a_.y, zt + 0.3))])
        _sweep(bg, gsec); nglass = len(bg.faces); _sweep(bg, fsec)
        for f_ in list(bg.faces)[nglass:]: f_.material_index = 1
        bmesh.ops.recalc_face_normals(bg, faces=bg.faces); bg.to_mesh(GB); bg.free()
        ob = bpy.data.objects.new('podium_arch_glassbox', GB); bpy.context.collection.objects.link(ob); GB.materials.append(LOBBY); GB.materials.append(WHITE)
        me = bpy.data.meshes.new('podium_arch_glassbox_mullions'); bm = bmesh.new()
        for j in range(14):     # 3.3 m bays, heavier posts at the 1/3 points (t=8)
            s = PIER_W / 2 + (span - PIER_W) * (0.333 + 0.654 * j / 13); t = t0 + dt * s / span; zt = z_gf(t) - RIM_H - 0.75
            c_ = pod_pt(t, 1.33); d_ = (pod_pt(t + 0.002) - pod_pt(t - 0.002)).normalized(); n_ = Vector((d_.y, -d_.x)); w_ = 0.22 if j in (0, 6, 13) else 0.09
            v = [bm.verts.new((c_.x + d_.x * qx * w_ + n_.x * qy * 0.08, c_.y + d_.y * qx * w_ + n_.y * qy * 0.08, z_)) for z_ in (0.45, zt) for qx, qy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for q in range(4): bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
        bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('podium_arch_glassbox_mullions', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(FIN)
for bm_, me_, nm, mt in ((bs, sp, 'podium_spandrels', FIN), (br, rm, 'podium_arch_rims', WHITE)):
    bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(me_); bm_.free()
    ob = bpy.data.objects.new(nm, me_); bpy.context.collection.objects.link(ob); ob.data.materials.append(mt)
    for p_ in me_.polygons: p_.use_smooth = True
# dark mullion fins in the tall ground-floor glazing, every ~2.6 m round the perimeter
me = bpy.data.meshes.new('podium_fins'); bm = bmesh.new()
for t in perim_ts(3.3):
    fi = -0.75 - GF_RECESS * lip_w(t)
    a, b = pod_pt(t - 0.002, fi), pod_pt(t + 0.002, fi); d_ = (b - a).normalized(); n_ = Vector((d_.y, -d_.x))
    c_ = pod_pt(t, fi)
    v = [bm.verts.new((c_.x + d_.x * sx * 0.08 + n_.x * sy * 0.18, c_.y + d_.y * sx * 0.08 + n_.y * sy * 0.18, z_))
         for z_ in (0.45, z_gf(t)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for q in range(4): bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('podium_fins', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(FIN)
# round 6 (t=5 close-up, t=8, t=0): a slim dark column (~1.2 m) at the tuck, where the nose-bay glass meets the north face
_tq, _tn = pod_pt(pod_t_near(-24.4, PY - 3.0), -0.6), pod_pt(pod_t_near(-24.4, PY - 3.0) + 0.01) - pod_pt(pod_t_near(-24.4, PY - 3.0) - 0.01)
bpy.ops.mesh.primitive_cube_add(size=1, location=(_tq.x, _tq.y, (0.45 + z_gf(pod_t_near(-24.4, PY - 3.0))) / 2))
c = bpy.context.object; c.name = 'podium_tuck_column'; c.scale = (1.2, 0.9, z_gf(pod_t_near(-24.4, PY - 3.0)) - 0.45)
c.rotation_euler = (0, 0, math.atan2(_tn.y, _tn.x)); c.data.materials.append(FIN)
# NW corner (round 5 close-up): slim white columns under the cantilevered first band, ahead of the recessed glass
# round 7 (t=0 north view): 2 white round columns (~1.0 m) on the north face, one under the NE lip, one ~3/4 along;
# and 2 slim dark mullion piers (~0.6 m) between them
_lc = [pod_t_near(x_, PY) for x_ in (11.0, -12.0)]
for i, x_ in enumerate((6.0, -17.0)):
    t = pod_t_near(x_, PY); q = pod_pt(t, -0.7); d_ = pod_pt(t + 0.01) - pod_pt(t - 0.01)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(q.x, q.y, (0.45 + z_gf(t)) / 2))
    c = bpy.context.object; c.name = f'podium_north_mullion_{i}'; c.scale = (0.6, 0.6, z_gf(t) - 0.45)
    c.rotation_euler = (0, 0, math.atan2(d_.y, d_.x)); c.data.materials.append(FIN)
for i, t in enumerate(_lc):
    q = pod_pt(t, max(0.3, BAND_OUT + LIP_OUT * lip_w(t) - 1.4))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=z_gf(t) - 0.45, location=(q.x, q.y, (z_gf(t) + 0.45) / 2))
    c = bpy.context.object; c.name = f'podium_lip_column_{i:02d}'; c.data.materials.append(WHITE)
# entrance canopy: a D-shaped white plate cantilevered off the glass over the west entrance (base9 middle bay)
CAN_Z, CAN_W, CAN_D = 4.4, 7.5, 4.5
e0 = pod_pt(T_ENT, -0.9); ed = (pod_pt(T_ENT + 0.01) - pod_pt(T_ENT - 0.01)).normalized(); en = Vector((ed.y, -ed.x))
if en.dot(e0 - Vector((0, POD_DY))) < 0: en = -en
can = [e0 + ed * (CAN_W * math.cos(a)) + en * (CAN_D * math.sin(a)) for a in [math.pi * j / 40 for j in range(41)]]
# round 6: the physical model has no entrance canopy (t=8 face-on west): none built

# banded floors: lowest band follows the nose sweep, then four bronze-screen floors with bulging faces
z = GROUND_H
# Round 5 (NW close-up): the first band is the strongest element; it cantilevers ~3 m out round the NW corner.
# Screen floors: flat bronze screens set back behind the bands, fronted by fine vertical slats.
band_mesh('podium_slab_0', z_gf, NOSE, WHITE, n=N * 2, extra=lambda t: LIP_OUT * lip_w(t))
SCREEN_IN = 0.2               # screens ~1.4 m behind the band nose (close-up: bands proud, screens clearly visible)
SLATS = []
for k in range(N_SCREEN):
    z0 = z + BAND_T
    sweep = (lambda t, k=k: -SWEEP * nose_w(t) * (1 - k / N_SCREEN) * (1.0 if k == 0 else 0.0))
    rp_lo, rp_hi = band_ripple(k), band_ripple(k + 1)
    sx = (lambda t, a=rp_lo, b=rp_hi: 0.5 * (a(t) + b(t)))
    band_mesh(f'podium_screen_{k}', lambda t, z0=z0, sw=sweep: z0 + sw(t), [(SCREEN_IN, 0.0), (SCREEN_IN, FLOOR_P - BAND_T)], SCREEN,
              n=N_PANEL * 4, u_panels=N_PANEL, extra=sx)
    SLATS.append((z0, sweep, sx))
    z += FLOOR_P
    if k < N_SCREEN - 1:
        band_mesh(f'podium_slab_{k + 1}', lambda t, z=z: z, NOSE, WHITE, extra=band_ripple(k + 1))
# vertical bronze slats in front of the screens, every ~0.45 m (fine vertical lines in the close-up)
me = bpy.data.meshes.new('podium_slats'); bm = bmesh.new()
for z0, sw, sx in SLATS:
    for t in perim_ts(0.45):
        e = sx(t); a, b = pod_pt(t - 0.001, SCREEN_IN + e), pod_pt(t + 0.001, SCREEN_IN + e); d_ = (b - a).normalized(); n_ = Vector((d_.y, -d_.x))
        c_ = pod_pt(t, SCREEN_IN + 0.12 + e); zb = z0 + sw(t)
        v = [bm.verts.new((c_.x + d_.x * qx * 0.03 + n_.x * qy * 0.12, c_.y + d_.y * qx * 0.03 + n_.y * qy * 0.12, z_))
             for z_ in (zb, zb + FLOOR_P - BAND_T) for qx, qy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in range(4): bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('podium_slats', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(MEDAL)
# medallion panels on the screen floors: instanced relief discs (linked duplicates)
med = bpy.data.meshes.new('medallion'); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.7, radius2=0.6, depth=0.1)
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
bm.to_mesh(med); bm.free(); med.materials.append(MEDAL)
bm = bmesh.new(); src = bmesh.new(); src.from_mesh(med)
for k in range(N_SCREEN):
    zc = GROUND_H + BAND_T + k * FLOOR_P + (FLOOR_P - BAND_T) / 2
    for t in [2 * math.pi * (i + 0.5) / N_PANEL for i in range(N_PANEL)]:
        if pod_pt(t).x < PX - 4: continue     # round 5c: physical model shows slats on the west and north; medallions on the east face only
        p = pod_pt(t, SCREEN_IN + 0.25); d = pod_pt(t + 0.01) - pod_pt(t - 0.01)
        M = Matrix.Translation((p.x, p.y, zc)) @ Matrix.Rotation(math.atan2(-d.x, d.y), 4, 'Z')
        vm = {v: bm.verts.new(M @ v.co) for v in src.verts}
        for f in src.faces: bm.faces.new([vm[v] for v in f.verts])
src.free(); mm = bpy.data.meshes.new('podium_medallions'); bm.to_mesh(mm); bm.free(); mm.materials.append(MEDAL)
ob = bpy.data.objects.new('podium_medallions', mm); bpy.context.collection.objects.link(ob)
band_mesh('podium_slab_top', lambda t, z=z: z, NOSE, WHITE, extra=band_ripple(4))
BAL = mat('glass_balustrade', (0.6, 0.7, 0.75), 0.05, 0.0); BAL.blend_method = 'BLEND' if hasattr(BAL, 'blend_method') else None
BAL.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.35
TOP_Z0 = z + BAND_T
ob = band_mesh('podium_glass_top', lambda t: TOP_Z0, [(-2.5, 0.0), (-2.5, PODIUM_H - BAND_T - TOP_Z0)], LOBBY, extra=lambda t: band_ripple(4)(t))
# top floor: glass balustrade with a thin white handrail on the white band (close-up: clear, not a solid upstand)
band_mesh('podium_top_glass_rail', lambda t: TOP_Z0, [(BAND_OUT - 0.5, 0.0), (BAND_OUT - 0.5, 1.05)], BAL, extra=band_ripple(4))
band_mesh('podium_balustrade', lambda t: TOP_Z0, [(BAND_OUT - 0.45, 1.05), (BAND_OUT - 0.45, 1.12), (BAND_OUT - 0.55, 1.12), (BAND_OUT - 0.55, 1.05)], WHITE, extra=band_ripple(4))
# inner rows only 3 m in (an inward offset of 30 m folded through the NW nose and threw a sheet out past the north edge); podium_deck closes the middle
band_mesh('podium_roof', lambda t: PODIUM_H - BAND_T, [(-3, 0.0)] + NOSE[1:-1] + [(-3, BAND_T)], WHITE, extra=band_ripple(5))

# ---- podium roof deck (T-002, base5/base9) ----
# White rounded parapet rim round the deck, dropped to a vanishing edge along the pool; a free-form
# turquoise pool hugging the north-west S-corner (nose + tuck + top of the west face) with a white coping
# on its inner edge; a warm deck with a light line at the parapet foot; palms in planters along the west
# and north edges and round the pool. The set-back glazed top floor and its white balustrade are above.
DECK_Z = PODIUM_H + 0.03
POOL_T0, POOL_T1 = pod_t_near(5.0, PY), pod_t_near(-PX, 16.3)   # round 6 (t=8 face-on): pool ends 26 % of the way down the west face (starts over the north lobe)
POOL_DT = (POOL_T1 - POOL_T0) % (2 * math.pi)
def pool_u(t):
    d = (t - POOL_T0) % (2 * math.pi); return d / POOL_DT if d <= POOL_DT else None
def pool_mask(t, ramp=0.06):
    u = pool_u(t)
    if u is None: return 0.0
    e = min(u, 1 - u) / ramp; e = min(1.0, e); return e * e * (3 - 2 * e)
def loft_perim(name, n, prof, material, closed_prof=True):
    """Closed loft round the podium; prof(t) -> [(inflate, z)], one section per perimeter sample."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); secs = []
    for i in range(n):
        t = 2 * math.pi * i / n
        secs.append([bm.verts.new((*pod_pt(t, inf), z_)) for inf, z_ in prof(t)])
    m = len(secs[0])
    for i in range(n):
        A, B = secs[i], secs[(i + 1) % n]
        for k in range(m if closed_prof else m - 1):
            bm.faces.new((A[k], A[(k + 1) % m], B[(k + 1) % m], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p_ in me.polygons: p_.use_smooth = True
    ob.data.materials.append(material); return ob
# Round 5 (NW close-up): no solid parapet. The roof edge is the white half-round rim (podium_roof) with a
# clear glass balustrade and a thin white handrail on it; the pool water runs right up to the glass.
VANISH_H = 0.25
RIM_IN = BAND_OUT - 0.45
loft_perim('podium_roof_glass', N * 2, lambda t: [(RIM_IN + band_ripple(5)(t), PODIUM_H), (RIM_IN + band_ripple(5)(t), PODIUM_H + 1.1)], BAL, closed_prof=False)
loft_perim('podium_roof_handrail', N * 2, lambda t: [(RIM_IN + 0.05 + band_ripple(5)(t), PODIUM_H + 1.1), (RIM_IN + 0.05 + band_ripple(5)(t), PODIUM_H + 1.17),
                                                    (RIM_IN - 0.05 + band_ripple(5)(t), PODIUM_H + 1.17), (RIM_IN - 0.05 + band_ripple(5)(t), PODIUM_H + 1.1)], WHITE)
ob = ring_mesh('podium_deck', [(PODIUM_H, pod_plan(0.2)), (DECK_Z, pod_plan(0.2))]); ob.data.materials.append(DECK)
DECKLIGHT = mat('deck_light', (1, 0.8, 0.5), 0.5, emit=(1.0, 0.72, 0.4), estr=4.0)
loft_perim('podium_deck_light', N * 2, lambda t: [(RIM_IN - 0.6 + band_ripple(5)(t), DECK_Z + 0.01), (RIM_IN - 0.3 + band_ripple(5)(t), DECK_Z + 0.01)], DECKLIGHT, closed_prof=False)

# pool: outer edge spills over the lowered rim (infinity edge); inner edge free-form, kept clear of the tower lobby
POOL_WMAX = 11.0
POOL_Z = PODIUM_H + VANISH_H + 0.03
_pt = [POOL_T0 + POOL_DT * j / 72 for j in range(73)]
_outer = [pod_pt(t, RIM_IN - 0.12 + band_ripple(5)(t)) for t in _pt]     # water to the glass edge
_inner = []
for j, t in enumerate(_pt):
    u = j / 72
    w = POOL_WMAX * math.sin(math.pi * u) ** 0.45 * (1 + 0.22 * math.sin(2 * math.pi * 1.5 * u + 0.4)) + 0.4
    q = pod_pt(t, RIM_IN - 0.12 - w)
    if q.y < 30.0 and q.x > -18.5: q = Vector((-18.5, q.y))            # lobby glass at x ~ -15.5
    if q.y >= 30.0 and q.x > -18.5 and q.y < 32.5: q = Vector((q.x, 32.5)) # clear of the north lobes
    _inner.append(q)
for _ in range(6):
    _inner = [_inner[0]] + [(_inner[i - 1] + 2 * _inner[i] + _inner[i + 1]) / 4 for i in range(1, len(_inner) - 1)] + [_inner[-1]]
POOL_POLY = _outer + _inner[::-1]
POOL_C = sum(POOL_POLY, Vector((0, 0))) / len(POOL_POLY)
ob = ring_mesh('podium_pool', [(DECK_Z, POOL_POLY), (POOL_Z, POOL_POLY)]); ob.data.materials.append(WATER)
me = bpy.data.meshes.new('podium_pool_coping'); bm = bmesh.new(); secs = []; COPE_N = []
for i, q in enumerate(_inner):
    a_, b_ = _inner[max(i - 1, 0)], _inner[min(i + 1, len(_inner) - 1)]; d_ = (b_ - a_).normalized(); n_ = Vector((-d_.y, d_.x))
    if _inside(q + n_ * 0.4, POOL_POLY): n_ = -n_   # n_ points away from the water
    o_, i_ = q + n_ * 0.65, q - n_ * 0.05; COPE_N.append(n_)
    secs.append([bm.verts.new((i_.x, i_.y, DECK_Z)), bm.verts.new((i_.x, i_.y, POOL_Z + 0.12)),
                 bm.verts.new((o_.x, o_.y, POOL_Z + 0.12)), bm.verts.new((o_.x, o_.y, DECK_Z))])
for A, B in zip(secs, secs[1:]):
    for k in range(4): bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
bm.faces.new(secs[0][::-1]); bm.faces.new(secs[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('podium_pool_coping', me); bpy.context.collection.objects.link(ob); ob.data.materials.append(WHITE)

# palm: tapered, slightly leaning trunk and 9 arching V-folded fronds (one mesh, two material slots)
TRUNK = mat('palm_trunk', (0.35, 0.27, 0.18), 0.8)
def palm_mesh(name, h=5.6, nf=9, fl=3.1):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for k in range(7):
        u = k / 6; r = 0.26 - 0.11 * u; cx = 0.4 * u * u
        rings.append([bm.verts.new((cx + r * math.cos(a), r * math.sin(a), h * u)) for a in [2 * PI * j / 7 for j in range(7)]])
    for A, B in zip(rings, rings[1:]):
        for j in range(7): bm.faces.new((A[j], A[(j + 1) % 7], B[(j + 1) % 7], B[j]))
    nt = len(bm.faces); top = Vector((0.4, 0.0, h))
    for f in range(nf):
        a = 2 * PI * f / nf + 0.3 * math.sin(f * 1.7); d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0))
        rise = 0.6 + 0.35 * math.sin(f * 2.3); prev = None
        for k in range(7):
            u = k / 6; c = top + d * (fl * u) + Vector((0, 0, rise * math.sin(PI * u) - 1.7 * u * u))
            w = 0.5 * math.sin(PI * min(1.0, u * 1.1)) + 0.03
            ring = [bm.verts.new(c - sd * w - Vector((0, 0, 0.15 * w))), bm.verts.new(c + Vector((0, 0, 0.06))), bm.verts.new(c + sd * w - Vector((0, 0, 0.15 * w)))]
            if prev:
                bm.faces.new((prev[0], prev[1], ring[1], ring[0])); bm.faces.new((prev[1], prev[2], ring[2], ring[1]))
            prev = ring
    for fc in bm.faces[nt:]: fc.material_index = 1
    bm.to_mesh(me); bm.free(); me.materials.append(TRUNK); me.materials.append(GREEN)
    for p_ in me.polygons: p_.use_smooth = True
    return me
palm = palm_mesh('palm')
def in_pool(q, grow=1.6):
    if _inside(q, POOL_POLY): return True
    return min((q - v).length for v in POOL_POLY) < grow
# Round 5b count (NW close-up + base5): 4 deck palms + 1 on the pool island = 5 on the podium roof.
# Left rim (north edge, east of the pool), small one at the back middle, one behind the pool, one at the back right.
PALMS = [pod_pt(pod_t_near(9.0, PY), -1.4)]
for u, off in ((0.2, 2.2), (0.38, 2.0), (0.86, 2.2)):
    j_ = int(u * 72); PALMS.append(_inner[j_] + COPE_N[j_] * off)
# round 6 (t=8 face-on west deck): a row of 12 palms just inside the west rim, from the pool's south end to the
# SW corner (4.2 m apart), plus one at the back of the SW corner on the south deck
ROW_PALMS = [pod_pt(pod_t_near(-PX, 16.0 - 46.0 * k / 11), -1.7) for k in range(12)]
PALMS += ROW_PALMS + [pod_pt(pod_t_near(-16.0, -PS), -1.6)]
# round planter islands in the pool, each with a palm (close-up: palms stand in / at the edge of the pool on the corner)
ISLANDS = []
for u, r_ in ((0.52, 1.7),):                              # one palm island at the front of the pool
    j_ = int(u * 72); c_ = _outer[j_].lerp(_inner[j_], 0.45); ISLANDS.append((c_, r_))
    circ = [Vector((c_.x + r_ * math.cos(a), c_.y + r_ * math.sin(a))) for a in [2 * PI * i / 32 for i in range(32)]]
    ob = ring_mesh(f'podium_pool_island_{len(ISLANDS)}', [(DECK_Z, circ), (POOL_Z + 0.35, circ)]); ob.data.materials.append(WHITE)
    circ2 = [Vector((c_.x + (r_ - 0.2) * math.cos(a), c_.y + (r_ - 0.2) * math.sin(a))) for a in [2 * PI * i / 32 for i in range(32)]]
    ob = ring_mesh(f'podium_pool_island_soil_{len(ISLANDS)}', [(POOL_Z + 0.35, circ2), (POOL_Z + 0.4, circ2)]); ob.data.materials.append(GREEN)
for k, (c_, r_) in enumerate(ISLANDS):
    ob = bpy.data.objects.new(f'podium_palm_island_{k}', palm); bpy.context.collection.objects.link(ob)
    ob.location = (c_.x, c_.y, POOL_Z + 0.4); ob.rotation_euler = (0, 0, 0.7 + 2.1 * k); ob.scale = (1.05, 1.05, 1.1)
for k, q in enumerate(PALMS):
    ob = bpy.data.objects.new(f'podium_palm_{k:02d}', palm); bpy.context.collection.objects.link(ob)
    ob.location = (q.x, q.y, DECK_Z + 0.5); ob.rotation_euler = (0, 0, 1.9 * k); s_ = 0.9 + 0.15 * math.sin(2.7 * k); ob.scale = (s_, s_, s_)
# sky-terrace palms in the planter (T-001): reference shows palms reading above the planter lip
for j, (t, sc_) in enumerate(TER_PALMS):           # 7 palms in the clumps, mixed heights, slight lean
    q = shrink(plan_pt(t, TER), 1.1 + 0.9 * _hash(j, 3.0))
    ob = bpy.data.objects.new(f'terrace_palm_{j:02d}', palm); bpy.context.collection.objects.link(ob)
    ob.location = (q.x, q.y, zt0 + 0.9); ob.rotation_euler = (0.08 * math.sin(5 * j), 0.08 * math.cos(3 * j), 2.3 * j); ob.scale = (sc_, sc_, sc_)

# ---- site (T-016): pavement plot, road loop, kerbed lawn islands, entrance fountain ----
PAVE = mat('pavement', (0.55, 0.52, 0.48), 0.8); ROAD = mat('asphalt', (0.07, 0.07, 0.075), 0.9)
def rrect(hx, hy, r, cx=0.0, cy=0.0, n=64):
    pts = []
    for q in range(4):
        sx, sy = (1, 1, -1, -1)[q], (1, -1, -1, 1)[q]
        a0 = (0.5 * math.pi, 0.0, -0.5 * math.pi, math.pi)[q]
        for j in range(n // 4):
            a = a0 - j / (n // 4 - 1) * 0.5 * math.pi
            pts.append(Vector((cx + sx * (hx - r) + r * math.cos(a), cy + sy * (hy - r) + r * math.sin(a))))
    return pts[::-1]
ob = ring_mesh('site_road', [(0.0, rrect(PX + 40, PY + 44, 14, 0, POD_DY)), (0.05, rrect(PX + 40, PY + 44, 14, 0, POD_DY))]); ob.data.materials.append(ROAD)
ob = ring_mesh('site_plot', [(0.0, rrect(PX + 28, PY + 30, 8, 0, POD_DY)), (0.25, rrect(PX + 28, PY + 30, 8, 0, POD_DY))]); ob.data.materials.append(PAVE)
for i, (cx, cy, hx, hy) in enumerate(((-PX - 17, 22 + POD_DY, 8, 14), (-PX - 17, -24 + POD_DY, 8, 14), (0, PY + 19, 18, 6), (0, -PY - 19, 18, 6))):
    ob = ring_mesh(f'site_lawn_{i}', [(0.25, rrect(hx, hy, 4, cx, cy, 32)), (0.55, rrect(hx, hy, 4, cx, cy, 32))]); ob.data.materials.append(GREEN)
# entrance fountain (base9: round basin on the plaza on the entrance axis): rim, water, two-tier centre
FX, FY = -PX - 14.0, pod_pt(T_ENT).y
def _disc(name, r, z0, z1, m, segs=48):
    ob = ring_mesh(name, [(z0, [Vector((FX + r * math.cos(a), FY + r * math.sin(a))) for a in [2 * PI * j / segs for j in range(segs)]]),
                          (z1, [Vector((FX + r * math.cos(a), FY + r * math.sin(a))) for a in [2 * PI * j / segs for j in range(segs)]])])
    ob.data.materials.append(m); return ob
_disc('site_fountain', 4.2, 0.25, 0.95, WHITE)
_disc('site_fountain_water', 3.7, 0.25, 1.0, WATER)
_disc('site_fountain_pedestal', 0.7, 1.0, 1.9, WHITE, 24)
_disc('site_fountain_bowl', 1.6, 1.9, 2.15, WHITE, 32)
_disc('site_fountain_bowl_water', 1.4, 2.0, 2.2, WATER, 32)
_disc('site_fountain_jet', 0.18, 2.2, 3.4, WATER, 12)
# NW close-up: one palm in a round white planter on the pavement under the north-face lip
_q = pod_pt(pod_t_near(-13.0, PY), 2.4)
for nm, r_, z0, z1, m_ in (('site_palm_planter', 1.3, 0.25, 0.95, WHITE), ('site_palm_soil', 1.15, 0.95, 1.0, GREEN)):
    ob = ring_mesh(nm, [(z0, [Vector((_q.x + r_ * math.cos(a), _q.y + r_ * math.sin(a))) for a in [2 * PI * j / 24 for j in range(24)]]),
                        (z1, [Vector((_q.x + r_ * math.cos(a), _q.y + r_ * math.sin(a))) for a in [2 * PI * j / 24 for j in range(24)]])])
    ob.data.materials.append(m_)
ob = bpy.data.objects.new('site_palm', palm); bpy.context.collection.objects.link(ob); ob.location = (_q.x, _q.y, 1.0); ob.scale = (0.8, 0.8, 0.8)

bpy.ops.mesh.primitive_plane_add(size=1200); g = bpy.context.object; g.name = 'ground'; g.data.materials.append(GROUND)

# ---- detail layer (separate collections, so a light web version can drop them) ----
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c
def move(ob, c):
    for u in list(ob.users_collection): u.objects.unlink(ob)
    c.objects.link(ob)
GROUPS = [('ribbons', ('ribbon_', 'crown_', 'helipad')), ('terrace', ('terrace_', 'sky_terrace')), ('roof', ('roof_',)),
          ('podium', ('podium_', 'medallion_', 'entrance_', 'lobby_')), ('site', ('site_', 'ground')),
          ('tower', ('slab_', 'tower_'))]
for ob in list(bpy.context.scene.collection.objects):
    for cname, pre in GROUPS:
        if ob.name.startswith(pre): move(ob, coll('massing_' + cname)); break
if os.environ.get('DETAIL', '1') == '1':
    # Detail layer, one collection per part so the web build can drop any of them:
    #   detail_slabs (balustrades, handrails, posts) · detail_mullions · detail_interior (ceilings behind the glass)
    #   detail_ribbons (bevels, brackets) · detail_terrace · detail_crown · detail_podium
    MUL = mat('mullion', (0.12, 0.13, 0.15), 0.35, 0.8)
    LED = mat('edge_light', (1, 1, 1), 0.3, emit=(1.0, 0.95, 0.8), estr=20.0)
    def boxes(name, items, material, c):
        """items: (centre Vector3, x-axis Vector2 dir, sx, sy, sz) -> one mesh of oriented boxes."""
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        for cen, d, sx, sy, sz in items:
            d = Vector((d.x, d.y)).normalized(); n_ = Vector((-d.y, d.x))
            v = [bm.verts.new((cen.x + d.x * ax * sx / 2 + n_.x * ay * sy / 2, cen.y + d.y * ax * sx / 2 + n_.y * ay * sy / 2, cen.z + az * sz / 2))
                 for az in (-1, 1) for ax, ay in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for q in range(4): bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
            bm.faces.new(v[3::-1]); bm.faces.new(v[4:])
        bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); c.objects.link(ob); me.materials.append(material); return ob
    def discs(name, items, material, c, segs=8):
        """items: (centre Vector3, radius, height) -> one mesh of capped cylinders."""
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        for cen, r, hgt in items:
            lo = [bm.verts.new((cen.x + r * math.cos(a), cen.y + r * math.sin(a), cen.z)) for a in [2 * PI * j / segs for j in range(segs)]]
            hi = [bm.verts.new((v.co.x, v.co.y, cen.z + hgt)) for v in lo]
            for j in range(segs): bm.faces.new((lo[j], lo[(j + 1) % segs], hi[(j + 1) % segs], hi[j]))
            bm.faces.new(lo[::-1]); bm.faces.new(hi)
        bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); c.objects.link(ob); me.materials.append(material); return ob

    # -- slab noses: glass balustrade, handrail, posts every ~3 m
    DS, DM, DI = coll('detail_slabs'), coll('detail_mullions'), coll('detail_interior')
    for f in range(1, FLOORS + 1):
        z = base_z + f * FLOOR_H; z01 = f / FLOORS
        if TER_FLOOR < f < SKY_FLOOR: continue
        p = plan(z01, -0.25)
        ob = ring_mesh(f'det_balustrade_{f:02d}', [(z, p), (z + 1.05, p)], cap_top=False, cap_bot=False); ob.data.materials.append(BAL); move(ob, DS)
        ob = ring_mesh(f'det_rail_{f:02d}', [(z + 1.05, offset_pts(p, 0.04)), (z + 1.1, offset_pts(p, 0.04)), (z + 1.1, offset_pts(p, -0.04)), (z + 1.05, offset_pts(p, -0.04))],
                       cap_top=False, cap_bot=False)   # a handrail tube, not a plate (the capped roof rail hid the deck)
        ob.data.materials.append(WHITE); move(ob, DS)
        posts, acc = [], 0.0
        for i in range(N):
            a_, b_ = p[i], p[(i + 1) % N]; acc += (b_ - a_).length
            if acc < 3.0: continue
            acc = 0.0; zz = z + 0.53
            posts.append((Vector((a_.x, a_.y, zz + shear(a_.y, zz))), b_ - a_, 0.05, 0.05, 1.05))
        boxes(f'det_posts_{f:02d}', posts, WHITE, DS)
    # -- mullions every ~1.5 m on the glass line: one mesh per floor band
    for f in range(FLOORS):
        z0 = base_z + f * FLOOR_H; z01 = (f + 0.5) / FLOORS
        g = plan_recessed(z01, -0.05) if TER_FLOOR <= f < SKY_FLOOR else plan(z01, -BALCONY + 0.05)   # terrace: on the set-back glass
        me = bpy.data.meshes.new(f'det_mullions_{f:02d}'); bm = bmesh.new(); acc = 0.0
        for i in range(N):
            a, b = g[i], g[(i + 1) % N]; acc += (b - a).length
            if acc < 1.5: continue
            acc = 0.0; d = (b - a).normalized(); nn = Vector((d.y, -d.x))
            if nn.dot(a) < 0: nn = -nn
            c0 = a + nn * 0.08
            v = [bm.verts.new((c0.x + d.x * sx * 0.04 + nn.x * sy * 0.08, c0.y + d.y * sx * 0.04 + nn.y * sy * 0.08, z0 + zz + shear(c0.y, z0 + zz)))
                 for zz in (0.0, FLOOR_H) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for q in range(4):
                bm.faces.new((v[q], v[(q + 1) % 4], v[4 + (q + 1) % 4], v[4 + q]))
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(me.name, me); DM.objects.link(ob); ob.data.materials.append(MUL)
    # -- interior volume: dark ceiling plate behind the glass so floors read with depth
    INT = mat('interior', (0.04, 0.035, 0.03), 0.9, emit=(1.0, 0.7, 0.4), estr=0.15)
    for f in range(0, FLOORS, 1):
        if TER_FLOOR <= f < SKY_FLOOR - 1: continue        # open terrace floors: soffit handles the ceiling
        z = base_z + (f + 1) * FLOOR_H - SLAB_T - 0.02
        ci = [shrink(q, 4.0, -20, 14) for q in plan((f + 1) / FLOORS, -BALCONY)]     # no folding at the groove
        ob = ring_mesh(f'det_ceiling_{f:02d}', [(z - 0.02, ci), (z, ci)]); ob.data.materials.append(INT); move(ob, DI)
    # ribbons, crown: bevel + subdivision; connection brackets back to the slab edges
    R = coll('detail_ribbons')
    for ob in coll('massing_ribbons').objects:
        if ob.type != 'MESH' or ob.name.startswith(('helipad', 'ribbon_suit', 'ribbon_run_')): continue   # suit: rounded section already, no bevel/subsurf
        if not ob.name.startswith(('ribbon_roof_edge', 'crown_loop')):   # closed loops: bevel+subsurf gave NaN verts in glTF export
            bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.06; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.use_clamp_overlap = True
        sd = ob.modifiers.new('subd', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    brk = bpy.data.meshes.new('ribbon_bracket'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(brk); bm.free(); brk.materials.append(BRONZE)
    bi = 0
    for ob in coll('massing_ribbons').objects:
        if not ob.name.startswith('ribbon_') or ob.name == 'ribbon_roof_edge' or ob.name.startswith(('ribbon_suit', 'ribbon_run_')): continue   # no brackets on the suit: none in the video
        vs = ob.data.vertices; step = max(1, len(vs) // 4 // 10)
        for k in range(0, len(vs) // 4, step):
            c = sum((vs[4 * k + q].co for q in range(4)), Vector()) / 4
            if c.z < base_z or c.z > top_z: continue
            r = Vector((c.x, c.y, 0)); L = GAP + 0.3
            b = bpy.data.objects.new(f'det_bracket_{bi:03d}', brk); R.objects.link(b); bi += 1
            b.location = c - r.normalized() * (L / 2 + STRAP_T / 2); b.scale = (L, 0.25, 0.25)
            b.rotation_euler = (0, 0, math.atan2(r.y, r.x))

    # -- crown: helipad edge lights, roof-parapet handrail, pavilion mullions
    C = coll('detail_crown')
    led = bpy.data.meshes.new('led'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.18); bm.to_mesh(led); bm.free(); led.materials.append(LED)
    hd = bpy.data.objects['helipad_disc']
    for k in range(24):
        a = 2 * PI * k / 24
        o = bpy.data.objects.new(f'det_helipad_led_{k:02d}', led); C.objects.link(o)
        o.location = hd.matrix_world @ Vector((0.97 * math.cos(a), 0.97 * math.sin(a), 0.35))
    rp_ = plan(1.0, -0.35)
    me = bpy.data.meshes.new('det_roof_rail'); bm = bmesh.new()
    hr = lambda q: top_z + shear(q.y, top_z) + 1.2 + max(0.0, -q.y - 4) * 0.22 + 0.9
    rings = [[bm.verts.new((q.x + dx * q.x / max(q.length, 1e-6), q.y + dx * q.y / max(q.length, 1e-6), hr(q) + dz)) for q in rp_]
             for dx, dz in ((-0.04, 0.0), (0.04, 0.0), (0.04, 0.06), (-0.04, 0.06))]
    for k in range(4):
        A, B = rings[k], rings[(k + 1) % 4]
        for i in range(N): bm.faces.new((A[i], A[(i + 1) % N], B[(i + 1) % N], B[i]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('det_roof_rail', me); C.objects.link(o); me.materials.append(WHITE)
    boxes('det_roof_rail_posts', [(Vector((q.x, q.y, hr(q) - 0.45)), rp_[(i + 1) % N] - q, 0.06, 0.06, 0.9) for i, q in enumerate(rp_) if i % 4 == 0], WHITE, C)
    pz = top_z + shear(6.0, top_z) + 0.12
    boxes('det_pavilion_mullions', [(Vector((1.5 + 8.05 * math.cos(a), 6.0 + 6.05 * math.sin(a), pz + 2.1)), Vector((-math.sin(a), math.cos(a))), 0.1, 0.12, 4.2)
                                    for a in [2 * PI * j / 24 for j in range(24)]], MUL, C)

    # -- terrace: railing on the planter lip, column capitals and bases, uplights in the planter
    T = coll('detail_terrace')
    lip = [plan_pt(t, TER, -0.2) for t in lip_t]
    me = bpy.data.meshes.new('det_terrace_rail'); bm = bmesh.new()
    a = [bm.verts.new((q.x, q.y, zt0 + 1.0)) for q in lip]; b = [bm.verts.new((q.x, q.y, zt0 + 2.1)) for q in lip]
    for i in range(len(lip) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('det_terrace_rail', me); T.objects.link(o); o.data.materials.append(BAL)
    cols_t = [ob for ob in bpy.data.objects if ob.name.startswith('terrace_col_')]
    discs('det_terrace_col_caps', [(Vector((c.location.x, c.location.y, zz)), TER_COL_D / 2 + 0.15, 0.25) for c in cols_t for zz in (zt0, zt1 - 0.25)], WHITE, T, 16)
    discs('det_terrace_uplights', [(Vector((q.x, q.y, zt0 + 1.06)), 0.12, 0.04) for q in [shrink(plan_pt(t, TER), 0.9) for t in lip_t[3:-3:4]]], LED, T)

    # -- podium: bevelled piers, top-floor mullions, palm planters with uplights, pool lights and steps,
    #    canopy downlights, ground-floor door transom
    P = coll('detail_podium')
    for ob in coll('massing_podium').objects:
        if ob.name.startswith('podium_pier'):
            bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.15; bv.segments = 3; bv.limit_method = 'ANGLE'
    TOPF_Z0 = TOP_Z0; TOPF_H = PODIUM_H - BAND_T - TOPF_Z0
    boxes('det_podium_top_mullions', [(Vector((*pod_pt(t, -2.4 + band_ripple(4)(t)), TOPF_Z0 + TOPF_H / 2)), pod_pt(t + 0.01) - pod_pt(t - 0.01), 0.18, 0.18, TOPF_H)
                                      for t in perim_ts(2.4)], WHITE, P)
    # loungers along the inner side of the pool and the deck edge (close-up)
    lg = [(Vector((*(_inner[j] + COPE_N[j] * 1.4), DECK_Z)), 0.75, 0.45) for j in (14, 30, 46, 58)]   # 4 dark round planters on the far edge
    discs('det_pool_planters', lg, GREEN, P, 16)
    discs('det_top_rail_posts', [(Vector((*pod_pt(t, BAND_OUT - 0.5 + band_ripple(4)(t)), TOPF_Z0)), 0.04, 1.08) for t in perim_ts(1.8)], WHITE, P, 6)
    discs('det_roof_rail_posts', [(Vector((*pod_pt(t, RIM_IN + band_ripple(5)(t)), PODIUM_H)), 0.04, 1.12) for t in perim_ts(1.8)], WHITE, P, 6)
    discs('det_palm_planters', [(Vector((q.x, q.y, DECK_Z)), 1.0, 0.5) for q in PALMS], WHITE, P, 16)
    discs('det_palm_soil', [(Vector((q.x, q.y, DECK_Z + 0.5)), 0.9, 0.02) for q in PALMS], GREEN, P, 16)
    discs('det_deck_uplights', [(Vector((q.x + 0.6, q.y, DECK_Z + 0.52)), 0.1, 0.03) for q in PALMS], LED, P)
    discs('det_pool_lights', [(Vector((q.x, q.y, POOL_Z + 0.005)), 0.18, 0.01) for q in [_outer[j].lerp(_inner[j], 0.5) for j in range(10, 70, 10)]], LED, P)   # 6 underwater lights
    st = []
    for k in range(4):                                     # entry steps at the south tip of the pool
        q = _inner[-6].lerp(_outer[-6], 0.5); d_ = _outer[-6] - _inner[-6]
        st.append((Vector((q.x, q.y + 0.6 * k, DECK_Z + 0.12 * (3 - k))), d_, d_.length * 0.6, 0.6, 0.24))
    boxes('det_pool_steps', st, WHITE, P)
    ob = loft_perim('det_ground_transom', N * 2, lambda t: [(-0.82, 3.6), (-0.82, 3.75), (-0.7, 3.75), (-0.7, 3.6)], FIN); move(ob, P)

def polycount():
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for c in bpy.context.scene.collection.children:
        n = 0
        for ob in c.all_objects:
            if ob.type == 'MESH': n += len(ob.evaluated_get(dg).data.polygons)
        out[c.name] = n
    return out
PC = polycount(); print('POLYCOUNT', PC, 'TOTAL', sum(PC.values()))

# ---- dusk world ----
w = bpy.data.worlds.new('dusk'); bpy.context.scene.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(2); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.5; sun.color = (1, 0.6, 0.35)
so = bpy.data.objects.new('sun', sun); bpy.context.collection.objects.link(so)
so.rotation_euler = (math.radians(84), 0, math.radians(200))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 900, 1500

def shot(name, loc, target, lens):
    cam = bpy.data.cameras.new(name); cam.lens = lens
    co = bpy.data.objects.new(name, cam); sc.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co; sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)

H = top_z
ONLY = os.environ.get('SHOTS', '').split(',') if os.environ.get('SHOTS') else None
# ---- crown-top hook: blender/crown_top.py (owned by the crown/helipad session) replaces the hand-built
# crown loop, struts, helipad, roof pavilion and their detail objects when present. It must define
# build_crown_top(g) and build its objects into collections massing_crown / detail_crown.
CROWN_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crown_top.py')
CROWN_REPLACES = ('crown_loop', 'crown_strut_', 'helipad', 'det_helipad', 'roof_pavilion', 'det_pavilion')
if os.path.exists(CROWN_PY):
    for ob in list(bpy.data.objects):
        if ob.name.startswith(CROWN_REPLACES): bpy.data.objects.remove(ob, do_unlink=True)
    _ns = {}
    exec(compile(open(CROWN_PY).read(), CROWN_PY, 'exec'), _ns)
    _ns['build_crown_top'](globals())

# ---- user additions: collections the user added by hand in Blender are re-appended on every build,
# exactly as they placed them (2026-12-06: 'Simple Helicopter Model'). Source: blender/user_touchup_2026-12-06.blend
USER_BLEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'user_touchup_2026-12-06.blend')
USER_COLLS = ['Simple Helicopter Model']
if os.path.exists(USER_BLEND):
    with bpy.data.libraries.load(USER_BLEND, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c in USER_COLLS]
    for c in dst.collections:
        if c is not None and c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
    # the user wants the helicopter landed on the helipad (2026-12-06): keep their size and heading,
    # centre it on the deck and set the skids on its top surface
    _heli = next((o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith('Simple Helicopter Model')), None)
    _deck = next((o for o in bpy.data.objects if o.type == 'MESH' and 'helipad' in o.name.lower() and 'deck' in o.name.lower()), None)
    if _heli and _deck:
        bpy.context.view_layer.update()
        _dv = [_deck.matrix_world @ v.co for v in _deck.data.vertices]
        _top = max(v.z for v in _dv)
        _cx = (min(v.x for v in _dv) + max(v.x for v in _dv)) / 2; _cy = (min(v.y for v in _dv) + max(v.y for v in _dv)) / 2
        _kids = [o for o in _heli.children_recursive if o.type == 'MESH']
        _hv = [o.matrix_world @ v.co for o in _kids for v in o.data.vertices]
        _hx = (min(v.x for v in _hv) + max(v.x for v in _hv)) / 2; _hy = (min(v.y for v in _hv) + max(v.y for v in _hv)) / 2
        _heli.location.x += _cx - _hx; _heli.location.y += _cy - _hy      # the empty is not the visual centre
        _heli.location.z += _top - min(v.z for v in _hv) + 0.02           # skids on the deck surface

# ---- bronze cast finish: one casting with filleted joins (blender/suit_cast.py) ----
CAST_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'suit_cast.py')
if os.path.exists(CAST_PY) and os.environ.get('CAST', '0') == '1':
    _cns = {}
    exec(compile(open(CAST_PY).read(), CAST_PY, 'exec'), _cns)
    _cns['cast_suit'](globals())

SHOTS = {
    'cam_west':  ((-430, -30, 60), (0, 0, H * 0.6), 72),   # model video t=9.5 s: west long face square-on
    'cam_nnw':   ((-170, 400, 60), (0, 0, H * 0.6), 72),   # model video t=0 s: lobed north end + west face
    'cam_base':  ((-150, 45, 62), (-10, -4, 9), 48),         # model base close-up (base5)
    'cam_front': ((-700, 0, H * 0.5), (0, 0, H * 0.5), 70),
    'cam_aerial': ((-120, -150, H + 90), (0, -5, H * 0.7), 32),
}
for k, (loc, tgt, lens) in SHOTS.items():
    if ONLY is None or k in ONLY:
        sc.render.resolution_x, sc.render.resolution_y = (1500, 850) if k == 'cam_base' else (900, 1500)
        shot(k, loc, tgt, lens)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'isabella_massing.blend'))
