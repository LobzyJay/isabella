"""Isabella crown + roof top, rebuilt from the references.

Called by build_tower.py's CROWN_PY hook:  build_crown_top(globals())

What the references actually show (and what this replaces):
  * video render section t=13.3 s, aerial over the roof (the clearest single
    reference): the crown is NOT an open ring on struts. It is a circular
    DRUM cantilevered off the south end of the roof - a glazed restaurant
    storey, a louvred plant-screen band above it - capped by a HELIPAD DISC
    that overhangs the drum, dark deck, lit touchdown circle, white H and a
    ring of 28 edge lights (counted off the render, see HP_LIGHTS).
  * a broad flat bronze BAND runs as one closed loop: it wraps the drum at
    the helipad rim, then sweeps back over the roof as two legs that meet in
    a ring round the roof. Seen from above (aerial) it reads nearly face-on -
    its plane is close to horizontal. The old loop was tilted 63 deg, which is
    why it read edge-on in the turntable side views.
  * the bronze cast (Isabella_Upper_Cast_HighPoly.glb, the sibling session's
    fitted straps) carries the crown ring itself. Measured off it, the ring is
    a near-perfect circle of radius 15.35 m centred at (0, -12) in plan, lying
    about 6 m above the roof deck (z ~= 212) for most of its run and rearing up
    to z = 221 at the south point, where it cantilevers just past the tower's
    south edge. Its section is 1.25 m deep by 0.32 m thick - the same slim
    blade as the facade straps, so the whole thing reads as one cast. RING_PTS
    below is that centreline, resampled and smoothed; the ring built here
    therefore coincides with the cast's own Crown_closed_loop.
  * what reads as a dark "pod" in the turntable is the ring's raised south arc
    with the dark helipad deck behind and under it - not a separate cantilevered
    box. The helipad sits inside the ring, level, centred on it.

Heights come from the aerial's storey stack (deck -> glazed restaurant ->
louvre band -> helipad slab); plan sizes from the cast and the aerial.
"""
import math, json, os


# ---- tunables (metres; every one traced, fitted or measured off the cast) ----
HP_C_FY   = -0.843          # helipad / drum axis, as a fraction of the roof half-length
                            # (the traced -21.5 m over a 25.5 m roof half-length)
HP_R_FX   = 0.748           # helipad disc radius / roof half-width (traced 11.8 m)
DRUM_R_FX = 0.640           # drum radius / roof half-width (traced 10.1 m; disc overhangs ~1.7 m)
REST_H    = 3.2             # glazed restaurant storey (aerial: diners inside, full-height glass)
LOUV_H    = 0.7             # louvred plant-screen band above the glass (aerial)
SLAB_H    = 0.55            # helipad deck slab
HP_LIGHTS = 28              # edge lights, counted on the aerial render (ellipse fit, 12.86 deg pitch)
HP_LIGHT_R= 0.90            # light ring radius / disc radius
HP_CIRC_R = 0.56            # touchdown-circle radius / disc radius
# the ring's section is NOT set here: it is build_tower.py's SUIT_W / SUIT_D /
# SUIT_R, read from g, so the ring and the facade straps are one cast.
N_BRACKET = 6               # bronze brackets from the helipad rim out to the ring
N_PROP    = 2               # slim props carrying the ring where it crosses the north roof
N_PLANTER = 8               # round planter beds on the roof deck (aerial density)
N_BANQ    = 4               # C-shaped banquette pods
N_TABLE   = 6               # free-standing round tables

