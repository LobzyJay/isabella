import bpy, bmesh, math, random, sys, os, time
from mathutils import Vector
random.seed(7)
OUT = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '/tmp/isabella.png'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection

# ---------- materials ----------
def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items(): p.inputs[k].default_value = v
    return m, p

WHITE, _ = mat('White', **{'Base Color': (0.83, 0.75, 0.64, 1), 'Roughness': 0.21, 'Metallic': 0.05, 'Coat Weight': 0.5, 'Coat Roughness': 0.03, 'Specular IOR Level': 0.75})   # lacquered ivory: reflects sky above, gold below   # #E5E2DA satin ivory
RAIL, _ = mat('RailGlass', **{'Base Color': (0.9, 0.95, 1.0, 1), 'Roughness': 0.0, 'Transmission Weight': 1.0, 'IOR': 1.2})
LEAF, _ = mat('Leaf', **{'Base Color': (0.09, 0.2, 0.05, 1), 'Roughness': 0.6, 'Subsurface Weight': 0.2})
TRUNK, _ = mat('Trunk', **{'Base Color': (0.32, 0.24, 0.16, 1), 'Roughness': 0.8})
GROUND, _ = mat('Ground', **{'Base Color': (0.006, 0.008, 0.014, 1), 'Roughness': 0.45, 'Specular IOR Level': 0.4})   # dark reflective water
WATER, _ = mat('Water', **{'Base Color': (0.6, 0.8, 1, 1), 'Emission Color': (0.6, 0.85, 1, 1), 'Emission Strength': 3.0, 'Roughness': 0.05})

Z0_MAT, FH_MAT = 7.0, float(os.environ.get('FH', 2.15))   # keep in sync with Z0 / FH below
def core_material(name, density=110, strength=2.6, z0=7.0, fh=2.33, bays=36):
    """window glazing: ceiling-lit rooms (bright at the top of each floor, fading down so the glass
    reflects the sky below), per-apartment occupancy and colour temperature, reflective blue glass"""
    m, p = mat(name, **{'Base Color': (0.015, 0.03, 0.07, 1), 'Roughness': 0.025, 'Metallic': 0.0, 'Specular IOR Level': 1.0, 'IOR': 1.52})
    nt = m.node_tree; N = nt.nodes; L = nt.links
    M = lambda op, a=None, b=None: (lambda n: (setattr(n, 'operation', op), n)[1])(N.new('ShaderNodeMath'))
    def math(op, x, y):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'RADIAL'; L.new(tc.outputs['Object'], grad.inputs['Vector'])
    # mullion mask
    pane = math('GREATER_THAN', math('FRACT', math('MULTIPLY', grad.outputs['Fac'], density), None), 0.14)
    # floor-relative height 0 (floor) .. 1 (ceiling)
    fl = math('DIVIDE', math('SUBTRACT', sep.outputs['Z'], z0), fh)
    fz = math('FRACT', fl, None); fidx = math('FLOOR', fl, None)
    ceil = N.new('ShaderNodeMapRange'); ceil.interpolation_type = 'SMOOTHSTEP'
    ceil.inputs['From Min'].default_value = 0.30; ceil.inputs['From Max'].default_value = 0.95
    ceil.inputs['To Min'].default_value = 0.18; ceil.inputs['To Max'].default_value = 1.0; L.new(fz, ceil.inputs['Value'])
    # apartment cell = (bay, floor) -> random value
    bay = math('FLOOR', math('MULTIPLY', grad.outputs['Fac'], bays), None)
    comb = N.new('ShaderNodeCombineXYZ'); L.new(bay, comb.inputs['X']); L.new(fidx, comb.inputs['Y'])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(comb.outputs['Vector'], wn.inputs['Vector'])
    comb2 = N.new('ShaderNodeCombineXYZ'); L.new(bay, comb2.inputs['X']); L.new(fidx, comb2.inputs['Y']); comb2.inputs['Z'].default_value = 7.0
    wn2 = N.new('ShaderNodeTexWhiteNoise'); wn2.noise_dimensions = '3D'; L.new(comb2.outputs['Vector'], wn2.inputs['Vector'])
    # occupancy: ~8% dark, the rest 55%..100%
    lvl = N.new('ShaderNodeMapRange'); lvl.inputs['From Min'].default_value = 0.08; lvl.inputs['From Max'].default_value = 1.0
    lvl.inputs['To Min'].default_value = 0.55; lvl.inputs['To Max'].default_value = 1.0; L.new(wn.outputs['Value'], lvl.inputs['Value'])
    on = math('GREATER_THAN', wn.outputs['Value'], 0.08)
    occ = math('ADD', math('MULTIPLY', lvl.outputs[0], on), math('MULTIPLY', math('SUBTRACT', 1.0, on), 0.06))
    # colour temperature per apartment: 2700K amber .. 3300K soft gold
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (1.0, 0.52, 0.18, 1); ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].color = (1.0, 0.76, 0.48, 1); ramp.color_ramp.elements[1].position = 1.0
    L.new(wn2.outputs['Value'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], p.inputs['Emission Color'])
    st = math('MULTIPLY', math('MULTIPLY', math('MULTIPLY', pane, ceil.outputs[0]), occ), strength)
    L.new(st, p.inputs['Emission Strength'])
    return m
def thin_glass(name, tint=(0.86, 0.85, 0.82), rough=0.06):
    """single-surface architectural glass: Fresnel mix of tinted transparency and sky reflection, no emission"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader')
    fr = N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint, 1)
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough; gl.inputs['Color'].default_value = (0.92, 0.96, 1.0, 1) if os.environ.get('HDRI', 'none') == 'none' else tuple(float(x) for x in os.environ.get('GLASS_TINT', '0.3,0.8,1.5').split(',')) + (1,)   # blue-coated glazing over the real sky   # pale-blue sky sheen, as in the reference
    # boost reflection a touch above pure Fresnel so the blue sky reads on the facade
    boost = N.new('ShaderNodeMath'); boost.operation = 'MULTIPLY_ADD'; boost.inputs[1].default_value = 3.0; boost.inputs[2].default_value = float(os.environ.get('GLASS_REFL', 0.48))
    L.new(fr.outputs[0], boost.inputs[0])
    # per-floor gradient, as in the reference: each pane mirrors the blue sky near its head and shows the warm room near the sill
    _tc = N.new('ShaderNodeTexCoord'); _sx = N.new('ShaderNodeSeparateXYZ'); L.new(_tc.outputs['Object'], _sx.inputs[0])
    _f = N.new('ShaderNodeMath'); _f.operation = 'MULTIPLY_ADD'; _f.inputs[1].default_value = 1.0/FH_MAT; _f.inputs[2].default_value = -Z0_MAT/FH_MAT
    L.new(_sx.outputs['Z'], _f.inputs[0]); _fr = N.new('ShaderNodeMath'); _fr.operation = 'FRACT'; L.new(_f.outputs[0], _fr.inputs[0])
    _mr = N.new('ShaderNodeMapRange'); _mr.interpolation_type = 'SMOOTHSTEP'; _mr.inputs['From Min'].default_value = float(os.environ.get('HEAD_FROM', 0.22)); _mr.inputs['From Max'].default_value = 0.95
    _mr.inputs['To Min'].default_value = -0.45; _mr.inputs['To Max'].default_value = float(os.environ.get('GLASS_HEAD', 0.45)); L.new(_fr.outputs[0], _mr.inputs['Value'])
    _ad = N.new('ShaderNodeMath'); _ad.operation = 'ADD'; _ad.use_clamp = True; L.new(boost.outputs[0], _ad.inputs[0]); L.new(_mr.outputs[0], _ad.inputs[1])
    L.new(_ad.outputs[0], mix.inputs[0])
    # sheer lit curtains behind the glass: you sense warm light but can't see straight into the rooms
    _em = N.new('ShaderNodeEmission'); _em.inputs['Color'].default_value = (1.0, 0.8, 0.58, 1)   # warm-white sheer curtains
    _cm = N.new('ShaderNodeMixShader')
    # per-apartment state, same cells as interior_material: lights off (dark glass) / lit with sheer curtain / lit, curtain open
    def _m(op, x, y=None):
        n_ = N.new('ShaderNodeMath'); n_.operation = op
        for i_, v_ in enumerate((x, y)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): n_.inputs[i_].default_value = v_
            else: L.new(v_, n_.inputs[i_])
        return n_.outputs[0]
    _tcg = N.new('ShaderNodeTexCoord'); _sg = N.new('ShaderNodeSeparateXYZ'); L.new(_tcg.outputs['Object'], _sg.inputs[0])
    _gr = N.new('ShaderNodeTexGradient'); _gr.gradient_type = 'RADIAL'; L.new(_tcg.outputs['Object'], _gr.inputs['Vector'])
    _bay = _m('FLOOR', _m('MULTIPLY', _gr.outputs['Fac'], 18)); _fi = _m('FLOOR', _m('DIVIDE', _m('SUBTRACT', _sg.outputs['Z'], Z0_MAT), FH_MAT))
    def _cell(seed):
        c_ = N.new('ShaderNodeCombineXYZ'); L.new(_bay, c_.inputs['X']); L.new(_fi, c_.inputs['Y']); c_.inputs['Z'].default_value = seed
        w_ = N.new('ShaderNodeTexWhiteNoise'); w_.noise_dimensions = '3D'; L.new(c_.outputs['Vector'], w_.inputs['Vector']); return w_.outputs['Value']
    _h = _m('MINIMUM', _m('ADD', _cell(1.0), _m('MULTIPLY', _m('MAXIMUM', _m('DIVIDE', _m('SUBTRACT', 12.0, _fi), 12.0), 0.0), 0.3)), 0.999)
    _lit = _m('GREATER_THAN', _h, 0.25)                                  # same threshold as the rooms: off = dark glass
    _closed = _m('GREATER_THAN', _cell(5.0), float(os.environ.get('OPEN_FRAC', 0.35)))   # ~35% of lit rooms have the curtain open
    L.new(_m('MULTIPLY', _m('MULTIPLY', _lit, _closed), float(os.environ.get('CURTAIN_S', 0.45))), _em.inputs['Strength'])
    L.new(_m('MULTIPLY', _closed, float(os.environ.get('CURTAIN', 0.3))), _cm.inputs[0])
    L.new(tr.outputs[0], _cm.inputs[1]); L.new(_em.outputs[0], _cm.inputs[2])
    L.new(_cm.outputs[0], mix.inputs[1]); L.new(gl.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
    return m

def interior_material(name, strength, base, z0, fh, bays=18):
    """room surfaces behind the glass: deterministic occupancy 60% lit / 25% dim / 15% dark, 2700-3200K"""
    m, p = mat(name, **{'Base Color': (*base, 1), 'Roughness': 0.8})
    nt = m.node_tree; N = nt.nodes; L = nt.links
    def math(op, x, y=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'RADIAL'; L.new(tc.outputs['Object'], grad.inputs['Vector'])
    bay = math('FLOOR', math('MULTIPLY', grad.outputs['Fac'], bays)); fidx = math('FLOOR', math('DIVIDE', math('SUBTRACT', sep.outputs['Z'], z0), fh))
    def cellnoise(seed):
        c = N.new('ShaderNodeCombineXYZ'); L.new(bay, c.inputs['X']); L.new(fidx, c.inputs['Y']); c.inputs['Z'].default_value = seed
        w = N.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '3D'; L.new(c.outputs['Vector'], w.inputs['Vector']); return w.outputs['Value']
    h = cellnoise(1.0); h2 = cellnoise(9.0)
    # lower half of the tower leans toward lit rooms (busier floors near the podium), still mixed
    lowbias = math('MULTIPLY', math('MAXIMUM', math('DIVIDE', math('SUBTRACT', 12.0, fidx), 12.0), 0.0), 0.3)
    h = math('MINIMUM', math('ADD', h, lowbias), 0.999)
    lvl = math('ADD', math('ADD', 0.0, math('MULTIPLY', math('GREATER_THAN', h, 0.25), 0.5)),
               math('MULTIPLY', math('GREATER_THAN', h, 0.45), math('ADD', 0.35, math('MULTIPLY', h, 0.2))))   # some rooms dark (reflective blue), some dim, most lit   # even warm glow, gentle room-to-room variation (reference)   # 30% dark / 30% dim / 40% lit
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (1.0, 0.46, 0.1, 1); ramp.color_ramp.elements[1].color = (1.0, 0.62, 0.24, 1)   # yellow-amber: stays gold behind blue glass, not pink
    L.new(h2, ramp.inputs['Fac']); L.new(ramp.outputs['Color'], p.inputs['Emission Color'])
    _vo = N.new('ShaderNodeTexVoronoi'); _vo.inputs['Scale'].default_value = float(os.environ.get('LAMP_SCALE', 1.1)); L.new(tc.outputs['Object'], _vo.inputs['Vector'])
    _hot = N.new('ShaderNodeMapRange'); _hot.inputs['From Min'].default_value = 0.0; _hot.inputs['From Max'].default_value = 0.18
    _hot.inputs['To Min'].default_value = 2.6; _hot.inputs['To Max'].default_value = 0.75; L.new(_vo.outputs['Distance'], _hot.inputs['Value'])   # ceiling downlights / lamps: rooms read lived-in
    L.new(math('MULTIPLY', math('MULTIPLY', lvl, strength), _hot.outputs[0]), p.inputs['Emission Strength'])
    return m

GLASS = thin_glass('Glazing')
CORE = GLASS
INT_CEIL = interior_material('InteriorCeiling', float(os.environ.get('INT_C', 5.0)), (0.7, 0.42, 0.18), Z0_MAT, FH_MAT)
INT_WALL = interior_material('InteriorWall', float(os.environ.get('INT_W', 3.0)), (0.35, 0.2, 0.1), Z0_MAT, FH_MAT)
SOFG, sp = mat('SoffitGlow', **{'Base Color': (0.8, 0.46, 0.16, 1), 'Roughness': 0.35, 'Emission Color': (1.0, 0.42, 0.09, 1)})
_nt = SOFG.node_tree; _tc = _nt.nodes.new('ShaderNodeTexCoord'); _vo = _nt.nodes.new('ShaderNodeTexVoronoi'); _vo.inputs['Scale'].default_value = 0.9
_nt.links.new(_tc.outputs['Object'], _vo.inputs['Vector'])
_mr = _nt.nodes.new('ShaderNodeMapRange'); _mr.inputs['From Min'].default_value = 0.0; _mr.inputs['From Max'].default_value = 0.22
_mr.inputs['To Min'].default_value = float(os.environ.get('SOF_HOT', 4.0)); _mr.inputs['To Max'].default_value = float(os.environ.get('SOF_WASH', 0.55))     # downlight hotspots over a warm wash
_nt.links.new(_vo.outputs['Distance'], _mr.inputs['Value']); _nt.links.new(_mr.outputs[0], sp.inputs['Emission Strength'])
LED, _ = mat('LED', **{'Base Color': (1, 0.7, 0.4, 1), 'Emission Color': (1.0, 0.55, 0.2, 1), 'Emission Strength': float(os.environ.get('LED_S', 3.0))})
LOBBY = GLASS
LOBBY_INT = interior_material('LobbyInterior', 9.0, (0.9, 0.8, 0.65), -50.0, 100.0, bays=1)

def link(name, me, m):
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o); return o

# ---------- shape functions ----------
A, B = 9.2, 7.6          # tower ellipse half-axes
FLOORS, FH, Z0 = int(os.environ.get('FLOORS', 25)), float(os.environ.get('FH', 2.15)), 7.0   # reference: ~25 storeys
SEG = int(os.environ.get('SEG', 320))   # 320 = HD master; SEG=160 for the light web build

SPINE = -1.13   # centre angle of the glass drum (front-right)
def smooth(e0, e1, x):
    x = max(0.0, min(1.0, (x-e0)/(e1-e0))); return x*x*(3-2*x)

def ell(t, a, b):
    return a*b/math.sqrt((b*math.cos(t))**2 + (a*math.sin(t))**2)

# ---- measured plan: radius table from the 8-view silhouette solve (ref/plan_table.json) ----
import json as _json
_PT = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'plan_table.json')))
_T = _PT['r_over_h']; _NZ, _NT = _PT['NZ'], _PT['NT']
for _row in _T:                                   # clamp bad silhouette rows
    _med = sorted(_row)[len(_row)//2]
    for _i, _v in enumerate(_row): _row[_i] = min(max(_v, 0.85*_med), 1.15*_med)
HW = FLOORS*FH + 2.0                              # world height the silhouettes span
BODY_ZF = 0.55                                    # below this height the body keeps its full mid-tower width
PLAN_A, PLAN_B = float(os.environ.get('PLAN_A', 11.4)), float(os.environ.get('PLAN_B', 10.1))   # squircle body: square form easing into curves
PLAN_N = float(os.environ.get('PLAN_N', 3.4))
def sq_r(t, a=None, b=None, n=None):
    a = a or PLAN_A; b = b or PLAN_B; n = n or PLAN_N
    return 1.0/((abs(math.cos(t))/a)**n + (abs(math.sin(t))/b)**n)**(1.0/n)
DRUM_R, DRUM_PROJ, FILLET = float(os.environ.get('DRUM_R', 5.25)), float(os.environ.get('DRUM_PROJ', 1.8)), float(os.environ.get('FILLET', 1.8))
def _drum_r(t):
    """true circular drum: circle of radius DRUM_R whose face projects DRUM_PROJ past the body at SPINE; polar radius along direction t"""
    d0 = sq_r(SPINE) + DRUM_PROJ - DRUM_R
    cx, cy = d0*math.cos(SPINE), d0*math.sin(SPINE); ux, uy = math.cos(t), math.sin(t)
    b_ = ux*cx + uy*cy; disc = b_*b_ - (cx*cx + cy*cy) + DRUM_R*DRUM_R
    return b_ + math.sqrt(disc) if disc > 0 else 0.0
def plan_r(t):
    """clean form: ellipse body unioned with the circular drum through a soft fillet (no traced noise)"""
    a_, b_ = sq_r(t), _drum_r(t)
    return 0.5*(a_ + b_ + math.sqrt((a_ - b_)**2 + FILLET*FILLET)) - 0.5*FILLET*(1 - min(1.0, abs(a_ - b_)/FILLET)) if b_ > 0 else a_
def measured_r(t, zf):
    if not os.environ.get('TRACED_PLAN'): return sq_r(t)
    zf = BODY_ZF*(_NZ-1);   # one plate size for the whole body: straight sides, no bulge or taper
    z0 = int(zf); z1 = min(z0+1, _NZ-1); fz = zf - z0
    u = (t % (2*math.pi))/(2*math.pi)*_NT; i0 = int(u) % _NT; i1 = (i0+1) % _NT; fu = u - int(u)
    v = lambda z: _T[z][i0]*(1-fu) + _T[z][i1]*fu
    return (v(z0)*(1-fz) + v(z1)*fz)*(22*2.33 + 2.0)*1.07*float(os.environ.get('PLAN_S', 1.08))   # plan size fixed to the measured tower, widened slightly for the reference proportion

SPINE2 = SPINE + math.pi                          # second, narrower glass zone on the opposite side
def glass_mask(t):
    d1 = abs(math.atan2(math.sin(t - SPINE), math.cos(t - SPINE)))
    d2 = abs(math.atan2(math.sin(t - SPINE2), math.cos(t - SPINE2)))
    return max(1 - smooth(float(os.environ.get('DRUM_W0', 0.42)), float(os.environ.get('DRUM_W1', 0.58)), d1), 1 - smooth(0.26, 0.4, d2))

DRUM_OUT = float(os.environ.get('DRUM_OUT', 1.12))
def drum_m(t, k):
    c = k - (FLOORS - NCROWN)
    return glass_mask(t)*(1 - smooth(NCROWN - 3.0, NCROWN - 1.0, max(0, c)))   # flush drum glass in the body; crown tiers go back to normal rooms with balconies
def _circ_r(t, ang, dist, R):
    """polar radius along t of a circle centred at (dist, ang) with radius R (0 if the ray misses)"""
    cx, cy = dist*math.cos(ang), dist*math.sin(ang); b_ = math.cos(t)*cx + math.sin(t)*cy
    disc = b_*b_ - (cx*cx + cy*cy) + R*R
    return b_ + math.sqrt(disc) if disc > 0 else 0.0
def _smax(a_, b_, f):
    if b_ <= 0: return a_
    return 0.5*(a_ + b_ + math.sqrt((a_ - b_)**2 + f*f)) - 0.5*f*(1 - min(1.0, abs(a_ - b_)/f))
def outer_r(t, k):
    if not os.environ.get('TRACED_PLAN') and os.environ.get('CROWN_PLAN', 'concentric') == 'concentric':
        # clean rule (reference): body floors = squircle ∪ drum; crown tiers = body ∪ a circle concentric with a glass
        # cylinder at the crest end, each tier stepping out a constant amount; the floor under the top is tucked in,
        # the top cap overhangs most. No ad-hoc bumps.
        c = k - (FLOORS - NCROWN)
        gk = min(k, FLOORS - NCROWN)                                          # right-flank lean grows up the body, frozen at the crown
        g = smooth(float(os.environ.get('GROW_FROM', 0.5)), 1.0, gk/float(FLOORS))
        lean = float(os.environ.get('GROW', 1.2))*g*g*max(0.0, math.cos(t - float(os.environ.get('GROW_DIR', 0.15))))**2
        r = plan_r(t) + lean
        if c <= 0: return r
        R_END = float(os.environ.get('END_R', 3.8))
        cdist = plan_r(CREST) + lean*0 - R_END + float(os.environ.get('END_PROJ', 0.4))
        ov = float(os.environ.get('TIER_OV', 0.3))*c
        if k == FLOORS - 1: ov -= float(os.environ.get('SUB_TUCK', 0.0))
        if k >= FLOORS: ov += float(os.environ.get('CAP_OV', 0.0))
        return _smax(r, _circ_r(t, CREST, cdist, R_END + ov), float(os.environ.get('END_FILLET', 2.0)))
    if k >= FLOORS: t = t - math.radians(float(os.environ.get('TOP_ROT', 5)))   # top platform turned slightly to the right on its own axis
    kk = max(0, k - (FLOORS - NCROWN))             # wave only drifts inside the crown; body floors stack dead straight
    w = 1.0 if not os.environ.get('TRACED_PLAN') else 1 + 0.03*math.sin(2*t + 0.22*kk) + 0.02*math.sin(3*t - 0.13*kk + 1.0)   # no wobble: every body floor identical
    c = k - (FLOORS - NCROWN)
    m = glass_mask(t)          # drum runs the full height, up under the crown cap
    _dd = math.atan2(math.sin(t - SPINE), math.cos(t - SPINE)); _W = float(os.environ.get('DRUM_BW', 0.8))
    bulge = math.cos(min(abs(_dd)/_W, 1.0)*math.pi/2)**2      # rounded barrel: glass curves away toward the back at both edges
    r = plan_r(t) if not os.environ.get('TRACED_PLAN') else measured_r(t, (k*FH)/HW) * (w*(1-m) + 1.0*m) * (1 + (DRUM_OUT - 1)*bulge)
    if c > 0:                      # crown floors swell into a round lobe at the crest (the wave's rounded end)
        lobe = (0.5 + 0.5*math.cos(t - CREST))**3
        # offset tiers: each crown tier is smaller and shifted toward the crest, so it never sits straight above the one below
        ct = max(0, c - (NCROWN - 2))       # only the top two tiers step in (reference: left edge stays near-vertical)
        r = r*(1 - float(os.environ.get('TIER_SHRINK', 0.0))*ct) + float(os.environ.get('TIER_SHIFT', 0.3))*ct*max(0.0, math.cos(t - CREST)) \
            + float(os.environ.get('NOSE', 0.3))*ct*(0.5 + 0.5*math.cos(t - CREST))**4 \
            + float(os.environ.get('LOBE_OUT', 0.2))*ct*math.exp(-((math.atan2(math.sin(t - CREST), math.cos(t - CREST)) + 1.6)/0.55)**2)   # crest nose overhangs; left lobe steps out past the body          # each crown floor a little bigger; the top deck is the largest
    # reference: from about mid-height the right flank leans progressively outward, so the top grows to the right
    _g = smooth(float(os.environ.get('GROW_FROM', 0.5)), 1.0, k/float(FLOORS))
    r += float(os.environ.get('GROW', 1.2))*_g*_g*max(0.0, math.cos(t - float(os.environ.get('GROW_DIR', 0.15))))**2
    if k == FLOORS - 1: r *= float(os.environ.get('SUB_S', 0.94))   # second-to-last platform smaller ...
    if k >= FLOORS:
        r *= float(os.environ.get('TOP_S', 1.0))       # ... so the top platform overhangs it as a cap
        r += float(os.environ.get('CAP_NOSE', 1.6))*(0.5 + 0.5*math.cos(t - CREST))**4   # long cap with a strong rounded nose overhanging the drum at the crest
    return r

CREST = float(os.environ.get('CREST', -0.62))   # crest ~85% across from the hero camera             # swoop peaks on the right side, just behind the glass drum
NCROWN = int(os.environ.get('NCROWN', 7))      # guide: Swell 01 (N-2), Swell 02 (N-1), Crown (N)
SLAB_T = float(os.environ.get('SLAB_T', 0.55))   # review: crisp blade-like band, ~half the old weight
GAP = 0.75               # min clear height between crown ribbons
ROOF_RISE, ROOF_CURL = 4.0, 2.2
ROOF_DROP = 0.9
def roof_lift(t, rho=1.0):
    # breaking wave: rises from the low end to a crest, then curls down over the far edge
    u = 0.5 + 0.5*rho*math.cos(t - CREST)             # 0 low end .. 1 crest side
    x = 2*u - 1
    return (0.15 + ROOF_RISE*u + ROOF_CURL*max(0.0, x)**3
            - ROOF_DROP*smooth(0.9, 1.0, u)*rho - 0.45*(1 - rho*rho))
def roof_plan(t):
    # teardrop: full and round at the high end, tapering at the low end
    return 0.76 + 0.22*(0.5 + 0.5*math.cos(t - CREST))**1.3

CROWN_RISE = float(os.environ.get('CROWN_RISE', 12.0))   # guide: crown +5.0 m at the crest (storey 2.33 u ~ 3.5 m)
PEAKP = 2.4
LOBE = 0.02
def crown_profile(t):
    # gentle S in elevation: low end, small hump, then rising to the crest over the lobe
    x = math.cos(t - CREST); u = 0.5 + 0.5*x
    hump = 0.18*math.exp(-((math.atan2(math.sin(t - CREST - 2.3), math.cos(t - CREST - 2.3)))**2)/0.35)
    return u**1.35 + hump

def crown_profile_src(t):
    """measured from the source render: long gradual rise from the left shoulder to a crest ~75% across,
    then a steep breaking-wave drop on the right; flat (0) round the back"""
    d = math.atan2(math.sin(t - CREST), math.cos(t - CREST))     # 0 at crest, negative = left of crest (front view)
    d = min(0.0, d + float(os.environ.get('PLAT_L', 0.2))) if d < 0 else max(0.0, d - float(os.environ.get('PLAT_R', 0.35)))   # short level platform at the crest only (flat top for the LED ring); the left keeps its S
    # smooth lopsided bump: zero slope at the crest (rounded top), wide gentle rise on the left, short fall on the right
    if os.environ.get('PROFILE', 'ramp') == 'ramp':   # reference: one long tilted ramp, lowest at the far left, rising to a flat crest at the right
        base = max(0.0, 1 + d/float(os.environ.get('RAMP_W', 2.4)))**float(os.environ.get('RAMP_P', 1.25)) if d <= 0 else math.exp(-(d/float(os.environ.get('RIGHT_W', 1.5)))**4)   # tier ends stay level past the crest (rounded plan noses, no drooping cowl)
    else:
        base = math.exp(-(d/float(os.environ.get('LEFT_W', 0.8)))**2) if d <= 0 else math.exp(-(d/0.5)**3)   # broad flat-ish top, then a sharp roll-down
    hump = float(os.environ.get('LOBE_H', 0.0 if os.environ.get('PROFILE', 'ramp') == 'ramp' else 0.6))*math.exp(-((d + 1.55)/0.42)**2)     # rounded low lobe at the left end of the S                    # small shoulder hump on the left
    dip = (0.0 if os.environ.get('PROFILE', 'ramp') == 'ramp' else 0.06)*math.exp(-((d + 1.05)/0.22)**2)                   # gentle saddle before the sweep up to the crest
    return max(0.0, base + hump - dip)                                 # quick fall to the right of the crest

def deck_lift(t, k, rho=1.0):
    if k >= FLOORS: t = t - math.radians(float(os.environ.get('TOP_ROT', 5)))
    c = k - (FLOORS - NCROWN)
    if c <= 0: return 0.0
    amp = CROWN_RISE*min(1.0, c/NCROWN)**float(os.environ.get('AMP_P', 0.6))       # tiers rise nearly in parallel near the top (≈1 storey apart), most lift in the first crown floors              # wave only on the top two floors: full on the top, gentler below
    return amp*(crown_profile_src(t)*rho + 0.38*(1 - rho))      # edge follows the wave; the deck surface eases to a level centre

# ===================== CLEAN FORM SYSTEM (v9): one smooth plate, exact drum weight, affine lean, tilted crown plates =====================
CLEAN = not os.environ.get('TRACED_PLAN') and os.environ.get('FORM', 'clean') == 'clean'
if CLEAN:
    import bisect
    PLAN_N = float(os.environ.get('PLAN_N', 2.8))                 # softer squircle: corners never read as creases
    NCROWN = int(os.environ.get('NCROWN', 4))                      # crown starts 4 floors from the top (reference)
    CROWN_RISE = float(os.environ.get('CROWN_RISE', 6.6))   # about 3 storeys left end to crest
    SMK = float(os.environ.get('SMOOTH_K', 0.35))                  # blend width of the body/drum union (C-infinity)
    def plan_rw(t):
        a_, b_ = sq_r(t), _drum_r(t)
        if b_ <= 0: return a_, 0.0
        m_ = max(a_, b_); ea, eb = math.exp((a_ - m_)/SMK), math.exp((b_ - m_)/SMK)
        return m_ + SMK*math.log(ea + eb), eb/(ea + eb)            # smooth max + exact drum weight
    def plan_r(t): return plan_rw(t)[0]
    def plan_w(t): return plan_rw(t)[1]
    _XS = [plan_r(2*math.pi*i/1440)*math.cos(2*math.pi*i/1440) for i in range(1440)]
    _XL, _XR = min(_XS), max(_XS)
    def lean_s(k):                                                  # right flank leans out from mid-height, frozen at the crown
        g = smooth(float(os.environ.get('GROW_FROM', 0.5)), 1.0, min(k, FLOORS - NCROWN)/float(FLOORS))
        return float(os.environ.get('LEAN', 0.0))*g
    _LT = {}
    def _lean_r(t, sx):
        key = round(sx, 4)
        if key not in _LT:
            pts = []
            for i in range(2880):
                a = 2*math.pi*i/2880; r = plan_r(a); x, y = r*math.cos(a), r*math.sin(a)
                x = _XL + (x - _XL)*(1 + sx); pts.append((math.atan2(y, x), math.hypot(x, y)))
            pts.sort(); _LT[key] = ([q[0] for q in pts], [q[1] for q in pts])
        angs, rads = _LT[key]; t = math.atan2(math.sin(t), math.cos(t))
        i = bisect.bisect_left(angs, t) % len(angs); j = i - 1
        a0, a1 = angs[j], angs[i]; da = (a1 - a0) % (2*math.pi) or 1e-9
        f = ((t - a0) % (2*math.pi))/da
        return rads[j]*(1 - f) + rads[i]*f
    def outer_r(t, k):
        sx = lean_s(k)
        r = _lean_r(t, sx) if sx > 1e-4 else plan_r(t)
        if k == FLOORS - 1: r -= float(os.environ.get('SUB_TUCK', 0.3))   # floor under the cap tucked in: the cap overhangs it
        return r
    GK = float(os.environ.get('GLASS_K', 1.5))
    def plan_wg(t):                                                 # wider, gentle weight for the glass line only (same drum, no notch)
        a_, b_ = sq_r(t), _drum_r(t)
        if b_ <= 0: return 0.0
        x_ = (b_ - a_)/GK
        return 1.0/(1.0 + math.exp(-x_)) if x_ > -40 else 0.0
    def drum_m(t, k):                                               # flush-glass zone = where the drum curve is
        c = k - (FLOORS - NCROWN)
        return plan_wg(t)*(1 - smooth(-0.5, 0.5, c))      # drum glass ends at the body top; crown plates pass over it as terraces
    def crown_u(t, k, rho=1.0):                                     # screen-x position across the plate, 0 = left edge, 1 = right edge
        return (rho*outer_r(t, k)*math.cos(t) - _XL)/(_XR - _XL)
    def deck_lift(t, k, rho=1.0):                                   # tilted plates: low left, smooth rise, level crest over the last ~15%
        c = k - (FLOORS - NCROWN)
        if c <= 0: return 0.0
        amp = CROWN_RISE*min(1.0, c/NCROWN)**float(os.environ.get('AMP_P', 0.6))
        B0 = float(os.environ.get('RAMP_BASE', 0.25))                # low end raised: tiers stay parallel, about a storey apart, right to the left edge
        return amp*(B0 + (1 - B0)*smooth(float(os.environ.get('RAMP_U0', 0.0)), float(os.environ.get('RAMP_U1', 0.72)), crown_u(t, k, rho)))
    if '--kinktest' in sys.argv:
        def _turns(fn, n=2000):
            P = [(fn(2*math.pi*i/n)*math.cos(2*math.pi*i/n), fn(2*math.pi*i/n)*math.sin(2*math.pi*i/n)) for i in range(n)]
            H = [math.atan2(P[(i+1) % n][1]-P[i][1], P[(i+1) % n][0]-P[i][0]) for i in range(n)]
            T = [abs((H[i]-H[i-1]+math.pi) % (2*math.pi) - math.pi) for i in range(n)]
            return sorted(T)[n//2], max(T), sum(1 for x in T if math.degrees(x) > 2.0)
        ok = True
        for k in [0, FLOORS//2, FLOORS - NCROWN] + list(range(FLOORS - NCROWN + 1, FLOORS + 1)):
            med, mx, sp = _turns(lambda t, k=k: outer_r(t, k))
            good = mx < 3*med + 1e-9 or math.degrees(mx) < 2.0
            good = good and sp == 0; ok = ok and good
            print(f'KINK floor {k:2d}: median {math.degrees(med):.3f} deg, max {math.degrees(mx):.3f} deg, spikes>2deg {sp}  ->', 'PASS' if good else 'FAIL')
        for k in range(FLOORS - NCROWN + 1, FLOORS + 1):           # crown edge height must be smooth too
            Z = [deck_lift(2*math.pi*i/2000, k) for i in range(2000)]
            d2 = max(abs(Z[(i+1) % 2000] - 2*Z[i] + Z[i-1]) for i in range(2000))
            print(f'KINK crown height floor {k}: max 2nd diff {d2:.4f}', 'PASS' if d2 < 0.02 else 'FAIL'); ok = ok and d2 < 0.02
        print('KINKTEST', 'PASS' if ok else 'FAIL'); raise SystemExit
def crown_raw(t, k):
    return deck_lift(t, k, 1.0)

def base_dz(t, k):
    if not os.environ.get('TRACED_PLAN'): return 0.0     # disciplined: body slabs dead level
    return 0.12*math.sin(t - SPINE + 0.9) + 0.06*math.sin(2*t + 0.18*k)

_memo = {}
def edge_dz(t, k):
    key = (round(t, 6), k)
    if key in _memo: return _memo[key]
    v = base_dz(t, k) + crown_raw(t, k)
    if k > FLOORS - NCROWN:     # ribbons may never touch the one below
        v = max(v, edge_dz(t, k-1) - FH + GAP + 0.26)
    _memo[key] = v
    return v

def ring_slab(name, rout, rin, zf, thick, m):
    """closed band between inner and outer radius functions, warped in z by zf(t)"""
    bm = bmesh.new(); vs = []
    for i in range(SEG):
        t = 2*math.pi*i/SEG; ro, ri, z = rout(t), rin(t), zf(t)
        c, s = math.cos(t), math.sin(t)
        vs.append([bm.verts.new((ro*c, ro*s, z)), bm.verts.new((ro*c, ro*s, z+thick)),
                   bm.verts.new((ri*c, ri*s, z+thick)), bm.verts.new((ri*c, ri*s, z))])
    for i in range(SEG):
        a, b = vs[i], vs[(i+1) % SEG]
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j+1) % 4], a[(j+1) % 4]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = link(name, me, m)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = 0.12; bv.segments = 3; bv.limit_method = 'ANGLE'
    if name == 'canopy':                             # concealed canopy illumination + recessed ceiling lights
        me.materials.append(SOFG)
        for f in me.polygons:
            if f.normal.z < -0.8: f.material_index = 1
    return o

def wall_open(name, rf, z0f, z1f, m, keep, seg=SEG):
    """wall built only where keep(t) holds: open runs with clean square ends (balustrades stop at the flush drum glass)"""
    bm = bmesh.new(); bot, top, kp = [], [], []
    for i in range(seg):
        t = 2*math.pi*i/seg; r = rf(t); c, s = math.cos(t), math.sin(t)
        bot.append(bm.verts.new((r*c, r*s, z0f(t)))); top.append(bm.verts.new((r*c, r*s, z1f(t)))); kp.append(keep(t))
    for i in range(seg):
        j = (i+1) % seg
        if kp[i] and kp[j]: bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    return link(name, me, m)
def wall(name, rf, z0f, z1f, m, seg=SEG):
    bm = bmesh.new(); bot, top = [], []
    for i in range(seg):
        t = 2*math.pi*i/seg; r = rf(t); c, s = math.cos(t), math.sin(t)
        bot.append(bm.verts.new((r*c, r*s, z0f(t)))); top.append(bm.verts.new((r*c, r*s, z1f(t))))
    for i in range(seg):
        j = (i+1) % seg; bm.faces.new((bot[i], bot[j], top[j], top[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    return link(name, me, m)

# HD bush: ~150 individual leaves on a domed cluster + a dark inner volume (own RNG so seeds elsewhere stay stable)
def bush_mesh(nleaf=int(os.environ.get('BUSH_LEAVES', 150))):
    rng = random.Random(4)
    bm = bmesh.new()
    core = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.78)
    for i in range(nleaf):
        u = rng.random(); th = rng.random()*2*math.pi; ph = math.acos(1 - 1.35*u)      # mostly upper dome
        n = Vector((math.sin(ph)*math.cos(th), math.sin(ph)*math.sin(th), math.cos(ph)))
        c = n*rng.uniform(0.82, 1.02)
        tang = n.cross(Vector((0, 0, 1))); tang = tang.normalized() if tang.length > 1e-3 else Vector((1, 0, 0))
        tang.rotate(Matrix.Rotation(rng.uniform(-1.2, 1.2), 3, n))
        side = n.cross(tang).normalized(); L = rng.uniform(0.28, 0.42); W = L*0.32
        tip = c + tang*L + n*0.06
        vs = [bm.verts.new(c), bm.verts.new(c + tang*L*0.5 + side*W), bm.verts.new(tip), bm.verts.new(c + tang*L*0.5 - side*W)]
        bm.faces.new(vs)
    me = bpy.data.meshes.new('bush'); bm.to_mesh(me); bm.free(); me.materials.append(LEAF)
    for f in me.polygons: f.use_smooth = True
    return me
from mathutils import Matrix
shrub_me = bush_mesh()
def shrub_at(p, s):
    o = bpy.data.objects.new('shrub', shrub_me); col.objects.link(o)
    o.location = p; o.scale = (s, s, s*0.75); o.rotation_euler = (0, 0, random.random()*6)
PLANT_RNG = random.Random(int(os.environ.get('PLANT_SEED', 77)))
PLANT_KEEP = float(os.environ.get('PLANT_KEEP', 0.75))          # client: 25% fewer plants
def fit_plant(x, y, z, t, R, H, palm=False, palm_h=2.5, palm_fs=0.75, shrub_s=0.9):
    """physically fitted planting: nothing may pass through a slab, ceiling, glass or balustrade.
    R = free radius around the planter (to the glass behind / the rail in front), H = clear height above the planter base."""
    if PLANT_RNG.random() > PLANT_KEEP: return
    if palm:
        fs = min(palm_fs, R/3.25)                                # fronds reach ~2.8*1.15*fs sideways
        h = min(palm_h, H - 0.38 - 0.55*fs - 0.12)              # trunk + frond lift must stay under the slab above
        if fs >= 0.26 and h >= 0.9:
            planter_at((x, y, z + 0.2), t, 1.0); palm_at((x, y, z + 0.38), h, fs=fs); return
    s_ = min(shrub_s, R/1.05, (H - 0.62 - 0.1)/0.62)               # bush ~1.0*s wide, ~0.62*s tall above its centre
    if s_ >= 0.3:
        planter_at((x, y, z + 0.2), t, 1.0); shrub_at((x, y, z + 0.62), s_)
def frond_mesh(nseg=int(os.environ.get('FROND_SEG', 22)), L=2.8):
    """arched rachis with drooping leaflet pairs"""
    bm = bmesh.new()
    pt = lambda u: Vector((L*u, 0, 0.9*math.sin(u*math.pi*0.7) - 1.7*u*u))
    prev = None
    for i in range(nseg + 1):                       # rachis ribbon
        u = i/nseg; c = pt(u); w = 0.035*(1 - u) + 0.008
        row = (bm.verts.new(c + Vector((0, -w, 0))), bm.verts.new(c + Vector((0, w, 0))))
        if prev: bm.faces.new((prev[0], row[0], row[1], prev[1]))
        prev = row
    for i in range(1, nseg):                        # leaflets both sides
        u = i/nseg; c = pt(u); fwd = (pt(min(u + 0.02, 1)) - c).normalized()
        ll = 0.75*math.sin(math.pi*min(1, u*1.05)) + 0.12; lw = 0.055
        for sd in (-1, 1):
            out = Vector((0.35, sd*1.0, -0.55)).normalized()       # angled forward, out and drooping
            tip = c + out*ll + fwd*0.1
            mid = c + out*ll*0.5 + Vector((0, 0, 0.05))
            perp = fwd*lw
            bm.faces.new((bm.verts.new(c), bm.verts.new(mid + perp), bm.verts.new(tip), bm.verts.new(mid - perp)))
    me = bpy.data.meshes.new('frond'); bm.to_mesh(me); bm.free(); me.materials.append(LEAF)
    for f in me.polygons: f.use_smooth = True
    return me
FROND = frond_mesh()
def palm_at(p, h, fs=1.0):
    lean = random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25)
    bm = bmesh.new(); n = 12; rings = []; NR = 24
    for k in range(NR + 1):
        u = k/NR; cx, cy = p[0] + lean[0]*h*u*u, p[1] + lean[1]*h*u*u; r = (0.22 - 0.08*u)*(1 + 0.06*math.cos(k*2.6))
        rings.append([bm.verts.new((cx + r*math.cos(2*math.pi*a/n), cy + r*math.sin(2*math.pi*a/n), p[2] + h*u)) for a in range(n)])
    for k in range(NR):
        for a in range(n):
            b = (a+1) % n; bm.faces.new((rings[k][a], rings[k][b], rings[k+1][b], rings[k+1][a]))
    me = bpy.data.meshes.new('trunk'); bm.to_mesh(me); bm.free(); link('trunk', me, TRUNK)
    top = (p[0] + lean[0]*h, p[1] + lean[1]*h, p[2] + h)
    for i in range(int(os.environ.get('FRONDS', 18))):     # fuller crown
        a = i/13*2*math.pi + random.random()*0.3
        o = bpy.data.objects.new('frond', FROND); col.objects.link(o)
        o.location = top; o.rotation_euler = (random.uniform(-0.1, 0.1), random.uniform(-0.35, 0.2), a)
        s_ = random.uniform(0.8, 1.15)*fs; o.scale = (s_, s_, s_)


MULL, _ = mat('Mullion', **{'Base Color': (0.72, 0.68, 0.62, 1), 'Metallic': 0.85, 'Roughness': 0.3})   # thin silver-champagne mullions
SOFFIT, _ = mat('Soffit', **{'Base Color': (0.78, 0.76, 0.72, 1), 'Roughness': 0.5})

def bull_slab(name, rout, rin, zf, th, m, arc=16):
    """slab with a rounded bullnose fascia: flat deck, half-round outer edge, flat soffit"""
    sec = [('i', 0.0, th)]                                   # (which radius, dr from it, dz)
    for j in range(arc + 1):                                 # top -> outer -> bottom around the nose
        a = math.pi/2 - math.pi*j/arc
        sec.append(('o', -th/2 + (th/2)*math.cos(a), th/2 + (th/2)*math.sin(a)))
    sec.append(('i', 0.0, 0.0))
    bm = bmesh.new(); rings = []
    for i in range(SEG):
        t = 2*math.pi*i/SEG; ro, ri, z = rout(t), rin(t), zf(t); c, s_ = math.cos(t), math.sin(t)
        ring = []
        for which, dr, dz in sec:
            r = (ri if which == 'i' else ro) + dr
            ring.append(bm.verts.new((r*c, r*s_, z + dz)))
        rings.append(ring)
    n = len(sec)
    for i in range(SEG):
        a, b = rings[i], rings[(i+1) % SEG]
        for j in range(n):
            bm.faces.new((a[j], b[j], b[(j+1) % n], a[(j+1) % n]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = link(name, me, m)
    if m is WHITE:                                   # balcony ceilings: warm downlit soffits
        me.materials.append(SOFG)
        for f in me.polygons:
            if f.normal.z < -0.8: f.material_index = 1
    return o

PARTY = None
def party_walls(name, winr, z0f, z1f, n):
    """opaque walls between apartments, aligned with the occupancy bays (radial-gradient bays start at angle -pi)"""
    global PARTY
    PARTY = PARTY or mat('PartyWall', **{'Base Color': (0.12, 0.1, 0.09, 1), 'Roughness': 0.9, 'Emission Color': (1.0, 0.46, 0.12, 1), 'Emission Strength': float(os.environ.get('PARTY_S', 0.8))})[0]
    bm = bmesh.new()
    for q in range(n):
        t = -math.pi + 2*math.pi*q/n + 1e-3; c, s_ = math.cos(t), math.sin(t); r0 = winr(t) - 0.15; r1 = winr(t) - 3.2
        v = [bm.verts.new((r0*c, r0*s_, z0f(t))), bm.verts.new((r1*c, r1*s_, z0f(t))),
             bm.verts.new((r1*c, r1*s_, z1f(t))), bm.verts.new((r0*c, r0*s_, z1f(t)))]
        bm.faces.new(v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); link(name, me, PARTY)

def ring_band(name, rout, rin, zf, m, seg=None):
    seg = seg or SEG
    bm = bmesh.new(); a, b = [], []
    for i in range(seg):
        t = 2*math.pi*i/seg; c, s_ = math.cos(t), math.sin(t); z = zf(t)
        a.append(bm.verts.new((rout(t)*c, rout(t)*s_, z))); b.append(bm.verts.new((max(rin(t), 0.05)*c, max(rin(t), 0.05)*s_, z)))
    for i in range(seg):
        j = (i+1) % seg; bm.faces.new((a[i], b[i], b[j], a[j]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(name, me, m)

def window_wall(name, rf, z0f, z1f, glass, pitch=1.25, fin=0.07, seg=None):
    """floor-to-ceiling glazing with real vertical mullion fins (two materials)"""
    seg = seg or SEG*2
    bm = bmesh.new(); bot, top = [], []
    for i in range(seg):
        t = 2*math.pi*i/seg; r = rf(t); c, s_ = math.cos(t), math.sin(t)
        bot.append(bm.verts.new((r*c, r*s_, z0f(t)))); top.append(bm.verts.new((r*c, r*s_, z1f(t))))
    for i in range(seg):
        j = (i+1) % seg; f = bm.faces.new((bot[i], bot[j], top[j], top[i])); f.material_index = 0
    # mullions: radial fins every ~pitch along the perimeter
    per = sum(math.dist(bot[i].co, bot[(i+1) % seg].co) for i in range(seg)); nf = max(8, int(per/pitch))
    for q in range(nf):
        t = 2*math.pi*q/nf; r = rf(t); c, s_ = math.cos(t), math.sin(t)
        za, zb2 = z0f(t), z1f(t)
        v = [bm.verts.new((r*c, r*s_, za)), bm.verts.new(((r+fin)*c, (r+fin)*s_, za)),
             bm.verts.new(((r+fin)*c, (r+fin)*s_, zb2)), bm.verts.new((r*c, r*s_, zb2))]
        f = bm.faces.new(v); f.material_index = 1
    tb, tt = [], []                                         # transom band at sill height (off: full-height panes like the reference)
    for i in (range(seg) if os.environ.get('TRANSOM') else ()):
        t = 2*math.pi*i/seg; r = rf(t) + 0.05; c, s_ = math.cos(t), math.sin(t); zz = z0f(t) + 0.95
        tb.append(bm.verts.new((r*c, r*s_, zz))); tt.append(bm.verts.new((r*c, r*s_, zz + 0.07)))
    for i in (range(seg) if os.environ.get('TRANSOM') else ()):
        j = (i+1) % seg; f = bm.faces.new((tb[i], tb[j], tt[j], tt[i])); f.material_index = 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(glass); me.materials.append(MULL)
    for f in me.polygons: f.use_smooth = f.material_index == 0
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o

PLANTER = None
POST = None
def posts_along(rf, zf, h, spacing=2.2, skip=None):
    """slim balustrade posts along a ring"""
    global POST
    if POST is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.035, depth=1.0); c = bpy.context.object
        c.data.materials.append(MULL); POST = c.data; bpy.data.objects.remove(c)
    per = sum(math.dist((rf(2*math.pi*i/180)*math.cos(2*math.pi*i/180), rf(2*math.pi*i/180)*math.sin(2*math.pi*i/180)),
                        (rf(2*math.pi*(i+1)/180)*math.cos(2*math.pi*(i+1)/180), rf(2*math.pi*(i+1)/180)*math.sin(2*math.pi*(i+1)/180))) for i in range(180))
    n = max(12, int(per/spacing))
    for q in range(n):
        t = 2*math.pi*q/n; r = rf(t)
        if skip and skip(t): continue
        o = bpy.data.objects.new('post', POST); col.objects.link(o)
        o.location = (r*math.cos(t), r*math.sin(t), zf(t) + h/2); o.scale = (1, 1, h)
def planter_at(p, t, s_):
    global PLANTER
    if PLANTER is None:
        bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.object
        c.data.materials.append(WHITE); PLANTER = c.data; bpy.data.objects.remove(c)
    o = bpy.data.objects.new('planter', PLANTER); col.objects.link(o)
    o.location = p; o.rotation_euler = (0, 0, t + math.pi/2); o.scale = (1.3*s_, 0.45*s_, 0.4*s_)


def floor_z(t, k, r):
    """underside height of floor k at plan radius r (the top deck is a curved surface, not its rim height)"""
    if k < FLOORS: return Z0 + k*FH + edge_dz(t, k)
    rho = min(1.0, r/(outer_r(t, FLOORS)*0.97))
    return Z0 + FLOORS*FH + base_dz(t, FLOORS)*rho + deck_lift(t, FLOORS, rho)

DECK_T = SLAB_T   # roof deck edge carries the same weight as every other slab
PLAZA_TOP = None
def build_top_deck(ro):
    global PLAZA_TOP
    PLAZA_TOP = PLAZA_TOP or mat('PoolCoping', **{'Base Color': (0.8, 0.77, 0.72, 1), 'Roughness': 0.5})[0]
    """solid pool deck: continuous tilted surface across the whole plan + thick bullnose edge"""
    zb = Z0 + FLOORS*FH; NRr = 16
    bm = bmesh.new(); top, bot = [], []
    for j in range(NRr + 1):
        rho = 0.001 + 0.999*j/NRr; rt, rb = [], []
        for i in range(SEG):
            t = 2*math.pi*i/SEG; r = ro(t)*rho*0.97; c_, s_ = math.cos(t), math.sin(t)
            z = zb + base_dz(t, FLOORS)*rho + deck_lift(t, FLOORS, rho)
            rt.append(bm.verts.new((r*c_, r*s_, z + DECK_T))); rb.append(bm.verts.new((r*c_, r*s_, z)))
        top.append(rt); bot.append(rb)
    for j in range(NRr):
        for i in range(SEG):
            k2 = (i+1) % SEG
            bm.faces.new((top[j][i], top[j][k2], top[j+1][k2], top[j+1][i]))
            bm.faces.new((bot[j][i], bot[j+1][i], bot[j+1][k2], bot[j][k2]))
    me = bpy.data.meshes.new('top_deck'); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    link('top_deck', me, WHITE)
    zf = lambda t: zb + edge_dz(t, FLOORS)
    bull_slab('top_deck_edge', ro, lambda t: ro(t)*0.96, zf, DECK_T, WHITE)        # thick rounded fascia
    wall('top_deck_ledslot', lambda t: ro(t) - 0.12, lambda t: zf(t) - 0.02, lambda t: zf(t) + 0.09, LED)   # LED strip under the top platform's edge, like every band
    _before_top = set(o.name for o in bpy.data.objects)          # top deck stays clean: no rail, no palms (removed below)
    wall('roof_rail', lambda t: ro(t) - 0.35, lambda t: zf(t) + DECK_T, lambda t: zf(t) + DECK_T + 1.2, RAIL)
    wall('roof_handrail', lambda t: ro(t) - 0.35, lambda t: zf(t) + DECK_T + 1.18, lambda t: zf(t) + DECK_T + 1.26, MULL)
    posts_along(lambda t: ro(t) - 0.35, lambda t: zf(t) + DECK_T, 1.22)
    # pool: a shallow water inset on the high side of the deck
    WATER_IN = bpy.data.materials.get('Water')
    bm = bmesh.new(); ring = []
    R0 = ro(CREST); cx, cy = 0.42*R0*math.cos(CREST), 0.42*R0*math.sin(CREST)
    for i in range(96):
        a = 2*math.pi*i/96; px = cx + 0.34*R0*math.cos(a)*math.cos(CREST) - 0.2*R0*math.sin(a)*math.sin(CREST)
        py = cy + 0.34*R0*math.cos(a)*math.sin(CREST) + 0.2*R0*math.sin(a)*math.cos(CREST)
        t = math.atan2(py, px); rho = math.hypot(px, py)/(ro(t)*0.97)
        ring.append(bm.verts.new((px, py, zb + base_dz(t, FLOORS)*rho + deck_lift(t, FLOORS, rho) + DECK_T + 0.03)))
    for q in range(7):                          # rooftop palms ringing the pool
        a = 2*math.pi*q/7 + 0.3; px = cx + 0.52*R0*math.cos(a); py = cy + 0.34*R0*math.sin(a)
        tq = math.atan2(py, px); rq = math.hypot(px, py)
        if rq > ro(tq)*0.82: continue
        palm_at((px, py, floor_z(tq, FLOORS, rq) + DECK_T), random.uniform(2.0, 2.7), fs=0.55)   # realistic rooftop scale
    if not os.environ.get('TOP_DRESSING'):     # built then removed, so the random stream for the other floors' planting is unchanged
        for _n in [n for n in (o.name for o in bpy.data.objects) if n not in _before_top]:
            bpy.data.objects.remove(bpy.data.objects[_n])
    ring_pts = [tuple(v.co) for v in ring]
    bm.faces.new(ring); me = bpy.data.meshes.new('pool'); bm.to_mesh(me); bm.free(); link('pool', me, WATER_IN)
    cp = bmesh.new(); outer, inner = [], []                                     # stone coping round the pool
    for x, y, z in ring_pts:
        d = math.hypot(x - cx, y - cy) or 1; ux, uy = (x - cx)/d, (y - cy)/d
        outer.append(cp.verts.new((x + ux*0.45, y + uy*0.45, z + 0.08))); inner.append(cp.verts.new((x, y, z + 0.08)))
    for i in range(len(ring_pts)):
        j = (i+1) % len(ring_pts); cp.faces.new((inner[i], inner[j], outer[j], outer[i]))
    me = bpy.data.meshes.new('pool_coping'); cp.to_mesh(me); cp.free(); link('pool_coping', me, PLAZA_TOP)

# ---------- tower floors ----------
core_r = lambda t: 0.72*sum(measured_r(t, z) for z in (0.2, 0.5, 0.8))/3
for k in range(FLOORS + 1):
    zb = Z0 + k*FH
    shrink = 1.0
    ro = lambda t, k=k, sh=shrink: outer_r(t, k)*sh
    zf = lambda t, k=k, zb=zb: zb + edge_dz(t, k)
    if k == FLOORS:   # roof terrace: same bullnose slab, solid deck, glass balustrade on top
        build_top_deck(ro)
    else:
        bull_slab(f'slab_{k:02d}', ro, lambda t: core_r(t)*0.6, zf, SLAB_T, WHITE)
    if k < FLOORS:
        z_top = lambda t, zf=zf: zf(t) + SLAB_T
        z_next = lambda t, k=k: floor_z(t, k+1, min(outer_r(t, k), outer_r(t, k+1)) - 1.15) - 0.05
        # glass balustrade at the slab edge
        dm = lambda t, k=k: drum_m(t, k)
        if CLEAN:   # balustrade runs only along the balconies; clean ends where the flush drum glass starts
            _keep = lambda t, dm=dm: dm(t) < 0.5
            wall_open(f'rail_{k:02d}', lambda t, ro=ro: ro(t) - 0.32, z_top, lambda t, z_top=z_top: z_top(t) + 1.05, RAIL, _keep)
            wall_open(f'handrail_{k:02d}', lambda t, ro=ro: ro(t) - 0.32, lambda t, z_top=z_top: z_top(t) + 1.03, lambda t, z_top=z_top: z_top(t) + 1.09, MULL, _keep)
            posts_along(lambda t, ro=ro: ro(t) - 0.32, z_top, 1.06, skip=lambda t, dm=dm: dm(t) >= 0.5)
        else:
            wall(f'rail_{k:02d}', lambda t, ro=ro: ro(t) - 0.32, lambda t, z_top=z_top, dm=dm: z_top(t) - 0.2*dm(t), lambda t, z_top=z_top, dm=dm: z_top(t) + 1.05 - 1.3*dm(t), RAIL)
            wall(f'handrail_{k:02d}', lambda t, ro=ro: ro(t) - 0.32, lambda t, z_top=z_top, dm=dm: z_top(t) + 1.03 - 1.3*dm(t), lambda t, z_top=z_top, dm=dm: z_top(t) + 1.09 - 1.3*dm(t), MULL)
            posts_along(lambda t, ro=ro: ro(t) - 0.32, z_top, 1.06, skip=lambda t, dm=dm: dm(t) > 0.3)
        # gold LED slot tucked under the nose of each fascia
        wall(f'ledslot_{k:02d}', lambda t, ro=ro: ro(t) - 0.12, lambda t, zf=zf: zf(t) - 0.02, lambda t, zf=zf: zf(t) + 0.09, LED)
        # set-back floor-to-ceiling window wall with mullions (balcony depth ~ 1.1 units)
        if True:
            sb = lambda t, k=k: (1.15 + (float(os.environ.get('TERRACE', 1.5)) if k >= FLOORS - NCROWN else 0.0))*(1 - drum_m(t, k)) + float(os.environ.get('DRUM_SB', 0.55))*drum_m(t, k)   # deep planted terraces on every crown tier; drum glass set back behind a full band
            winr = lambda t, k=k, sb=sb: min(outer_r(t, k), outer_r(t, k+1)) - sb(t)
            window_wall(f'win_{k:02d}', winr, z_top, z_next, CORE)
            # room proxies behind the glass: lit ceiling + back wall (the light source, not the glass)
            ring_band(f'ceil_{k:02d}', lambda t, winr=winr: winr(t) - 0.08, lambda t, winr=winr: winr(t) - 3.2,
                      lambda t, z_next=z_next: z_next(t) - 0.12, INT_CEIL)
            wall(f'room_{k:02d}', lambda t, winr=winr: winr(t) - 3.2, z_top, z_next, INT_WALL)
            party_walls(f'party_{k:02d}', winr, z_top, z_next, 18)
        # crown curves: lush terraces like the reference (extra palms + shrubs along every crown tier)
        if k >= FLOORS - NCROWN:
            for q in range(int(os.environ.get('CROWN_PLANTS', 14))):
                t = SPINE + math.pi*(0.18 + 1.64*q/max(1, int(os.environ.get('CROWN_PLANTS', 14)) - 1)) + random.uniform(-0.05, 0.05)
                if drum_m(t, k) > 0.3: continue
                wr_ = winr(t); rail_ = ro(t) - 0.32; r = 0.5*(wr_ + rail_); pz = zf(t) + SLAB_T   # planter midway between glass and rail
                R_ = 0.5*(rail_ - wr_) - 0.05; H_ = floor_z(t, k + 1, r) - pz - 0.1
                fit_plant(r*math.cos(t), r*math.sin(t), pz, t, R_, H_, palm=(q % 2 == 0), palm_h=random.uniform(2.2, 2.7), palm_fs=0.75, shrub_s=random.uniform(0.9, 1.2))
        # planters + shrubs along the balcony edge
        for qi, t0 in enumerate([SPINE + sg*math.pi*(f + (0.05 if k % 2 else 0.0)) for f in (0.24, 0.38, 0.52, 0.66, 0.8) for sg in (1, -1)] + [SPINE+math.pi*0.94, SPINE-math.pi*0.94]):   # denser, staggered floor to floor
            t = t0 + random.uniform(-0.06, 0.06)
            if drum_m(t, k) > 0.3: continue                         # no balcony on the flush drum glass
            wr_ = winr(t); rail_ = ro(t) - 0.32; r = 0.5*(wr_ + rail_); pz = zf(t) + SLAB_T
            R_ = 0.5*(rail_ - wr_) - 0.05; H_ = floor_z(t, k + 1, r) - pz - 0.1
            want_palm = (k < FLOORS - NCROWN and (qi + k) % 3 == 0) or (k >= FLOORS - NCROWN and qi % 2 == 0)
            fit_plant(r*math.cos(t), r*math.sin(t), pz, t, R_, H_, palm=want_palm, palm_h=2.7 if k >= FLOORS - NCROWN else 1.9,
                      palm_fs=0.95 if k >= FLOORS - NCROWN else 0.7, shrub_s=random.uniform(0.7, 0.95))

# glowing core between floor plates (follows warped plates so no gaps)
top_k = FLOORS
for k in range(FLOORS-NCROWN, FLOORS):
    wall(f'crown_core_{k}', lambda t, k=k: min(core_r(t)*0.97, min(outer_r(t, k), outer_r(t, k+1)) - 1.6), lambda t, k=k: Z0 + k*FH + edge_dz(t, k), lambda t, k=k: floor_z(t, k+1, core_r(t)*0.97) - 0.05, INT_WALL)
# roof cap
cap = ring_slab('roof', lambda t: core_r(t)*1.0, lambda t: 0.01, lambda t: Z0 + (FLOORS-NCROWN)*FH + 0.2, 0.3, WHITE)

# connector slabs: inside each tall crown gap a band merges with the slab above where the gap is a normal storey,
# then peels away and sweeps up through the middle of the gap as the wave opens it (floor-to-floor diagonal bands)
for k in range(FLOORS - NCROWN, FLOORS):
    DIVIDER = CLEAN and k == FLOORS - NCROWN and os.environ.get('DIVIDER', '1') == '1'   # one storey slab across the tall first crown gap (splits the long drum window, like the reference)
    if k < FLOORS - int(os.environ.get('NRIB', 1)) and not os.environ.get('RIBBONS') and not DIVIDER: continue   # client trace: two diagonal swoop platforms in the top floors      # guide: clean stacked swell floors, no extra ribbons      # clean stack: only the top gap carries the sculptural ribbon
    lower = lambda t, k=k: Z0 + k*FH + edge_dz(t, k) + SLAB_T
    upper = lambda t, k=k: floor_z(t, k+1, outer_r(t, k+1)*0.95)
    def zmid(t, k=k, lower=lower, upper=upper, DIVIDER=DIVIDER):
        gap = upper(t) - lower(t)
        if DIVIDER:   # a real floor where there is room: fused into the plate above where the gap is a normal storey
            return lower(t) + min(gap, FH - SLAB_T + max(0.0, gap - (FH - SLAB_T))*0.48) - SLAB_T
        if True:
            # sculptural ribbon: merged into the lower slab on the left, sweeping diagonally up across the tall glass,
            # fusing into the roof deck past the crest, then easing back down round the back
            if CLEAN: f = smooth(float(os.environ.get('RIB_U0', 0.03)), float(os.environ.get('RIB_U1', 0.58)), crown_u(t, k))   # one clean diagonal plate: merges low-left, fuses into the plate above at the crest
            else:
                d = math.atan2(math.sin(t - CREST), math.cos(t - CREST))
                f = smooth(float(os.environ.get('RIB_A', -1.7)), float(os.environ.get('RIB_B', 0.3)), d) * (1 - smooth(1.1, 2.2, d))
            return lower(t) - SLAB_T + max(0.0, gap - 0.15)*f
        return lower(t) + min(gap, FH - SLAB_T + max(0.0, gap - (FH - SLAB_T))*0.48) - SLAB_T
    ro_full = lambda t, k=k: min(outer_r(t, k), outer_r(t, k+1))*0.975
    # where the band merges into a neighbouring slab it tucks back into the building, so it only shows where it stands clear
    def vis(t, zmid=zmid, lower=lower, upper=upper):
        clear = min(zmid(t) - (lower(t) - SLAB_T), upper(t) - (zmid(t) + SLAB_T))
        return smooth(0.25, 0.9, clear)
    INSET = float(os.environ.get('CONN_INSET', 0.7)); CT = SLAB_T*float(os.environ.get('CONN_T', 0.55))
    ro_c = lambda t, ro_full=ro_full, vis=vis: ro_full(t)/0.975 - INSET*vis(t)   # in-between platforms: subtle, set back behind the main slab edges, flush only where they merge
    bull_slab(f'connector_{k:02d}', ro_c, lambda t, ro_c=ro_c: max(ro_c(t) - 2.6, core_r(t)*0.6), zmid, CT, WHITE)
    # its own LED and rail fade out where it fuses with a neighbour, so nothing is doubled
    wall(f'connector_led_{k:02d}', lambda t, ro_c=ro_c: ro_c(t) - 0.12, lambda t, zmid=zmid: zmid(t) - 0.02,
         lambda t, zmid=zmid, vis=vis: zmid(t) - 0.02 + 0.1*vis(t), LED)
    wall(f'connector_rail_{k:02d}', lambda t, ro_c=ro_c: ro_c(t) - 0.3, lambda t, zmid=zmid: zmid(t) + CT,
         lambda t, zmid=zmid, vis=vis: zmid(t) + CT + 1.0*vis(t), RAIL)
    for i in range(18):                                           # deep planting along the clear part of each swoop ledge
        t = CREST - 2.2 + i*0.14
        if vis(t) < 0.95: continue
        r = ro_c(t) - 1.4; z = zmid(t) + CT
        if upper(t) - z > 1.6:
            fit_plant(r*math.cos(t), r*math.sin(t), z, t, 0.6, upper(t) - z - 0.1, palm=False, shrub_s=random.uniform(0.55, 0.8))   # ledges: fitted shrubs only

# crown terrace: planting along the open crown ribbons and a few palms
for k in range(FLOORS-NCROWN, FLOORS):
    ro_k = lambda t, k=k: outer_r(t, k)
    for i in range(16):
        t = i/16*2*math.pi + random.uniform(-0.1, 0.1)
        if abs(math.atan2(math.sin(t-SPINE), math.cos(t-SPINE))) < 0.5: continue
        r = ro_k(t)*random.uniform(0.8, 0.9); z = Z0 + k*FH + edge_dz(t, k) + 0.3
        z_above = Z0 + (k+1)*FH + edge_dz(t, k+1) if k+1 < FLOORS else Z0 + FLOORS*FH + edge_dz(t, FLOORS)
        room = z_above - z - 0.5
        if i % 4 == 0 and room > 1.4:      # short planter palm, kept well under the slab above
            fs = 0.42; h = min(room - 0.9, 1.3)
            planter_at((r*0.86*math.cos(t), r*0.86*math.sin(t), z + 0.2), t, 1.0)
            palm_at((r*0.86*math.cos(t), r*0.86*math.sin(t), z + 0.4), h, fs=fs)
        else: shrub_at((r*math.cos(t), r*math.sin(t), z+0.45), random.uniform(0.55, 0.85))

def build_roof():
    zb = Z0 + FLOORS*FH; NRr = 14
    R = lambda t: outer_r(t, FLOORS)*roof_plan(t)*1.04 + 1.0*math.cos(t - CREST)
    bm = bmesh.new(); grid = []
    for j in range(NRr+1):
        rho = 0.02 + 0.98*j/NRr; ring = []
        for i in range(SEG):
            t = 2*math.pi*i/SEG; r = R(t)*rho
            ring.append(bm.verts.new((r*math.cos(t), r*math.sin(t), zb + roof_lift(t, rho))))
        grid.append(ring)
    for j in range(NRr):
        for i in range(SEG):
            k2 = (i+1) % SEG; bm.faces.new((grid[j][i], grid[j][k2], grid[j+1][k2], grid[j+1][i]))
    me = bpy.data.meshes.new('roof_plate'); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = link('roof_plate', me, WHITE)
    so = o.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.35; so.offset = -1
    # thick raised bullnose rim
    rim = ring_slab('roof_rim', lambda t: R(t)*1.02, lambda t: R(t)*0.93,
                    lambda t: zb + roof_lift(t, 1.0) - 0.4, 0.62, WHITE)
    rim.modifiers['bevel'].width = 0.33; rim.modifiers['bevel'].segments = 6
    wall('roof_led', lambda t: R(t)*1.0, lambda t: zb + roof_lift(t, 1.0) - 0.42, lambda t: zb + roof_lift(t, 1.0) - 0.3, LED)

# ---------- podium ----------
_before_pod = set(o.name for o in bpy.data.objects)
PA, PB, PZ = 14.6, 12.4, Z0 - 2.1   # wider canopy: overhangs the tower like the reference
pod_r = lambda t: ell(t, PA, PB)*(1 + 0.05*math.sin(2*t+0.8) + 0.035*math.sin(5*t+0.3))   # gentle wave in plan
canopy = ring_slab('canopy', pod_r, lambda t: 0.01, lambda t: PZ + 0.5*math.sin(3*t+0.5) + 1.0, 0.8, WHITE)   # thinner, wavy-edged
wall('canopy_ledslot', lambda t: pod_r(t) - 0.25, lambda t: PZ + 0.5*math.sin(3*t+0.5) - 0.32, lambda t: PZ + 0.5*math.sin(3*t+0.5) - 0.24, LED)
canopy.modifiers['bevel'].width = 0.7
wall('canopy_led', lambda t: pod_r(t)*1.0, lambda t: PZ + 0.5*math.sin(3*t+0.5) - 0.06, lambda t: PZ + 0.5*math.sin(3*t+0.5) + 0.08, LED); canopy.modifiers['bevel'].segments = 5
window_wall('lobby', lambda t: ell(t, PA*0.62, PB*0.62), lambda t: 0.3, lambda t: PZ + 0.1, LOBBY, pitch=0.9, fin=0.18, seg=200)
ring_band('lobby_ceiling', lambda t: ell(t, PA*0.61, PB*0.61), lambda t: 0.5, lambda t: PZ - 0.2, LOBBY_INT)
wall('lobby_back', lambda t: ell(t, PA*0.45, PB*0.45), lambda t: 0.3, lambda t: PZ, LOBBY_INT)
def tree_column(name, x, y, h, r0=0.32, r1=2.2):
    bm = bmesh.new(); rings = []; n = 24; steps = 16
    for k in range(steps+1):
        z = h*k/steps; r = r0 + (r1-r0)*(k/steps)**4.0
        rings.append([bm.verts.new((x+r*math.cos(2*math.pi*a/n), y+r*math.sin(2*math.pi*a/n), z)) for a in range(n)])
    for k in range(steps):
        for a in range(n):
            b = (a+1) % n; bm.faces.new((rings[k][a], rings[k][b], rings[k+1][b], rings[k+1][a]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    link(name, me, WHITE)
for i in range(9):
    t = i/9*2*math.pi + 0.25; r = ell(t, PA*0.8, PB*0.8)
    tree_column(f'col_{i}', r*math.cos(t), r*math.sin(t), PZ + 0.2 + 0.55*math.sin(3*t+0.5))
# planting ring on canopy top
for i in range(int(os.environ.get('POD_PLANTS', 260))):          # lush planting band on the canopy top, dense at the edge so it reads from below
    t = random.random()*2*math.pi; r = pod_r(t)*random.uniform(0.8, 0.97)
    zt_ = PZ + 0.5*math.sin(3*t + 0.5) + 1.0 + 0.8
    shrub_at((r*math.cos(t), r*math.sin(t), zt_ + 0.35), random.uniform(0.7, 1.1))
for _n in [n for n in (o.name for o in bpy.data.objects) if n not in _before_pod]:     # podium turned and nudged right: reads as its own element
    _o = bpy.data.objects[_n]; _o.rotation_euler[2] += math.radians(float(os.environ.get('POD_ROT', 0))); _o.location.x += float(os.environ.get('POD_DX', 0.0))
random.seed(33)   # ground planting has its own seed so crown edits never move it
# plinth + ground palms
ring_slab('plinth', lambda t: ell(t, PA*0.92, PB*0.92), lambda t: 0.01, lambda t: 0.0, 0.3, WHITE)
PLAZA, _ = mat('Plaza', **{'Base Color': (0.55, 0.52, 0.48, 1), 'Roughness': 0.45})
ring_slab('plaza', lambda t: ell(t, PA*1.9, PB*1.6), lambda t: ell(t, PA*0.92, PB*0.92), lambda t: -0.05, 0.12, PLAZA)
ring_slab('waterfront_edge', lambda t: ell(t, PA*1.98, PB*1.68), lambda t: ell(t, PA*1.9, PB*1.6), lambda t: -0.05, 0.35, WHITE)
# tropical grove: mature palms of mixed heights in two arcs framing the entrance, plus a ring behind
for i in range(34):
    side = -1 if i % 2 else 1
    if i < 22:
        t = -math.pi/2 + side*(0.38 + (i//2)*0.17) + random.uniform(-0.05, 0.05); rr = random.uniform(1.0, 1.55)
    else:
        t = math.pi/2 + random.uniform(-1.2, 1.2); rr = random.uniform(1.0, 1.4)
    px, py = math.cos(t)*ell(t, PA*rr, PB*rr), math.sin(t)*ell(t, PA*rr, PB*rr)
    palm_at((px, py, 0.05), random.uniform(3.0, 5.2), fs=random.uniform(0.85, 1.1))   # below the canopy line
    for _ in range(3):
        shrub_at((px + random.uniform(-1.5, 1.5), py + random.uniform(-1.5, 1.5), 0.5), random.uniform(0.7, 1.2))
# landscape uplights at palm bases + column uplights + fountain glow
def uplight(name, loc, energy, color=(1.0, 0.72, 0.42), size=0.6):
    d = bpy.data.lights.new(name, 'SPOT'); d.energy = energy; d.color = color; d.spot_size = math.radians(55); d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); col.objects.link(o); o.location = loc; o.rotation_euler = (math.pi, 0, 0)   # spots point down by default: flip to uplight
for i in range(14):
    t = -math.pi/2 + (i - 6.5)*0.2; r = ell(t, PA*1.2, PB*1.2)
    uplight(f'palm_up_{i}', (r*math.cos(t), r*math.sin(t), 0.2), 9000)
for i in range(10):
    t = -math.pi/2 + (i - 4.5)*0.32; r = ell(t, PA*1.45, PB*1.45)
    uplight(f'palm_up_b{i}', (r*math.cos(t), r*math.sin(t), 0.2), 8000)
for i in range(9):
    t = i/9*2*math.pi + 0.25; r = ell(t, PA*0.8, PB*0.8)
    uplight(f'col_up_{i}', (r*math.cos(t)*1.02, r*math.sin(t)*1.02, 0.35), 1600, size=0.3)
uplight('fountain_glow', (0, -PB*1.22, 0.3), 2500, color=(0.75, 0.9, 1.0))
for i in range(40):
    t = random.random()*2*math.pi; r = ell(t, PA*0.9, PB*0.9)
    shrub_at((r*math.cos(t), r*math.sin(t), 0.6), random.uniform(0.6, 1.1))
for rr, hh, zz in ((2.6, 0.45, 0.1), (1.5, 0.35, 0.55), (0.7, 0.3, 0.9)):        # tiered fountain basins
    ring_slab('fountain_basin', lambda t, rr=rr: rr, lambda t, rr=rr: rr*0.86, lambda t, zz=zz: zz - 0.0 + 0.0*t, hh, WHITE).location = (0, -PB*1.22, 0)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.25, depth=0.12, location=(0, -PB*1.22, 0.42))
bpy.context.object.data.materials.append(WATER)

bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
bpy.context.object.data.materials.append(GROUND)

# ---------- world: blue-hour gradient ----------
w = bpy.data.worlds.new('BlueHour'); sc.world = w; w.use_nodes = True
N = w.node_tree.nodes; L = w.node_tree.links; bg = N['Background']
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
L.new(tc.outputs['Generated'], sep.inputs[0])
ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
cr.elements[0].position = 0.47; cr.elements[0].color = (0.004, 0.006, 0.014, 1)
cr.elements[1].position = 0.62; cr.elements[1].color = (0.002, 0.025, 0.17, 1)      # deep saturated blue overhead
e = cr.elements.new(0.502); e.color = (0.26, 0.15, 0.2, 1)
e = cr.elements.new(0.507); e.color = (0.2, 0.16, 0.3, 1)   # lavender transition                        # peach-pink glow at horizon
e = cr.elements.new(0.522); e.color = (0.16, 0.24, 0.55, 1)                         # soft pale blue above the horizon
e = cr.elements.new(0.56);  e.color = (0.03, 0.1, 0.38, 1)
mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
L.new(sep.outputs['Z'], mr.inputs['Value']); L.new(mr.outputs['Result'], ramp.inputs['Fac'])
lp = N.new('ShaderNodeLightPath'); light_env = N.new('ShaderNodeRGB'); light_env.outputs[0].default_value = (0.045, 0.065, 0.13, 1)   # less fill: real darks under bands
envmix = N.new('ShaderNodeMixRGB'); _camgl = N.new('ShaderNodeMath'); _camgl.operation = 'MAXIMUM'
L.new(lp.outputs['Is Camera Ray'], _camgl.inputs[0]); L.new(lp.outputs['Is Glossy Ray'], _camgl.inputs[1]); L.new(_camgl.outputs[0], envmix.inputs['Fac'])   # glass + lacquer reflect the real blue-hour sky
L.new(light_env.outputs[0], envmix.inputs['Color1']); L.new(ramp.outputs['Color'], envmix.inputs['Color2'])
HDRI = os.environ.get('HDRI', 'none')     # client: no sky-photo reflections (read as plastic)
if HDRI == 'none':      # reflections see their own clean light-blue sky (no lavender/peach horizon band → no purple streaks in the glass)
    _rs = N.new('ShaderNodeRGB'); _rs.outputs[0].default_value = tuple(float(x) for x in os.environ.get('REFL_SKY', '0.02,0.3,1.0').split(',')) + (1,)
    _gm0 = N.new('ShaderNodeMixRGB'); L.new(lp.outputs['Is Glossy Ray'], _gm0.inputs['Fac'])
    L.new(light_env.outputs[0], _gm0.inputs['Color1']); L.new(_rs.outputs[0], _gm0.inputs['Color2'])
    L.remove(envmix.inputs['Fac'].links[0]); L.new(lp.outputs['Is Camera Ray'], envmix.inputs['Fac'])
    L.remove(envmix.inputs['Color1'].links[0]); L.new(_gm0.outputs['Color'], envmix.inputs['Color1'])
if HDRI != 'none':      # real sky (Poly Haven, CC0) seen only in reflections; the camera still sees the plate gradient
    _et = N.new('ShaderNodeTexEnvironment')
    _et.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'hdri', HDRI + '_2k.hdr'))
    _mp = N.new('ShaderNodeMapping'); _mp.inputs['Rotation'].default_value[2] = math.radians(float(os.environ.get('HDRI_ROT', 0)))
    _tc2 = N.new('ShaderNodeTexCoord'); L.new(_tc2.outputs['Generated'], _mp.inputs['Vector']); L.new(_mp.outputs['Vector'], _et.inputs['Vector'])
    _gain = N.new('ShaderNodeMixRGB'); _gain.blend_type = 'MULTIPLY'; _gain.inputs['Fac'].default_value = 1.0
    _s = float(os.environ.get('HDRI_STR', 1.0)); _gain.inputs['Color2'].default_value = (_s, _s, _s, 1); _hs = N.new('ShaderNodeHueSaturation'); _hs.inputs['Saturation'].default_value = float(os.environ.get('HDRI_SAT', 0.0)); L.new(_et.outputs['Color'], _hs.inputs['Color']); L.new(_hs.outputs['Color'], _gain.inputs['Color1'])   # neutral sky: the glass coating supplies the blue
    _gm = N.new('ShaderNodeMixRGB'); L.new(lp.outputs['Is Glossy Ray'], _gm.inputs['Fac'])
    L.new(light_env.outputs[0], _gm.inputs['Color1']); L.new(_gain.outputs['Color'], _gm.inputs['Color2'])
    L.remove(envmix.inputs['Fac'].links[0]); L.new(lp.outputs['Is Camera Ray'], envmix.inputs['Fac'])
    L.remove(envmix.inputs['Color1'].links[0]); L.new(_gm.outputs['Color'], envmix.inputs['Color1'])
L.new(envmix.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.35   # camera sees the gradient; lighting uses a soft cool env

# ---------- lights ----------
def area(name, loc, rot, energy, color, size):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color; d.size = size
    o = bpy.data.objects.new(name, d); col.objects.link(o); o.location = loc; o.rotation_euler = rot
area('Key', (-60, -70, 50), (math.radians(55), 0, math.radians(-40)), float(os.environ.get('KEY', 2500)), (1.0, 0.76, 0.52), 30)
area('Rim', (50, 60, 70), (math.radians(-55), 0, math.radians(140)), 30000, (0.5, 0.65, 1.0), 40)
# warm facade wash from the plaza: lights the band faces and undersides gold, as in the reference
area('FacadeWash', (0, -95, -2), (math.radians(118), 0, 0), float(os.environ.get('WASH', 0.0)), (1.0, 0.55, 0.22), 60)
# large cool off-camera reflection panel: broad vertical highlight down one side of the curved glazing
area('ReflectPanel', (-140, -40, 40), (math.radians(90), 0, math.radians(-75)), 28000, (0.6, 0.72, 1.0), 120)

# ---------- camera ----------
cd = bpy.data.cameras.new('Cam'); cd.lens = 165; cd.clip_end = 3000; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
cam = bpy.data.objects.new('Cam', cd); col.objects.link(cam); sc.camera = cam
cam.location = (38, -118, 4)
tgt = Vector((0, 0, 34)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- render ----------
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 900, 1400
sc.cycles.samples = 96; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU fallback', ex)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
r.filepath = OUT
if '--bake' in sys.argv:            # lightmaps: bake the render's diffuse lighting (shadows, warm bounce, glow) onto a 2nd UV set, then export
    import numpy as np, json as _js
    from collections import defaultdict
    LM_RES = int(os.environ.get('LM_RES', 4096)); LM_DIR = os.environ.get('LM_DIR', os.path.join(os.path.dirname(OUT), 'lightmaps'))
    os.makedirs(LM_DIR, exist_ok=True)
    meshes = [o for o in sc.objects if o.type == 'MESH']
    with bpy.context.temp_override(selected_objects=meshes, selected_editable_objects=meshes, active_object=meshes[0], object=meshes[0]):
        bpy.ops.object.convert(target='MESH')
    TARGETS = {'LM_slabs': ('White', 'SoffitGlow'), 'LM_fascia': ('White',), 'LM_plaza': ('Plaza',)}
    groups = defaultdict(list)
    for o in [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('Plane')]:
        key = tuple(sorted(m.name for m in o.data.materials if m))
        for tn, tk in TARGETS.items():
            if key == tuple(sorted(tk)): groups[tn].append(o)
    sc.cycles.samples = int(os.environ.get('BAKE_SAMPLES', 256)); sc.render.bake.margin = 8
    info = {}
    for tn, objs in groups.items():
        for o in objs:
            if o.data.users > 1: o.data = o.data.copy()
        if len(objs) > 1:
            with bpy.context.temp_override(selected_objects=objs, selected_editable_objects=objs, active_object=objs[0], object=objs[0]):
                bpy.ops.object.join()
        o = objs[0]; o.name = tn; me = o.data
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        lm = me.uv_layers.new(name='Lightmap'); me.uv_layers.active = lm
        for ob in sc.objects: ob.select_set(False)
        vl = bpy.context.view_layer; vl.objects.active = o; o.select_set(True)
        with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, area_weight=0.0, correct_aspect=True, scale_to_bounds=True)
            bpy.ops.object.mode_set(mode='OBJECT')
        RES = int(os.environ.get('LM_RES_' + tn, {'LM_slabs': 2048, 'LM_fascia': 2048, 'LM_plaza': 1024}.get(tn, LM_RES)))
        img = bpy.data.images.new(tn, RES, RES, float_buffer=True)
        for m in me.materials:            # bake target: an (unconnected) image node, active in every material of this part
            nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; n.name = '_lm'; nt.nodes.active = n
        t0 = time.time()
        with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True, margin=8)
        px = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, 4)[..., :3]
        lum = px.mean(-1); P = float(np.percentile(lum[lum > 1e-6], 99.5)) if (lum > 1e-6).any() else 1.0
        v = np.clip(px/P, 0, 1); srgb = np.where(v <= 0.0031308, 12.92*v, 1.055*np.power(v, 1/2.4) - 0.055)
        out = bpy.data.images.new(tn + '_8', RES, RES); out.colorspace_settings.name = 'Non-Color'
        out.pixels = np.concatenate([srgb, np.ones((RES, RES, 1), np.float32)], -1).ravel()
        FMT = os.environ.get('LM_FMT', 'WEBP'); ext = 'webp' if FMT == 'WEBP' else 'png'
        fn = os.path.join(LM_DIR, f'{tn}.{ext}'); out.filepath_raw = fn; out.file_format = FMT
        if FMT == 'WEBP': sc.render.image_settings.quality = 90
        out.save(quality=90) if FMT == 'WEBP' else out.save()
        for m in me.materials:
            m.node_tree.nodes.remove(m.node_tree.nodes['_lm'])
        me.uv_layers.active = me.uv_layers['UVMap']
        info[tn] = {'file': f'lightmaps/{tn}.{ext}', 'size': RES, 'lightMapIntensity': round(P, 4), 'uv': 'TEXCOORD_1', 'colorSpace': 'srgb'}
        print('BAKED', tn, f'{time.time()-t0:.0f}s', 'scale', round(P, 4), 'faces', len(me.polygons))
    _js.dump(info, open(os.path.join(LM_DIR, 'lightmaps.json'), 'w'), indent=2)
    sys.argv.append('--export')
if '--export' in sys.argv:          # GLB for the web: named parts, modifiers applied, no ground/lights/camera
    for o in list(sc.objects):
        if o.type != 'MESH' or o.name.startswith('Plane'): bpy.data.objects.remove(o)
    # ---- web-ready materials: plain Principled values the glTF exporter writes as standard PBR / KHR extensions ----
    def pbr(name, base, rough, metal=0.0, coat=0.0, coat_rough=0.0, emit=None, emit_str=0.0, trans=0.0, ior=1.5, alpha=1.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; p_ = m.node_tree.nodes['Principled BSDF']
        p_.inputs['Base Color'].default_value = (*base, 1); p_.inputs['Roughness'].default_value = rough
        p_.inputs['Metallic'].default_value = metal; p_.inputs['Coat Weight'].default_value = coat
        p_.inputs['Coat Roughness'].default_value = coat_rough; p_.inputs['Transmission Weight'].default_value = trans
        p_.inputs['IOR'].default_value = ior
        if emit: p_.inputs['Emission Color'].default_value = (*emit, 1); p_.inputs['Emission Strength'].default_value = emit_str
        return m
    WEB = {   # final approved look (v14): satin pearl bands, blue-tinted glass, amber LED/soffits, silver mullions
        'White': pbr('Fascia_Pearl', (0.83, 0.75, 0.64), 0.21, 0.05, coat=0.5, coat_rough=0.08),
        'Glazing': pbr('Glass', (0.55, 0.72, 0.95), 0.05, trans=1.0, ior=1.5),
        'RailGlass': pbr('RailGlass', (0.9, 0.95, 1.0), 0.02, trans=1.0, ior=1.5),
        'LED': pbr('LED_Amber', (1, 0.7, 0.4), 0.5, emit=(1.0, 0.55, 0.2), emit_str=3.0),
        'SoffitGlow': pbr('Soffit_Amber', (0.8, 0.46, 0.16), 0.35, emit=(1.0, 0.42, 0.09), emit_str=1.2),
        'InteriorCeiling': pbr('Interior_Ceiling', (0.7, 0.42, 0.18), 0.8, emit=(1, 1, 1), emit_str=4.0),
        'InteriorWall': pbr('Interior_Wall', (0.35, 0.2, 0.1), 0.85, emit=(1, 1, 1), emit_str=1.8),
        'LobbyInterior': pbr('Lobby_Interior', (0.9, 0.8, 0.65), 0.7, emit=(1.0, 0.7, 0.42), emit_str=6.0),
        'Mullion': pbr('Mullion_Silver', (0.72, 0.68, 0.62), 0.3, 0.85),
        'PartyWall': pbr('PartyWall', (0.12, 0.1, 0.09), 0.9, emit=(1.0, 0.46, 0.12), emit_str=0.8),
    }
    for o in sc.objects:
        if o.type != 'MESH': continue
        for i, sl in enumerate(o.material_slots):
            if sl.material and sl.material.name in WEB: o.material_slots[i].material = WEB[sl.material.name]
    # ---- bake per-apartment occupancy + colour temperature into COLOR_0 on the interior surfaces ----
    import hashlib
    def cell(bay, fl, salt):
        h = hashlib.md5(f'{bay}:{fl}:{salt}'.encode()).digest(); return h[0]/255.0
    warmA, warmB = (1.0, 0.46, 0.10), (1.0, 0.62, 0.24)
    for o in sc.objects:
        if o.type != 'MESH' or not o.name.startswith(('ceil_', 'room_', 'crown_core_')): continue
        me = o.data
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for v in me.vertices:
            x, y, z = v.co
            bay = int(((math.atan2(y, x)/(2*math.pi)) + 0.5)*18) % 18; fl = int(math.floor((z - Z0)/FH))
            h = min(cell(bay, fl, 1) + max(0.0, (12 - fl)/12)*0.3, 0.999)
            lvl = (0.5 if h > 0.25 else 0.0) + ((0.35 + 0.2*h) if h > 0.45 else 0.0)   # same states as the render: off / dim / lit
            w = cell(bay, fl, 9); c = [warmA[j]*(1-w) + warmB[j]*w for j in range(3)]
            ca.data[v.index].color = (c[0]*lvl, c[1]*lvl, c[2]*lvl, 1.0)
    # ---- web performance: apply modifiers, then merge every part sharing the same material set (a few dozen draw calls, not ~2,400) ----
    from collections import defaultdict
    vl = bpy.context.view_layer
    meshes = [o for o in sc.objects if o.type == 'MESH']
    with bpy.context.temp_override(selected_objects=meshes, selected_editable_objects=meshes, active_object=meshes[0], object=meshes[0]):
        bpy.ops.object.convert(target='MESH')
    groups = defaultdict(list)
    for o in [o for o in sc.objects if o.type == 'MESH']:
        if o.data.users > 1: o.data = o.data.copy()          # instanced fronds etc. become real geometry before joining
        key = tuple(sorted(m.name for m in o.data.materials if m)) + (('COL',) if o.data.color_attributes else ())
        groups[key].append(o)
    for key, objs in groups.items():
        if len(objs) < 2: continue
        with bpy.context.temp_override(selected_objects=objs, selected_editable_objects=objs, active_object=objs[0], object=objs[0]):
            bpy.ops.object.join()
        objs[0].name = '_'.join(k for k in key if k != 'COL')[:60] or 'part'
    print('MERGED', len([o for o in sc.objects if o.type == 'MESH']), 'objects')
    root = bpy.data.objects.new('Isabella', None); col.objects.link(root)
    top = max((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box)
    for o in sc.objects:
        if o is not root and o.parent is None: o.parent = root
    root.scale = (200.0/top,)*3          # real-world metres: crown top = 200 m
    for o in sc.objects:
        if o.type == 'MESH' and o.data.users == 1:
            for f in o.data.polygons: pass
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_materials='EXPORT',
                              export_yup=True, export_draco_mesh_compression_enable=True, export_vertex_color='ACTIVE')
    print('EXPORTED', OUT); raise SystemExit
if '--camsolve' in sys.argv:        # solve the source render's camera: silhouette IoU vs the cutout over az / distance / height
    import numpy as np
    HERE = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.splitext(OUT)[0]
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
    sc.display.shading.single_color = (1, 1, 1); sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    for o in list(sc.objects):
        if o.type == 'MESH' and o.name.startswith(('Plane', 'plaza', 'waterfront_edge')): bpy.data.objects.remove(o)
        elif o.type == 'LIGHT': bpy.data.objects.remove(o)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    sc.display.shading.background_type = 'WORLD'
    HM = 200
    def norm(m):
        ys, xs = np.nonzero(m); m = m[ys.min():ys.max()+1, xs.min():xs.max()+1]
        W = max(1, int(round(m.shape[1]*HM/m.shape[0])))
        yi = (np.arange(HM)*m.shape[0]/HM).astype(int); xi = (np.arange(W)*m.shape[1]/W).astype(int); return m[yi][:, xi]
    ri = bpy.data.images.load(os.path.join(HERE, 'ref', 'SOURCE_OF_TRUTH_cutout.webp')); w_, h_ = ri.size
    REFM = norm((np.array(ri.pixels[:]).reshape(h_, w_, 4)[::-1][..., 3] > 0.5))
    def iou(a, b):
        W = max(a.shape[1], b.shape[1]); pa = np.zeros((HM, W), bool); pb = np.zeros((HM, W), bool)
        pa[:, (W-a.shape[1])//2:(W-a.shape[1])//2+a.shape[1]] = a; pb[:, (W-b.shape[1])//2:(W-b.shape[1])//2+b.shape[1]] = b
        tot = (pa & pb).sum()/(pa | pb).sum()
        top = (pa[:40] & pb[:40]).sum()/max((pa[:40] | pb[:40]).sum(), 1)
        return 0.6*tot + 0.4*top
    zt = Z0 + FLOORS*FH + CROWN_RISE
    r.resolution_x, r.resolution_y = 260, 520; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.type = 'PERSP'
    def shot(az, D, cz, pitch):
        a = math.radians(az); cam.location = (D*math.sin(a), -D*math.cos(a), cz)
        cam.rotation_euler = (math.radians(90 + pitch), 0, a)
        # frame: shift so the tower's vertical span sits in frame
        lo = math.atan2(0 - cz, D) - math.radians(pitch); hi = math.atan2(zt + 4 - cz, D) - math.radians(pitch)
        cd.lens = 12/ (math.tan(hi) - math.tan(lo)) * 2 * 0.92
        cd.shift_y = ((math.tan(hi) + math.tan(lo))/2) * cd.lens/24; cd.shift_x = 0
        r.filepath = TMP + '_cs.png'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath, check_existing=False); px = np.array(im.pixels[:]).reshape(520, 260, 4)[::-1]
        bpy.data.images.remove(im); m = px[..., :3].mean(-1) > 0.5
        if m.sum() < 50: return 0.0
        if m[:, 0].any() or m[:, -1].any() or m[0].any() or m[-1].any(): return 0.0
        return iou(REFM, norm(m))
    best = (-1, None); log = []
    for az in range(-60, 61, 10):
        for D in (90, 140, 220, 400):
            for cz in (2, 20):
                for pitch in (0, 12):
                    v = shot(az, D, cz, pitch); log.append((v, az, D, cz, pitch))
                    if v > best[0]: best = (v, (az, D, cz, pitch))
    print('COARSE', best)
    cur = list(best[1]); stp = [5, 0.35, 8, 4]
    for it in range(4):
        for k in range(4):
            for sgn in (-1, 1):
                c = cur[:]
                c[k] = c[k]*(1 + sgn*stp[1]) if k == 1 else c[k] + sgn*stp[k]
                if k == 2 and c[2] < 0.5: continue
                v = shot(*c)
                if v > best[0]: best = (v, tuple(c)); cur = c
        stp = [x*0.5 for x in stp]
    print('BEST', best)
    _json.dump({'score': best[0], 'az': best[1][0], 'D': best[1][1], 'cz': best[1][2], 'pitch': best[1][3], 'zt': zt}, open(os.path.join(HERE, 'ref', 'refcam.json'), 'w'))
    raise SystemExit
if '--views8' in sys.argv:          # silhouette renders matching ref/turn_*.png framing
    S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'silhouettes.json'))) if False else _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'silhouettes.json')))
    hp = sum(330 - v['top'] for v in S['views'])/8; cx0 = S['cx0']; pxpu = hp/HW
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
    sc.display.shading.single_color = (1, 1, 1); sc.view_settings.view_transform = 'Standard'
    for o in list(sc.objects):
        if o.type == 'MESH' and o.name.startswith('Plane'): bpy.data.objects.remove(o)
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1
    sc.display.shading.background_type = 'VIEWPORT'; sc.display.shading.background_color = (0, 0, 0)
    r.resolution_x, r.resolution_y = 220, 350
    cd.type = 'ORTHO'; cd.ortho_scale = 350/pxpu; cd.sensor_fit = 'VERTICAL'
    cd.shift_x = -(cx0 - 110)/350; zc = Z0 + (330 - 175)/pxpu
    if os.environ.get('FITFRAME'): cd.ortho_scale *= 1.35; zc -= 9
    AZ = [float(x) for x in os.environ.get('AZLIST', '').split(',') if x] or [-44*i for i in range(8)]
    for i, azd in enumerate(AZ):
        a = math.radians(azd); D = 300
        cam.location = (D*math.sin(a), -D*math.cos(a), zc); cam.rotation_euler = (math.pi/2, 0, a)
        r.filepath = os.path.splitext(OUT)[0] + f'_v{i}.png'; bpy.ops.render.render(write_still=True)
    raise SystemExit
if '--beauty' in sys.argv:          # lookdev hero matched to the site background framing
    zt = Z0 + FLOORS*FH
    sc.cycles.samples = int(os.environ.get('SAMPLES', 192)); sc.view_settings.look = os.environ.get('LOOK', 'AgX - Punchy')
    r.resolution_x, r.resolution_y = int(os.environ.get('RX', 1920)), int(os.environ.get('RY', 1080))
    cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.lens = 50
    # matched to the site hero: level camera (straight verticals), lens shift places the tower at 23%..97% of frame height
    cam.location = (0, -240, 3.0); cam.rotation_euler = (math.radians(90), 0, 0); cd.shift_y = 0.262; cd.shift_x = 0.022
    sc.view_settings.exposure = -1.1
    if os.environ.get('MATSTUDY'):      # material study: upper floors from low front-right, like the reference close-up
        cd.shift_y = 0; cd.shift_x = 0; cd.lens = 70
        cam.location = (28, -125, 18); cam.rotation_euler = (Vector((0, 0, 47)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if os.environ.get('REFCAM'):           # the source render's pose (solved by --camsolve), tower framed like the cutout
        RC = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'refcam.json')))
        if ',' in os.environ['REFCAM']: RC.update(dict(zip(('az', 'D', 'cz', 'pitch'), [float(x) for x in os.environ['REFCAM'].split(',')])))
        bpy.context.view_layer.update(); ztop = max((o.matrix_world @ Vector(c_)).z for o in sc.objects if o.type == 'MESH' and not o.name.startswith(('Plane', 'GroundMist')) for c_ in o.bound_box) + 1.5; a_ = math.radians(RC['az']); D_ = RC['D']; cz_ = RC['cz']; pt_ = math.radians(RC['pitch'])
        cam.location = (D_*math.sin(a_), -D_*math.cos(a_), cz_); cam.rotation_euler = (math.radians(90) + pt_, 0, a_)
        cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
        lo = math.atan2(-1.5 - cz_, D_) - pt_; hi = math.atan2(ztop + 0.5 - cz_, D_ - float(os.environ.get('FRONT_R', 12.0))) - pt_   # crown front edge is nearer the camera
        cd.lens = 24/(math.tan(hi) - math.tan(lo)); cd.shift_y = ((math.tan(hi) + math.tan(lo))/2)*cd.lens/24; cd.shift_x = 0
        if os.environ.get('CLAYMAT'):      # structure check: everything clay except rails/glazing
            _cl = bpy.data.materials.new('ClayRC'); _cl.use_nodes = True; _cp = _cl.node_tree.nodes['Principled BSDF']
            _cp.inputs['Base Color'].default_value = (0.62, 0.6, 0.57, 1); _cp.inputs['Roughness'].default_value = 0.7
            for o in sc.objects:
                if o.type != 'MESH': continue
                for i, sl in enumerate(o.material_slots):
                    if sl.material and sl.material.name not in ('RailGlass',): o.material_slots[i].material = _cl   # glazing in clay too: pure massing read
            sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
            light_env.outputs[0].default_value = (0.75, 0.75, 0.77, 1); sc.render.film_transparent = True; os.environ['CLAY_EXPO'] = '1'
            for o in sc.objects:
                if o.type == 'LIGHT' and not o.name.startswith(('Key', 'Rim')): o.hide_render = True
        if os.environ.get('VIEW', 'Khronos PBR Neutral'):
            sc.view_settings.view_transform = os.environ.get('VIEW', 'Khronos PBR Neutral'); sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0.2 if os.environ.get('CLAYMAT') else -1.3))
        if os.environ.get('GLOW', '0') == '1' and not os.environ.get('CLAYMAT'):   # soft bloom on LEDs, soffits and lit rooms, as in the reference
            ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree'); sc.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            rl = ng.nodes.new('CompositorNodeRLayers'); gl_ = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
            gl_.inputs['Type'].default_value = 'Fog Glow'; gl_.inputs['Quality'].default_value = 'High'
            gl_.inputs['Threshold'].default_value = float(os.environ.get('GLOW_T', 0.9)); gl_.inputs['Strength'].default_value = float(os.environ.get('GLOW_S', 0.6))
            gl_.inputs['Size'].default_value = float(os.environ.get('GLOW_SIZE', 0.5))
            ng.links.new(rl.outputs['Image'], gl_.inputs['Image']); ng.links.new(gl_.outputs[0], go.inputs[0])
        if os.environ.get('NOPLANTS'):     # measurement aid: structure only
            for o in sc.objects:
                if o.type == 'MESH' and o.name.startswith(('frond', 'trunk', 'shrub', 'planter', 'bush')): o.hide_render = True
        if os.environ.get('PLANVIEW'):     # top-down orthographic plan check: floors above PLANVIEW hidden, no planting
            import re as _re
            K_ = int(os.environ['PLANVIEW'])
            for o in sc.objects:
                if o.type != 'MESH': continue
                m_ = _re.search(r'_(\d+)$', o.name.split('.')[0])
                if (m_ and int(m_.group(1)) > K_) or o.name.startswith(('frond', 'trunk', 'shrub', 'planter', 'bush', 'Plane', 'plaza', 'waterfront', 'canopy', 'col_', 'plinth', 'fountain')) \
                   or (K_ < FLOORS and o.name.startswith(('top_deck', 'pool', 'connector', 'roof', 'crown_core'))): o.hide_render = True
            for o in sc.objects:     # probe: what sits near the two stray slivers the reviewer saw
                if o.type == 'MESH' and not o.hide_render:
                    bb = [o.matrix_world @ Vector(c_) for c_ in o.bound_box]; cx = sum(v.x for v in bb)/8; cy = sum(v.y for v in bb)/8
                    if (abs(cx - 9.7) < 1.6 and abs(cy - 10.9) < 1.6) or (abs(cx - 10.0) < 1.6 and abs(cy - 5.6) < 1.6): print('PROBE', o.name, round(cx, 1), round(cy, 1), round(max(v.z for v in bb), 1))
            cd.type = 'ORTHO'; cd.ortho_scale = 34; cd.shift_x = cd.shift_y = 0
            cam.location = (0, 0, 300); cam.rotation_euler = (0, 0, 0); r.resolution_x = r.resolution_y = 1400
            sc.render.film_transparent = True
        if os.environ.get('REFSHEET'):     # contact sheet of candidate poses: az,D,cz,pitch;...
            for i, ps in enumerate(os.environ['REFSHEET'].split(';')):
                az_, D_, cz_, pt_ = [float(x) for x in ps.split(',')]; a_ = math.radians(az_); pt_ = math.radians(pt_)
                cam.location = (D_*math.sin(a_), -D_*math.cos(a_), cz_); cam.rotation_euler = (math.radians(90) + pt_, 0, a_)
                lo = math.atan2(-1.5 - cz_, D_) - pt_; hi = math.atan2(ztop + 1.5 - cz_, D_) - pt_
                cd.lens = 24/(math.tan(hi) - math.tan(lo)); cd.shift_y = ((math.tan(hi) + math.tan(lo))/2)*cd.lens/24
                r.filepath = os.path.splitext(OUT)[0] + f'_p{i}.png'; bpy.ops.render.render(write_still=True)
            raise SystemExit
    if os.environ.get('PICK'):             # debug: which surface sits under given pixels
        from bpy_extras.view3d_utils import region_2d_to_vector_3d
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        fr = cam.data.view_frame(scene=sc); mw = cam.matrix_world
        for pxy in os.environ['PICK'].split(';'):
            u, v = [float(x) for x in pxy.split(',')]; u /= r.resolution_x; v = 1 - v/r.resolution_y
            tr, br, bl, tl = [mw @ c for c in fr]
            pt = bl + (br - bl)*u + (tl - bl)*v; d = (pt - mw.translation).normalized(); o = mw.translation.copy()
            for hop in range(4):
                hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, o, d)
                if not hit: print('PICK', pxy, 'sky'); break
                ms = ob.material_slots; mname = ob.data.materials[ob.data.polygons[idx].material_index].name if ob.type == 'MESH' and ob.data.materials else '?'
                print('PICK', pxy, hop, ob.name, mname, tuple(round(x, 2) for x in nrm)); o = loc + d*0.01
                if mname not in ('Glazing', 'RailGlass'): break
        raise SystemExit
    if os.environ.get('PLATE'):            # 3D ground + mist on transparent film; composited over the exact sky plate (no 2D blur)
        r.film_transparent = True
        for o in sc.objects:
            if o.type == 'MESH' and o.name.startswith(('waterfront_edge', 'plaza')): o.hide_render = True
        # real ground: dark paving matched to the plate's ground colour, fading to transparent with distance
        g = bpy.data.materials.new('GroundFade'); g.use_nodes = True; nt = g.node_tree; N = nt.nodes; Lk = nt.links
        for n in list(N): N.remove(n)
        out = N.new('ShaderNodeOutputMaterial'); bsdf = N.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Base Color'].default_value = (0.008, 0.012, 0.009, 1); bsdf.inputs['Roughness'].default_value = 0.32
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
        tc = N.new('ShaderNodeTexCoord'); vl = N.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; Lk.new(tc.outputs['Object'], vl.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value = 26.0; mr.inputs['From Max'].default_value = 70.0; Lk.new(vl.outputs['Value'], mr.inputs['Value'])
        Lk.new(mr.outputs[0], mx.inputs[0]); Lk.new(bsdf.outputs[0], mx.inputs[1]); Lk.new(tr.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], out.inputs['Surface'])
        for o in sc.objects:
            if o.type == 'MESH' and o.name.startswith('Plane'):
                o.is_shadow_catcher = False; o.data.materials.clear(); o.data.materials.append(g)
        # low ground mist: palms and podium sink into atmosphere
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.9)); mist = bpy.context.object; mist.name = 'GroundMist'
        mist.scale = (180, 180, 2.0)
        mm = bpy.data.materials.new('Mist'); mm.use_nodes = True; mn = mm.node_tree.nodes
        mn.remove(mn['Principled BSDF']); vol = mn.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = (0.05, 0.07, 0.07, 1)
        ml = mm.node_tree.links
        mtc = mn.new('ShaderNodeTexCoord'); msep = mn.new('ShaderNodeSeparateXYZ'); ml.new(mtc.outputs['Object'], msep.inputs[0])
        mfall = mn.new('ShaderNodeMapRange'); mfall.interpolation_type = 'SMOOTHERSTEP'      # thick at ground, zero at the top: no edge
        mfall.inputs['From Min'].default_value = -0.5; mfall.inputs['From Max'].default_value = 0.45
        mfall.inputs['To Min'].default_value = 0.008; mfall.inputs['To Max'].default_value = 0.0
        ml.new(msep.outputs['Z'], mfall.inputs['Value']); ml.new(mfall.outputs[0], vol.inputs['Density'])
        ml.new(vol.outputs[0], mn['Material Output'].inputs['Volume']); mist.data.materials.append(mm)
    # crisp 4K settings: narrow pixel filter, detail-preserving denoise, adaptive sampling
    r.filter_size = 1.0
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.008
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    try: sc.cycles.denoising_prefilter = 'ACCURATE'
    except Exception: pass
    sc.cycles.glossy_bounces = 6; sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 16
    if os.environ.get('SAVE_BLEND'):    # full scene for the client's own final pass in Blender (camera, lights, materials ready)
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE_BLEND'])
    r.filepath = os.path.splitext(OUT)[0] + '_hero.png'; bpy.ops.render.render(write_still=True)
    raise SystemExit
if '--crown' in sys.argv or '--detail' in sys.argv or '--refangle' in sys.argv or '--handoff' in sys.argv or '--srccrown' in sys.argv:
    sys.argv.append('--clay')
CLAY = '--clay' in sys.argv
if CLAY:
    clay, _ = mat('Clay', **{'Base Color': (0.62, 0.6, 0.57, 1), 'Roughness': 0.75})
    clay_glass, _ = mat('ClayGlass', **{'Base Color': (0.9, 0.92, 0.95, 1), 'Roughness': 0.03, 'Transmission Weight': 1.0, 'IOR': 1.45})
    # clay everything except balcony glass, which stays clear so planting and setbacks read
    for m in list(bpy.data.materials):
        if m.name in ('Clay', 'ClayGlass'): continue
        for o in sc.objects:
            if o.type != 'MESH': continue
            for i, sl in enumerate(o.material_slots):
                if sl.material is m: o.material_slots[i].material = clay_glass if m.name == 'RailGlass' else clay
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            if m and m.name not in ('Clay', 'ClayGlass'): me.materials[i] = clay_glass if m.name == 'RailGlass' else clay
    bg.inputs['Color'].default_value = (0.35, 0.36, 0.38, 1); ramp.outputs['Color'].links and L.remove(ramp.outputs['Color'].links[0])
    bg.inputs['Strength'].default_value = 0.6
    sc.cycles.samples = 32; sc.view_settings.look = 'None'
    shots = [('front', (0, -620, 34)), ('threeq', (380, -490, 40)), ('back', (-250, 570, 40))]
    if '--handoff' in sys.argv:        # clean hi-res clay plates for image-to-image material work
        zt = Z0 + FLOORS*FH
        for o in sc.objects:
            if o.name.startswith('Plane'): o.hide_render = True        # no studio floor: base sits on clean background
        bg.inputs['Color'].default_value = (0.62, 0.63, 0.65, 1); bg.inputs['Strength'].default_value = 0.9
        sc.cycles.samples = 160; sc.render.film_transparent = False
        PL = [('hero_16x9', 2560, 1440, 50, (0, -260, 4), (0, 0, 36)),
              ('tower_portrait', 1440, 2560, 50, (0, -240, 6), (0, 0, 34)),
              ('crown_closeup', 2560, 1440, 190, (-105, -228, 6), (3, 0, zt + 1))]
        for tag, rx, ry, lens, loc, tg in PL:
            r.resolution_x, r.resolution_y = rx, ry; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.lens = lens
            cam.location = loc; cam.rotation_euler = (Vector(tg) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            r.filepath = os.path.splitext(OUT)[0] + f'_{tag}.png'; bpy.ops.render.render(write_still=True)
        raise SystemExit
    if '--srccrown' in sys.argv:       # front, slightly below: matches the source render's crown view
        zt = Z0 + FLOORS*FH
        r.resolution_x, r.resolution_y = 1000, 640; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = 230
        cam.location = (0, -260, zt - 14); cam.rotation_euler = (Vector((0, 0, zt + 3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        r.filepath = os.path.splitext(OUT)[0] + '_srccrown.png'; bpy.ops.render.render(write_still=True)
        raise SystemExit
    if '--refangle' in sys.argv:       # cameras matched to the user's reference shots
        zt = Z0 + FLOORS*FH
        REFS = [('refcrown', 190, (-105, -228, 6), (3, 0, zt + 1)),      # worm's-eye crown crop
                ('reffull', 50, (0, -260, 4), (0, 0, 36))]                  # low front hero
        for tag, lens, loc, tg in REFS:
            r.resolution_x, r.resolution_y = (1600, 900) if tag == 'refcrown' else (900, 506)
            cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
            cd.lens = lens; cam.location = loc
            cam.rotation_euler = (Vector(tg) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            r.filepath = os.path.splitext(OUT)[0] + f'_{tag}.png'; bpy.ops.render.render(write_still=True)
        raise SystemExit
    if '--detail' in sys.argv:
        for o in sc.objects:
            pass
        cd.lens = 120; zt = Z0 + FLOORS*FH
        DET = [('body', (40, -95, Z0 + 0.5*FLOORS*FH - 4), (0, 0, Z0 + 0.5*FLOORS*FH)),
               ('podium', (35, -80, 3), (0, 0, Z0 - 1)),
               ('crown', (50, -110, zt - 6), (0, 0, zt))]
        for tag, loc, tg in DET:
            cam.location = loc; cam.rotation_euler = (Vector(tg) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            r.filepath = os.path.splitext(OUT)[0] + f'_{tag}.png'; bpy.ops.render.render(write_still=True)
        raise SystemExit
    if '--crown' in sys.argv:
        for o in sc.objects:
            if o.name.startswith(('glaze_', 'rail_', 'roof_rail')): o.hide_render = True
        ztop = Z0 + FLOORS*FH; tgt = Vector((0, 0, ztop - 2)); cd.lens = 140
        shots = [(f'c{i}', (180*math.sin(a), -180*math.cos(a), ztop - 14)) for i, a in enumerate((0, 1.2, 2.4, 3.6, 4.8))]
else:
    ztop = Z0 + FLOORS*FH
    shots = [('front', (0, -620, 34)), ('crown', (150*math.sin(-0.4), -150*math.cos(-0.4), ztop - 10))]
    sc.cycles.samples = 128
for tag, loc in shots:
    tg = Vector((0, 0, Z0 + FLOORS*FH - 1)) if tag == 'crown' else tgt
    if tag == 'crown': cd.lens = 120
    cam.location = loc; cam.rotation_euler = (tg - cam.location).to_track_quat('-Z', 'Y').to_euler()
    r.filepath = os.path.splitext(OUT)[0] + f'_{tag}.png'
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + '.blend')
print('DONE', OUT)