RING_PTS = [   # crown ring centreline, 36 points, from the bronze cast (see notes)
    (  -2.67,    3.13,  212.57),
    (  -5.26,    2.43,  212.61),
    (  -7.70,    1.29,  212.63),
    (  -9.91,   -0.28,  212.59),
    ( -11.83,   -2.24,  212.45),
    ( -13.38,   -4.53,  212.22),
    ( -14.51,   -7.08,  211.97),
    ( -15.17,   -9.78,  211.80),
    ( -15.35,  -12.51,  211.82),
    ( -15.05,  -15.16,  212.15),
    ( -14.33,  -17.65,  212.83),
    ( -13.22,  -19.93,  213.86),
    ( -11.76,  -21.97,  215.18),
    (  -9.97,  -23.75,  216.67),
    (  -7.85,  -25.23,  218.18),
    (  -5.44,  -26.36,  219.50),
    (  -2.79,  -27.07,  220.42),
    (   0.00,  -27.32,  220.75),
    (   2.79,  -27.07,  220.42),
    (   5.44,  -26.36,  219.50),
    (   7.85,  -25.23,  218.18),
    (   9.97,  -23.75,  216.67),
    (  11.76,  -21.97,  215.18),
    (  13.22,  -19.93,  213.86),
    (  14.33,  -17.65,  212.83),
    (  15.05,  -15.16,  212.15),
    (  15.35,  -12.51,  211.82),
    (  15.17,   -9.78,  211.80),
    (  14.51,   -7.08,  211.97),
    (  13.38,   -4.53,  212.22),
    (  11.83,   -2.24,  212.45),
    (   9.91,   -0.28,  212.59),
    (   7.70,    1.29,  212.63),
    (   5.26,    2.43,  212.61),
    (   2.67,    3.13,  212.57),
    (   0.00,    3.36,  212.55),
]


def build_crown_top(g):
    bpy, bmesh, Vector = g['bpy'], g['bmesh'], g['Vector']
    mat, shear, plan_pt, plan = g['mat'], g['shear'], g['plan_pt'], g['plan']
    top_z, PI = g['top_z'], math.pi
    HALF_LONG, HALF_SHORT, belly = g['HALF_LONG'], g['HALF_SHORT'], g['belly']

    # The helipad pod is sized and placed as fractions of the roof plan, not in
    # absolute metres, so it follows if HALF_LONG / HALF_SHORT ever change.
    # The fractions are the traced values divided by the roof half-sizes.
    RL, RS = HALF_LONG * belly(1.0), HALF_SHORT * belly(1.0)   # roof half-long / half-short
    HP_C   = (0.0, HP_C_FY * RL)
    HP_R   = HP_R_FX * RS
    DRUM_R = DRUM_R_FX * RS
    HERE = os.path.dirname(os.path.abspath(g.get('CROWN_PY', 'blender/crown_top.py')))

    # roof objects this file owns and rebuilds (build_tower.py's hook removes the rest)
    for ob in list(bpy.data.objects):
        if ob.name.startswith(('roof_planters', 'roof_shrub_', 'crown_', 'det_crown', 'det_roof_planter',
                               'det_roof_seat', 'det_roof_table', 'roof_palm')):
            bpy.data.objects.remove(ob, do_unlink=True)

    def coll(name):
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(c)
        return c
    MC, DC = coll('massing_crown'), coll('detail_crown')

    def getmat(name, *a, **k):
        return bpy.data.materials.get(name) or mat(name, *a, **k)
    BRONZE = getmat('bronze', (0.55, 0.36, 0.20), 0.28, 1.0)
    WHITE  = getmat('slab_white', (0.82, 0.78, 0.72), 0.35)
    WARM   = getmat('glass_lit', (0.05, 0.04, 0.03), 0.2, emit=(1.0, 0.66, 0.35), estr=6.0)
    PAD    = getmat('helipad', (0.035, 0.035, 0.040), 0.55)
    GREEN  = getmat('planting', (0.08, 0.22, 0.06), 0.8)
    LED    = getmat('edge_light', (1, 1, 1), 0.3, emit=(1.0, 0.95, 0.8), estr=20.0)
    LOUV   = getmat('crown_louvre', (0.16, 0.12, 0.09), 0.42, 0.65)
    MARK   = getmat('helipad_marking', (0.9, 0.9, 0.88), 0.4, emit=(1.0, 0.72, 0.38), estr=9.0)
    HWHITE = getmat('helipad_H', (0.93, 0.93, 0.90), 0.45, emit=(1.0, 0.97, 0.92), estr=1.2)
    SEAT   = getmat('roof_seating', (0.78, 0.72, 0.62), 0.6)
    STONE  = getmat('roof_planter_stone', (0.72, 0.68, 0.62), 0.65)

    def put(ob, c, m=None):
        for u in list(ob.users_collection): u.objects.unlink(ob)
        c.objects.link(ob)
        if m is not None and not ob.data.materials: ob.data.materials.append(m)
        for p in getattr(ob.data, 'polygons', []): p.use_smooth = True
        return ob

    def newmesh(name, bm, c, m):
        me = bpy.data.meshes.new(name)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me)
        return put(ob, c, m)

    def roofz(y):
        """Top of the roof slab at plan y (the top floors shear up towards -y)."""
        return top_z + shear(y, top_z)

    # ================= levels =================
    C   = Vector((HP_C[0], HP_C[1], 0.0))
    Z0  = roofz(HP_C[1]) + 0.10                    # drum springs off the roof slab
    Z_G = Z0 + REST_H                              # top of the glazed storey
    Z_L = Z_G + LOUV_H                             # top of the louvre band
    HPZ = Z_L + SLAB_H                             # helipad deck, top face
    BZ  = Z_L + SLAB_H * 0.5                       # the band wraps at the disc rim

    # ================= the crown ring =================
    # Traced from the model video (0-10 s) through the solved cameras, not from
    # the bronze cast.  What the frames show: the loop is NOT a circle.  It runs
    # round the roof on the tower's own rounded-rectangle plan, a little proud of
    # the slab edge, sits near roof level along the north two thirds, and rears
    # up over the south round end where the helipad pod is -- the straps gather
    # into it there.  A circle (the cast's, and one fitted to the video) misses
    # the band on every frame, in opposite directions; the plan-shaped loop
    # follows it.  Apex height ~221 m is corroborated twice over: the chamfer fit
    # to the video wants 221-223, the cast has 221.4.
    RING_INFL = 2.10     # how far the ring stands proud of its own plan curve (m)
    RING_SX   = 0.84     # the loop is a shrunk copy of the roof plan, not the plan itself:
    RING_SY   = 0.56     #   it covers the centre-south of the roof, not the whole perimeter.
                         #   SX is only pinned to +-0.1 by the video: 0.68-0.92 all score
                         #   the same, 1.00 (the full perimeter) is clearly wrong.
    RING_Y0   = -8.75    # and is shifted south by this much
    RING_LOW  = 0.50     # ring height above the roof slab on the low run
    RING_RISE = 9.50     # extra height where the loop lifts
    RING_TH0  = 0.0      # plan angle the lift is centred on (the east long face)
    RING_K    = 1.80     # how broadly the lift is spread

    NR = 192
    LOOP = []
    for i in range(NR):
        t = 2 * math.pi * i / NR
        p0 = plan_pt(t, 1.0, 0.0)
        p1 = plan_pt(t + 1e-3, 1.0, 0.0)
        n = Vector((p1.y - p0.y, -(p1.x - p0.x)))
        n = n.normalized() if n.length > 1e-9 else Vector((1.0, 0.0))
        if n.x * p0.x + n.y * p0.y < 0: n = -n
        x = p0.x * RING_SX + n.x * RING_INFL
        y = p0.y * RING_SY + RING_Y0 + n.y * RING_INFL
        rise = RING_RISE * (max(math.cos(t - RING_TH0), 0.0) ** RING_K)
        LOOP.append(Vector((x, y, roofz(y) + RING_LOW + rise)))
    for _ in range(4):                                # no kinks, no twist jumps
        LOOP = [(LOOP[i - 1] + 2 * LOOP[i] + LOOP[(i + 1) % len(LOOP)]) / 4 for i in range(len(LOOP))]
    LOOPW = [1.0] * len(LOOP)
    RING_C = Vector((HP_C[0], HP_C[1], 0.0))
    RING_R = sum((Vector((p.x - HP_C[0], p.y - HP_C[1], 0)).length for p in LOOP)) / len(LOOP)

    # rounded-rectangle section, swept on rotation-minimising frames so the ring
    # carries no twist and closes cleanly at the seam
    # The ring carries the SAME section as the facade straps, so the whole thing
    # reads as one cast: SUIT_W x SUIT_D with corner radius SUIT_R, taken from
    # build_tower.py rather than restated here. Orientation matches the straps:
    # the broad SUIT_W face is turned outward, SUIT_D is the radial thickness.
    def _fallback_section(w, d, r, nc=7):
        cs = [(w / 2 - r, d / 2 - r, 0.0), (-(w / 2 - r), d / 2 - r, PI / 2),
              (-(w / 2 - r), -(d / 2 - r), PI), (w / 2 - r, -(d / 2 - r), 1.5 * PI)]
        out = []
        for cx, cy, a0 in cs:
            for j in range(nc):
                a_ = a0 + (PI / 2) * j / (nc - 1)
                out.append((cx + r * math.cos(a_), cy + r * math.sin(a_)))
        return out

    SUIT_W = g.get('SUIT_W', 1.5)
    SUIT_D = g.get('SUIT_D', 0.6)
    SUIT_R = g.get('SUIT_R', 0.22)
    _sec = g.get('_suit_section', _fallback_section)(SUIT_W, SUIT_D, SUIT_R)
    # sweep() scales u by the radial half-width and v by the vertical half-depth,
    # so swap the axes here: the section's W axis becomes the ring's vertical one.
    PROF = []
    for sx_, sy_ in _sec:
        q = (sy_ / (SUIT_D / 2), sx_ / (SUIT_W / 2))
        if not PROF or (abs(q[0] - PROF[-1][0]) + abs(q[1] - PROF[-1][1])) > 1e-6: PROF.append(q)

    def rmf(pts, closed, seed):
        """Rotation-minimising frames (double reflection), twist-closed for a loop."""
        n = len(pts); T = []
        for k in range(n):
            a_ = pts[(k - 1) % n] if (closed or k) else pts[k]
            b_ = pts[(k + 1) % n] if (closed or k < n - 1) else pts[k]
            t = b_ - a_
            if t.length < 1e-9: t = Vector((1, 0, 0))
            T.append(t.normalized())
        u = seed - T[0] * seed.dot(T[0])
        if u.length < 1e-6: u = Vector((0, 0, 1)) - T[0] * T[0].z
        u.normalize(); U = [u]
        for k in range(n - 1):
            v1 = pts[(k + 1) % n] - pts[k]; c1 = v1.dot(v1)
            if c1 < 1e-12: U.append(U[-1]); continue
            uL = U[-1] - v1 * (2 / c1) * v1.dot(U[-1])
            tL = T[k] - v1 * (2 / c1) * v1.dot(T[k])
            v2 = T[k + 1] - tL; c2 = v2.dot(v2)
            U.append((uL - v2 * (2 / c2) * v2.dot(uL)).normalized() if c2 > 1e-12 else uL.normalized())
        if closed:
            uc = U[-1] - T[0] * U[-1].dot(T[0])
            if uc.length > 1e-9:
                uc.normalize()
                ang = math.atan2(T[0].dot(U[0].cross(uc)), U[0].dot(uc))
                for k in range(n):
                    a_ = -ang * k / n
                    U[k] = (U[k] * math.cos(a_) + T[k].cross(U[k]) * math.sin(a_)).normalized()
        return T, U

    def sweep(name, pts, widths, thick, material, c, closed=True, nrm_fixed=None):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
        n = len(pts)
        T, U = rmf(pts, closed, (nrm_fixed or Vector((0, 0, 1))).copy())
        for k, q in enumerate(pts):
            Nv = U[k]; Bv = Nv.cross(T[k]).normalized()
            hw = widths[k] * 0.5; ht = thick * 0.5
            rings.append([bm.verts.new(q + Bv * (u * hw) + Nv * (v * ht)) for u, v in PROF])
        m = len(PROF)
        for k in (range(n) if closed else range(n - 1)):
            A, Bq = rings[k], rings[(k + 1) % n]
            for i in range(m):
                j = (i + 1) % m
                bm.faces.new((A[i], A[j], Bq[j], Bq[i]))
        if not closed:
            bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        return newmesh(name, bm, c, material)

    # the ring itself: radial thickness across the circle, depth normal to it
    sweep('crown_loop', LOOP, [SUIT_D] * len(LOOP), SUIT_W, BRONZE, MC,
          closed=True, nrm_fixed=Vector((0, 0, 1)))

    # ================= the drum =================
    def tube(name, r0, r1, z0, z1, material, c, segs=96, cap_top=False, cap_bot=False, cx=None, cy=None):
        cx = C.x if cx is None else cx; cy = C.y if cy is None else cy
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        lo = [bm.verts.new((cx + r0 * math.cos(2 * PI * k / segs), cy + r0 * math.sin(2 * PI * k / segs), z0)) for k in range(segs)]
        hi = [bm.verts.new((cx + r1 * math.cos(2 * PI * k / segs), cy + r1 * math.sin(2 * PI * k / segs), z1)) for k in range(segs)]
        for k in range(segs): bm.faces.new((lo[k], lo[(k + 1) % segs], hi[(k + 1) % segs], hi[k]))
        if cap_bot: bm.faces.new(lo[::-1])
        if cap_top: bm.faces.new(hi)
        return newmesh(name, bm, c, material)

    tube('crown_drum_glass',  DRUM_R, DRUM_R, Z0, Z_G, WARM, MC)
    tube('crown_drum_louvre', DRUM_R + 0.18, DRUM_R + 0.18, Z_G, Z_L, LOUV, MC)
    # helipad deck slab: overhangs the drum, bronze fascia + dark top
    tube('crown_helipad_fascia', HP_R - 0.55, HP_R, Z_L, Z_L + SLAB_H * 0.45, BRONZE, MC)
    tube('crown_helipad_rim',    HP_R, HP_R - 0.22, Z_L + SLAB_H * 0.45, HPZ, BRONZE, MC)
    tube('crown_helipad_soffit', DRUM_R + 0.2, HP_R, Z_L - 0.35, Z_L, BRONZE, MC)
    me = bpy.data.meshes.new('crown_helipad_deck'); bm = bmesh.new()
    rim = [bm.verts.new((C.x + (HP_R - 0.22) * math.cos(2 * PI * k / 96), C.y + (HP_R - 0.22) * math.sin(2 * PI * k / 96), HPZ)) for k in range(96)]
    bm.faces.new(rim)
    newmesh('crown_helipad_deck', bm, MC, PAD)
    # floor plate of the restaurant, cantilevered off the roof slab
    tube('crown_drum_plate', DRUM_R + 1.0, DRUM_R + 1.0, Z0 - 0.9, Z0, WHITE, MC, cap_bot=True)

    # cantilever haunches under the outboard half of the drum plate
    def box(name, items, material, c):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        for cen, d, sx, sy, sz in items:
            d = Vector((d.x, d.y, 0)).normalized(); nn_ = Vector((-d.y, d.x, 0))
            vs = [bm.verts.new(cen + d * (ax * sx / 2) + nn_ * (ay * sy / 2) + Vector((0, 0, az * sz / 2)))
                  for az in (-1, 1) for ax, ay in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for q in range(4): bm.faces.new((vs[q], vs[(q + 1) % 4], vs[4 + (q + 1) % 4], vs[4 + q]))
            bm.faces.new(vs[3::-1]); bm.faces.new(vs[4:])
        return newmesh(name, bm, c, material)

    # The ring is carried by the facade straps where they land on it (east and
    # west, see crown_anchors.json), by short bronze brackets off the helipad
    # rim, and by two slim props where it crosses the north roof.
    def nearest_on_ring(q):
        return min(LOOP, key=lambda p: (p - q).length)

    for k in range(N_BRACKET):
        a_ = 2 * PI * (k + 0.5) / N_BRACKET
        rim = Vector((C.x + (HP_R - 0.3) * math.cos(a_), C.y + (HP_R - 0.3) * math.sin(a_), Z_L + SLAB_H * 0.4))
        tgt = nearest_on_ring(rim)
        if (tgt - rim).length > 9.0: continue                      # south arc flies free
        mid = rim.lerp(tgt, 0.5) + Vector((0, 0, -0.25))
        sweep('crown_bracket_%02d' % k, [rim, mid, tgt], [0.55, 0.45, 0.40], 0.85, BRONZE, MC,
              closed=False, nrm_fixed=Vector((0, 0, 1)))

    for k in range(N_PROP):
        a_ = PI * (0.78 + 0.44 * k)                                # north half, clear of the drum
        q = plan_pt(a_, 1.0, -2.2)
        foot = Vector((q.x, q.y, roofz(q.y) + 0.1))
        head = nearest_on_ring(foot)
        sweep('crown_prop_%02d' % k, [foot, foot.lerp(head, 0.55) + Vector((0, 0, 0.3)), head],
              [0.70, 0.55, 0.45], 0.70, BRONZE, MC, closed=False, nrm_fixed=Vector((0, 0, 1)))

    # access: a slim glazed stair/lift shaft on the inboard face, roof deck -> helipad
    ain = math.atan2(-C.y, -C.x)                        # inboard direction (towards the tower centre)
    sx_ = C.x + math.cos(ain) * (DRUM_R - 1.2); sy_ = C.y + math.sin(ain) * (DRUM_R - 1.2)
    box('crown_access_shaft', [(Vector((sx_, sy_, (roofz(sy_) + HPZ) / 2)), Vector((math.cos(ain), math.sin(ain), 0)),
                                3.0, 4.6, HPZ - roofz(sy_))], WARM, MC)

    # ================= detail: helipad markings and lights =================
    th = [2 * PI * k / 128 for k in range(128)]
    def ring_band(name, r, w, z, material, c, segs=128):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        a_ = [bm.verts.new((C.x + (r - w / 2) * math.cos(t), C.y + (r - w / 2) * math.sin(t), z)) for t in th]
        b_ = [bm.verts.new((C.x + (r + w / 2) * math.cos(t), C.y + (r + w / 2) * math.sin(t), z)) for t in th]
        for k in range(segs): bm.faces.new((a_[k], a_[(k + 1) % segs], b_[(k + 1) % segs], b_[k]))
        return newmesh(name, bm, c, material)
    ring_band('det_crown_touchdown', HP_R * HP_CIRC_R, 0.55, HPZ + 0.02, MARK, DC)

    # white H, centred on the disc, long axis across the tower
    hh, hw_, ht_ = HP_R * 0.50, HP_R * 0.36, 0.52        # H height, width, stroke
    box('det_crown_H', [
        (Vector((C.x - hw_ / 2, C.y, HPZ + 0.03)), Vector((0, 1, 0)), hh, ht_, 0.06),
        (Vector((C.x + hw_ / 2, C.y, HPZ + 0.03)), Vector((0, 1, 0)), hh, ht_, 0.06),
        (Vector((C.x, C.y, HPZ + 0.03)), Vector((1, 0, 0)), hw_, ht_, 0.06)], HWHITE, DC)

    # 28 edge lights (counted on the aerial render)
    me = bpy.data.meshes.new('det_crown_edge_lights'); bm = bmesh.new()
    for k in range(HP_LIGHTS):
        a = 2 * PI * k / HP_LIGHTS
        cen = (C.x + HP_R * HP_LIGHT_R * math.cos(a), C.y + HP_R * HP_LIGHT_R * math.sin(a), HPZ + 0.04)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.30,
                                   matrix=g['Matrix'].Translation(cen) @ g['Matrix'].Scale(0.45, 4, (0, 0, 1)))
    newmesh('det_crown_edge_lights', bm, DC, LED)

    # drum detail: vertical mullions on the glass, horizontal louvre blades
    box('det_crown_mullions', [(Vector((C.x + (DRUM_R + 0.05) * math.cos(2 * PI * k / 40),
                                        C.y + (DRUM_R + 0.05) * math.sin(2 * PI * k / 40), (Z0 + Z_G) / 2)),
                                Vector((-math.sin(2 * PI * k / 40), math.cos(2 * PI * k / 40), 0)),
                                0.12, 0.14, REST_H) for k in range(40)], LOUV, DC)
    nb = 9
    for k in range(nb):
        z = Z_G + LOUV_H * (k + 0.5) / nb
        tube('det_crown_louvre_%02d' % k, DRUM_R + 0.42, DRUM_R + 0.30, z - LOUV_H / (2.4 * nb), z + LOUV_H / (2.4 * nb), LOUV, DC, segs=72)

    # ================= roof deck: planters, palms, seating =================
    palm = bpy.data.meshes.get('palm')
    shrub = bpy.data.meshes.get('shrub')
    inner = [plan_pt(2 * PI * k / 64, 1.0, -5.5) for k in range(64)]

    def deck_spot(t):
        """a point on the roof deck, inside the parapet, away from the drum."""
        q = plan_pt(t, 1.0, -6.0)
        return Vector((q.x, q.y, roofz(q.y) + 0.12))

    planters = []
    for k in range(N_PLANTER):
        t = 2 * PI * (k + 0.5) / N_PLANTER
        p = deck_spot(t)
        if (Vector((p.x - C.x, p.y - C.y, 0))).length < DRUM_R + 4.5: continue
        r = 2.4 + 0.5 * math.sin(2.7 * k)
        tube('crown_planter_%02d' % k, r, r, p.z, p.z + 0.95, STONE, MC, segs=28, cap_top=False, cx=p.x, cy=p.y)
        me = bpy.data.meshes.new('crown_planter_soil_%02d' % k); bm = bmesh.new()
        top = [bm.verts.new((p.x + (r - 0.25) * math.cos(2 * PI * j / 28), p.y + (r - 0.25) * math.sin(2 * PI * j / 28), p.z + 0.88)) for j in range(28)]
        bm.faces.new(top); newmesh('crown_planter_soil_%02d' % k, bm, MC, GREEN)
        planters.append((p, r))
        if palm:
            o = bpy.data.objects.new('roof_palm_%02d' % k, palm); put(o, DC)
            o.location = (p.x, p.y, p.z + 0.9); o.scale = (0.72, 0.72, 0.72)
        if shrub:
            for j in range(3):
                o = bpy.data.objects.new('det_crown_shrub_%02d_%d' % (k, j), shrub); put(o, DC)
                o.location = (p.x + (j - 1) * r * 0.45, p.y + 0.4 * math.sin(j + k), p.z + 1.15)
                o.scale = (0.5, 0.5, 0.4)

    # C-shaped banquette pods + round tables (aerial: pods ~4.4 m across, tables ~1.3 m)
    def banquette(name, p, a0):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        r0, r1, hgt = 1.75, 2.35, 0.95
        segs = 26; span = 1.55 * PI
        a_ = [a0 - span / 2 + span * k / segs for k in range(segs + 1)]
        lo_i = [bm.verts.new((p.x + r0 * math.cos(a), p.y + r0 * math.sin(a), p.z)) for a in a_]
        lo_o = [bm.verts.new((p.x + r1 * math.cos(a), p.y + r1 * math.sin(a), p.z)) for a in a_]
        hi_i = [bm.verts.new((p.x + r0 * math.cos(a), p.y + r0 * math.sin(a), p.z + hgt * 0.48)) for a in a_]
        hi_o = [bm.verts.new((p.x + r1 * math.cos(a), p.y + r1 * math.sin(a), p.z + hgt)) for a in a_]
        for k in range(segs):
            bm.faces.new((lo_i[k], lo_i[k + 1], hi_i[k + 1], hi_i[k]))
            bm.faces.new((hi_i[k], hi_i[k + 1], hi_o[k + 1], hi_o[k]))
            bm.faces.new((hi_o[k], hi_o[k + 1], lo_o[k + 1], lo_o[k]))
            bm.faces.new((lo_o[k], lo_o[k + 1], lo_i[k + 1], lo_i[k]))
        return newmesh(name, bm, DC, SEAT)

    placed = []
    for k in range(N_BANQ):
        t = 2 * PI * (k + 0.25) / N_BANQ + 0.4
        q = plan_pt(t, 1.0, -11.0); p = Vector((q.x, q.y, roofz(q.y) + 0.12))
        if Vector((p.x - C.x, p.y - C.y, 0)).length < DRUM_R + 4.0: continue
        banquette('det_crown_banquette_%02d' % k, p, math.atan2(-p.y + C.y, -p.x + C.x))
        tube('det_crown_table_b%02d' % k, 0.12, 0.12, p.z, p.z + 0.72, SEAT, DC, segs=10, cx=p.x, cy=p.y)
        tube('det_crown_tabletop_b%02d' % k, 0.70, 0.70, p.z + 0.72, p.z + 0.78, SEAT, DC, segs=20, cap_top=True, cx=p.x, cy=p.y)
        placed.append(p)
    for k in range(N_TABLE):
        t = 2 * PI * (k + 0.5) / N_TABLE + 0.9
        q = plan_pt(t, 1.0, -8.5); p = Vector((q.x, q.y, roofz(q.y) + 0.12))
        if Vector((p.x - C.x, p.y - C.y, 0)).length < DRUM_R + 3.5: continue
        if any((p - o).length < 5.0 for o in placed): continue
        tube('det_crown_table_%02d' % k, 0.11, 0.11, p.z, p.z + 0.72, SEAT, DC, segs=10, cx=p.x, cy=p.y)
        tube('det_crown_tabletop_%02d' % k, 0.62, 0.62, p.z + 0.72, p.z + 0.77, SEAT, DC, segs=20, cap_top=True, cx=p.x, cy=p.y)
        for j in range(4):
            a = 2 * PI * j / 4 + k
            tube('det_crown_chair_%02d_%d' % (k, j), 0.26, 0.26, p.z, p.z + 0.46, SEAT, DC, segs=10,
                 cap_top=True, cx=p.x + 1.15 * math.cos(a), cy=p.y + 1.15 * math.sin(a))
        placed.append(p)

    # ================= strap landing anchors =================
    # Where the facade straps meet the ring. Taken at the ring points closest to
    # the cast's own east and west crown transitions, plus the two quarter points,
    # with the local band frame and section so the straps continue the same cast.
    anchors = []
    n = len(LOOP)
    def ring_index(q):
        return min(range(n), key=lambda i: (LOOP[i] - Vector(q)).length)
    targets = [('east_transition', (16.0, -8.9, 212.0)),      # cast: East_crown_transition head
               ('west_transition', (-16.4, -4.8, 212.0)),     # cast: West_crown_transition head
               ('south_apex', (0.0, -27.8, 220.7)),           # the raised south point
               ('north', (0.0, 3.4, 212.6))]
    for name, q in targets:
        i = ring_index(q)
        p = LOOP[i]; t = (LOOP[(i + 1) % n] - LOOP[i - 1]).normalized()
        rad = Vector((p.x - HP_C[0], p.y - HP_C[1], 0.0)).normalized()
        bv = (rad - t * rad.dot(t)).normalized()               # across the ring, radial
        nv = t.cross(bv).normalized()                          # the band's depth axis
        anchors.append(dict(name=name, point=[round(v, 4) for v in p],
                            tangent=[round(v, 4) for v in t],
                            radial_axis=[round(v, 4) for v in bv],
                            depth_axis=[round(v, 4) for v in nv],
                            radial_thickness=SUIT_D, depth=SUIT_W,
                            # kept under the older key names so the strap suit keeps reading this file
                            width_axis=[round(v, 4) for v in nv],
                            thick_axis=[round(v, 4) for v in bv],
                            width=SUIT_W, thickness=SUIT_D))
    json.dump(dict(
        note='Landing points on the Isabella crown ring for the facade straps. '
             'Model frame, metres. The ring centreline is traced from the model video '
             'through the solved cameras. Its section is build_tower.py\'s own '
             'SUIT_W x SUIT_D (corner radius SUIT_R), turned the same way as the straps '
             '- broad face outward - so the ring and the straps are one cast. '
             'radial_thickness is across the radius, depth is normal to the ring.',
        band=dict(width=SUIT_W, thickness=SUIT_D, corner_radius=SUIT_R, taper=1.0, profile='rounded_rect'),
        ring=dict(centre=[HP_C[0], HP_C[1], round(sum(p.z for p in LOOP) / n, 3)],
                  plan_radius=round(RING_R, 3),
                  z_min=round(min(p.z for p in LOOP), 3), z_max=round(max(p.z for p in LOOP), 3),
                  radial_thickness=SUIT_D, depth=SUIT_W, corner_radius=SUIT_R, profile='rounded_rect',
                  source='traced from the model video through the solved cameras'),
        helipad=dict(centre=[HP_C[0], HP_C[1], round(HPZ, 3)], radius=HP_R, deck_z=round(HPZ, 3),
                     drum_radius=DRUM_R, drum_base_z=round(Z0, 3), edge_lights=HP_LIGHTS,
                     restaurant_z=[round(Z0, 3), round(Z_G, 3)], louvre_z=[round(Z_G, 3), round(Z_L, 3)]),
        anchors=anchors,
        centreline=[[round(v, 3) for v in p] for p in LOOP[::4]],
    ), open(os.path.join(HERE, 'crown_anchors.json'), 'w'), indent=1)

    print('CROWN ring r %.2f  z %.1f-%.1f  helipad z %.1f r %.1f  drum base %.1f  anchors %d'
          % (RING_R, min(p.z for p in LOOP), max(p.z for p in LOOP), HPZ, HP_R, Z0, len(anchors)))
