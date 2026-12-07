"""Bronze "suit" network: one connected strap graph refitted as smooth, constant-standoff centrelines.

  python3 -I blender/suit_fit.py            -> blender/suit_graph.json

Input: blender/ribbons_3d.json (video-fitted centrelines, build_tower frame, see ribbon_fit.py).
Every strap run (edge) starts and ends on a node: a junction on another chain, a crown landing,
the roof ring, or the podium roof. Chains are fitted first, branches after them (their end nodes sit
on the fitted chain, with tangent continuity). Each run is a clamped cubic B-spline (one control point
per ~CP_SPACING m, curvature penalty), alternated with projection onto the slab-nose envelope grown by
OFF (constant stand-off; the north-lobe groove is bridged so straps never dip into it).
"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import ribbon_fit as R
R._use_cad()

# ---- section (measured on the physical-model video, see report) ----
STRAP_W, STRAP_D, STRAP_R = 1.5, 0.6, 0.22
CLEAR = 0.5                      # strap back to slab nose (m)
OFF = CLEAR + STRAP_D / 2        # centreline stand-off beyond the slab nose
CP_SPACING = 4.0                 # B-spline control spacing (m): no wiggle shorter than ~1.5 floors
LAM = 0.08                       # curvature penalty
STEP = 0.5                       # output sampling (m)
LEG = 4.5                        # min tangent leg at a junction: Y-merge fillet ~3-4 strap widths
H = R.FLOORS * R.FLOOR_H
TER_H, SKY_H = R.TER_FLOOR / R.FLOORS, R.SKY_FLOOR / R.FLOORS
TER_DROP = float(os.environ.get('SUIT_TER_DROP', R.FLOOR_H))   # V_terrace sits one floor high even after re-anchoring (arch error 6.7 -> 6.2 px)

XE = R.xe_at(R.LOBE_Y0); CC = R.LOBE_CC * XE; RL = XE - CC

def env_raw(t, h, off):
    """Envelope point(s) (x, y, z) at plan angle t, height fraction h, offset off along the true normal."""
    t, h = np.broadcast_arrays(np.asarray(t, float), np.asarray(h, float))
    hc = np.clip(h, 0, 1)
    x, y, _, _ = R.plan_pt(t, hc, 0.0)
    k = R.belly(hc)
    m = (y / k > R.LOBE_Y0 + 1e-6) & (np.abs(x / k) < CC)        # bridge the north-lobe groove
    y = np.where(m, (R.LOBE_Y0 + RL) * k, y)
    return x, y, hc

SM_K, SM_DT, SM_SIG = 18, 0.008, 0.05   # plan smoothing stencil (rad): the slab outline has ~20-30 deg creases at the
                                          # lobe and south-round seams; the strap bridges them (<0.2 m inside a crease)
_SMW = np.exp(-0.5 * (np.arange(-SM_K, SM_K + 1) * SM_DT / SM_SIG) ** 2); _SMW /= _SMW.sum()
def env_smooth(t, h):
    xs = ys = 0.0
    for j, w in zip(range(-SM_K, SM_K + 1), _SMW):
        x, y, hc = env_raw(t + j * SM_DT, h, 0); xs = xs + w * x; ys = ys + w * y
    return xs, ys

def env(t, h, off):
    t, h = np.broadcast_arrays(np.asarray(t, float), np.asarray(h, float))
    x, y = env_smooth(t, h)
    dt = 4e-3
    xa, ya = env_smooth(t - dt, h); xb, yb = env_smooth(t + dt, h)
    tx, ty = xb - xa, yb - ya; L = np.hypot(tx, ty) + 1e-12
    nx, ny = ty / L, -tx / L                     # plan runs counter-clockwise -> (ty, -tx) is outward
    X, Y = x + nx * off, y + ny * off
    z0 = R.base_z + h * H
    Z = z0 + R.shear(Y, np.minimum(z0, R.top_z))
    return np.stack([X, Y, Z], -1), np.stack([nx, ny, np.zeros_like(nx)], -1)

TG = np.linspace(-np.pi, np.pi, 2400, endpoint=False)
_GRID = {}
def _grid(h):
    """Smoothed outline (x, y) at quantised height h (cached): nearest-point projection on the same outline the
    strap is offset from (projecting onto the raw outline collapsed points round a convex crease -> kinks)."""
    key = int(round(min(max(h, -0.2), 1.05) / 0.002))
    if key not in _GRID: _GRID[key] = env_smooth(TG, np.full_like(TG, key * 0.002))
    return _GRID[key]

def to_th(P):
    """3D points -> (t, h) of the nearest smoothed-envelope point at the same height."""
    P = np.atleast_2d(P); out = []
    for p in P:
        z0 = p[2] - R.shear(p[1], min(p[2], R.top_z))
        h = (z0 - R.base_z) / H
        x, y = _grid(h)
        d2 = (x - p[0]) ** 2 + (y - p[1]) ** 2; i = int(np.argmin(d2))
        # parabolic refinement between grid neighbours
        a_, b_, c_ = d2[i - 1], d2[i], d2[(i + 1) % len(TG)]
        den = a_ - 2 * b_ + c_; f = 0.5 * (a_ - c_) / den if den > 1e-12 else 0.0
        out.append((TG[i] + np.clip(f, -1, 1) * (TG[1] - TG[0]), h))
    return np.array(out)

def roof_z(y): return R.top_z + R.shear(y, R.top_z)

def project(P, free_a=False, free_b=False):
    """Snap skin points onto the envelope at OFF; points above the roof blend to free space, and so do the
    first/last ~10 m of a run that lands on the crown (free_a / free_b)."""
    P = P.copy(); th = to_th(P)
    S, N = env(th[:, 0], th[:, 1], OFF)
    above = P[:, 2] - roof_z(P[:, 1])
    w = np.clip(1 - (above - 0.5) / 3.0, 0, 1)[:, None]          # full snap below roof+0.5, free above roof+3.5
    sl = arclen(P); wf = np.ones(len(P))
    if free_a: wf *= np.clip((sl - 4.0) / 8.0, 0, 1)
    if free_b: wf *= np.clip((sl[-1] - sl - 4.0) / 8.0, 0, 1)
    wf = np.maximum(wf, np.clip((1.5 - above) / 1.5, 0, 1))      # never free below the roof lip (+upstand): it would cut the top slabs
    w = w * wf[:, None]
    return P * (1 - w) + S * w

# ---- clamped cubic B-spline least squares with fixed ends / end tangents ----
def bbasis(u, n):
    k = 3; inner = np.linspace(0, 1, n - k + 1)
    T = np.r_[[0] * k, inner, [1] * k]
    u = np.clip(u, 0, 1 - 1e-9)
    B = np.zeros((len(u), len(T) - 1))
    for i in range(len(T) - 1):
        B[:, i] = (T[i] <= u) & (u < T[i + 1])
    for d in range(1, k + 1):
        Bn = np.zeros((len(u), len(T) - 1 - d))
        for i in range(len(T) - 1 - d):
            a = (u - T[i]) / (T[i + d] - T[i]) if T[i + d] > T[i] else 0
            b = (T[i + d + 1] - u) / (T[i + d + 1] - T[i + 1]) if T[i + d + 1] > T[i + 1] else 0
            Bn[:, i] = a * B[:, i] + b * B[:, i + 1]
        B = Bn
    return B

def arclen(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

def resample(P, step):
    s = arclen(P); n = max(3, int(round(s[-1] / step)) + 1); si = np.linspace(0, s[-1], n)
    return np.stack([np.interp(si, s, P[:, k]) for k in range(3)], 1)

def bfit(Q, a=None, b=None, ta=None, tb=None, closed=False, spacing=CP_SPACING, lam=LAM):
    """Fit a smooth curve to ordered points Q. a/b: fixed end positions, ta/tb: unit end tangents
    (direction of travel). Returns the dense curve (STEP m)."""
    Q = np.asarray(Q, float)
    if closed:
        Q = np.r_[Q[-8:], Q, Q[:8]]
    s = arclen(Q); L = s[-1]; u = s / L
    n = int(max(5, round(L / spacing) + 3))
    B = bbasis(u, n)
    D = np.diff(np.eye(n), 2, axis=0) * (n / 4.0)
    A = np.r_[B, math.sqrt(lam) * D]; Y = np.r_[Q, np.zeros((n - 2, 3))]
    fixed = {}
    if a is not None: fixed[0] = np.asarray(a, float)
    if b is not None: fixed[n - 1] = np.asarray(b, float)
    h = max(L / (n - 3) / 3.0, LEG)                         # first control leg of a clamped cubic (fillet size)
    if ta is not None and a is not None: fixed[1] = fixed[0] + np.asarray(ta) * h
    if tb is not None and b is not None: fixed[n - 2] = fixed[n - 1] - np.asarray(tb) * h
    free = [i for i in range(n) if i not in fixed]
    C = np.zeros((n, 3))
    for i, v in fixed.items(): C[i] = v
    rhs = Y - A[:, list(fixed)] @ np.array([fixed[i] for i in fixed]) if fixed else Y
    sol, *_ = np.linalg.lstsq(A[:, free], rhs, rcond=None)
    C[free] = sol
    ue = np.linspace(0, 1, max(50, int(L / 0.25)))
    P = bbasis(ue, n) @ C
    if closed:   # cut the wrap padding back off and close
        se = arclen(P); s0, s1 = s[8], s[-9]
        P = np.stack([np.interp(np.linspace(s0, s1, int((s1 - s0) / STEP)), se, P[:, k]) for k in range(3)], 1)
        return P
    return resample(P, STEP)

def smooth_skin(Q, a=None, b=None, ta=None, tb=None, closed=False, iters=3, spacing=CP_SPACING, lam=LAM, free_a=False, free_b=False):
    P = np.asarray(Q, float)
    for it in range(iters):
        P = bfit(P, a, b, ta, tb, closed, spacing, lam)
        P = project(P, free_a, free_b)
        if a is not None: P[0] = a
        if b is not None: P[-1] = b
    # final pass: smooth the projection displacement along the curve (constant stand-off without per-point jogs)
    d = project(P, free_a, free_b) - P
    d = gsmooth(d, 6)
    sl = arclen(P); pin = np.ones(len(P))
    if a is not None: pin *= np.clip(sl / 6.0, 0, 1)
    if b is not None: pin *= np.clip((sl[-1] - sl) / 6.0, 0, 1)
    P = P + d * pin[:, None]
    P = gsmooth(P, 2, pin=True)
    return P

def gsmooth(V, sig, pin=False):
    """Gaussian smoothing along the curve, sigma in samples (STEP m each); ends pinned if pin."""
    n = len(V); r = int(3 * sig); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    Vp = np.r_[np.repeat(V[:1], r, 0), V, np.repeat(V[-1:], r, 0)]
    out = np.stack([np.convolve(Vp[:, j], k, 'valid') for j in range(V.shape[1])], 1)
    if pin:
        w = np.clip(np.arange(n) / (2 * r + 1), 0, 1); w = np.minimum(w, w[::-1])[:, None]
        out = V * (1 - w) + out * w
    return out

def tangent_at(P, i):
    i = int(np.clip(i, 1, len(P) - 2)); v = P[i + 1] - P[i - 1]; return v / np.linalg.norm(v)

def nearest_idx(P, q): return int(np.argmin(np.linalg.norm(P - np.asarray(q), axis=1)))

# ---------------------------------------------------------------- raw strap runs
D = json.load(open(os.path.join(HERE, 'ribbons_3d.json')))
S = {s['name']: np.array(s['points'], float) for s in D['straps']}
# Height re-anchoring: ribbons_3d.json was mapped physical-model -> CAD with the terrace floor at phys floor 23. Overlaying the
# CAD slab levels on held-out frame 38 puts the video terrace floor (planter slab) on phys floor 25 and its ceiling on 27, so the
# old map put everything near the terrace 1-2 floors low/high. Undo the old map and apply the corrected one.
PH_OLD = [0, D['meta']['phys_floors']['TER_FLOOR'], D['meta']['phys_floors']['SKY_FLOOR'], D['meta']['phys_floors']['FLOORS']]
PH_NEW = [0, int(os.environ.get('SUIT_PHYS_TER', 25)), PH_OLD[2], PH_OLD[3]]
CADF = [0, R.TER_FLOOR, R.SKY_FLOOR, R.FLOORS]
def _remap(P):
    P = P.copy(); f = (P[:, 2] - R.base_z) / R.FLOOR_H; m = (f > 0) & (f < CADF[-1])
    fp = np.interp(f[m], CADF, PH_OLD); P[m, 2] = R.base_z + np.interp(fp, PH_NEW, CADF) * R.FLOOR_H
    return P
S = {k: (_remap(v) if k.startswith('V_') else v) for k, v in S.items()}   # E_* came from the drawings (CAD fractions)

def seg(name, i0=0, i1=None, rev=False):
    P = S[name][i0:i1]
    return P[::-1] if rev else P

def podium_end(P, down=True):
    """Extend a run that reaches the tower base straight down the lobby glass onto the podium roof."""
    q = P[-1]; z1 = R.PODIUM_H - 0.3
    if q[2] <= z1 + 0.5: return P
    th = to_th(q[None])[0]
    ext = [env(th[0], (z - R.base_z) / H, OFF)[0] for z in np.linspace(q[2], z1, 8)[1:]]
    return np.r_[P, np.array(ext)]

# V_terrace: lower by one floor at its start, fading to zero where it hands over to V_W_mid
_vt = S['V_terrace'].copy(); _w = np.linspace(1, 0, len(_vt)) ** 1.0
_vt[:, 2] -= TER_DROP * _w; S['V_terrace_low'] = _vt
_wm0 = S['V_W_mid'][0]; _k = nearest_idx(_vt, _wm0)

def th_pts(th):
    th = np.asarray(th, float); return env(th[:, 0], th[:, 1], OFF)[0]

FL = 1.0 / R.FLOORS
NODES, EDGES = {}, []
def node(name, p, kind): NODES[name] = dict(p=np.asarray(p, float).round(4).tolist(), kind=kind); return np.asarray(p, float)

# ---- C1: crown landing -> along the roof edge -> RW -> down the north-west edge -> podium
c1_raw = np.r_[seg('V_crown_arch', rev=True), seg('V_NW_upper', 1), seg('V_NW_lower')]
c1_raw = podium_end(c1_raw)
c1 = smooth_skin(c1_raw, a=c1_raw[0], b=c1_raw[-1], free_a=True)
node('CR1', c1[0], 'crown'); node('P_NW', c1[-1], 'podium')
_wu = S['V_W_upper']; _q = _wu[np.nonzero(_wu[:, 2] < roof_z(_wu[:, 1]) + 1.0)[0][0]]   # where the W_upper fit comes down over the roof lip
iRW = nearest_idx(c1, _q); RW = node('RW', c1[iRW], 'junction')
EDGES.append(dict(name='nw_edge', a='CR1', b='P_NW', pts=c1, raw=c1_raw))

def on_chain(chain, q, sign, name, kind='junction', toward=None):
    """Node on a fitted chain nearest q; tangent = sign * chain tangent, bent toward 'toward' (the branch's raw
    departure point) when the branch leaves at a wide angle, so the fork is a fillet, not a hook."""
    i = nearest_idx(chain, q); p = chain[i]; node(name, p, kind)
    t = sign * tangent_at(chain, i)
    if toward is not None:
        v = np.asarray(toward, float) - p; v /= np.linalg.norm(v)
        if t @ v < 0.5: t = t + v; t /= np.linalg.norm(t)
    return p, t

# ---- C2: J_vee -> leaf U-bottom (TIP) -> up the south-west edge -> crown landing. Fitted as two runs that meet at
#          the U-bottom with one tangent, so the leaf keeps its tight rounded tip (a single spline cut it off by ~6 m).
vee = S['V_W_vee']
JV, tJV = on_chain(c1, vee[0], +1, 'J_vee', toward=vee[6])
iT = int(np.argmin(vee[:, 2])); TIP = project(vee[iT:iT + 1])[0]; tT = vee[iT + 2] - vee[iT - 2]; tT /= np.linalg.norm(tT)
node('TIP', TIP, 'junction')
c2a_raw = np.r_[JV[None], vee[2:iT], TIP[None]]
c2a = smooth_skin(c2a_raw, a=JV, b=TIP, ta=tJV, tb=tT)
c2b_raw = np.r_[TIP[None], vee[iT + 1:]]
c2b = smooth_skin(c2b_raw, a=TIP, b=vee[-1], ta=tT, free_b=True)
c2 = np.r_[c2a, c2b[1:]]; c2_raw = np.r_[c2a_raw, c2b_raw[1:]]
node('CR2', c2[-1], 'crown')
EDGES.append(dict(name='vee', a='J_vee', b='CR2', pts=c2, taper_a=True, raw=c2_raw))

# ---- C4: from the U-bottom down to the podium (south-west lower)
sw = S['V_SW_lower']
_, tTIP = on_chain(c2, TIP, +1, 'TIP', toward=sw[4])
c4_raw = podium_end(np.r_[TIP[None], sw[2:]])
c4 = smooth_skin(c4_raw, a=TIP, b=c4_raw[-1], ta=tTIP)
node('P_SW', c4[-1], 'podium')
EDGES.append(dict(name='sw_lower', a='TIP', b='P_SW', pts=c4, taper_a=True, raw=c4_raw))

# ---- C3: terrace arch (one floor lower) -> down the west face -> merges into the leaf's right arm
_zc = R.base_z + R.SKY_FLOOR * R.FLOOR_H - R.FLOOR_H                  # leaves the NW strand ~1 floor below the terrace ceiling (crops t=4, 9.5)
_ia = int(np.argmin(np.abs(c1[:, 2] - _zc) + 100 * (c1[:, 1] < 12)))
JA, tJA = on_chain(c1, c1[_ia], -1, 'J_arch', toward=_vt[6])
wm = S['V_W_mid']
_i = nearest_idx(c2, wm[-1]); JM, tJM = on_chain(c2, wm[-1], -1, 'J_mid', toward=2 * c2[_i] - wm[-4])
c3_raw = np.r_[JA[None], _vt[4:_k], wm[1:-1], JM[None]]
c3 = smooth_skin(c3_raw, a=JA, b=JM, ta=tJA, tb=tJM)
EDGES.append(dict(name='arch_mid', a='J_arch', b='J_mid', pts=c3, taper_a=True, taper_b=True, raw=c3_raw))

# ---- C5: RW -> down the west face -> round the south end -> up the east face -> NE top corner -> along the top edge
#          over the north lobes (bronze band at the top of the lobes in video frames 0-12) -> NW top corner -> along the
#          west top edge back into RW (merging with the crown arch). No closed roof ring: the video shows no bronze round
#          the south/east roof edge (a full ring scored 11.6 px against the video and cut the sheared top slabs).
up, eu = S['V_W_upper'], S['E_upper']
_, tRW = on_chain(c1, RW, -1, 'RW', toward=up[nearest_idx(up, _q) + 4])
eu_cut = eu[eu[:, 1] < 12.0]                                   # stay on the east face (no bronze in the groove in the video)
up_cut = up[nearest_idx(up, _q) + 2:]
H_TOP = 0.99                                                   # top band ~1.7 m below the roof slab nose
t_rw = to_th(RW[None])[0][0]
top_th = [(0.55, H_TOP - 0.01), (0.85, H_TOP), (1.2, H_TOP), (np.pi / 2, H_TOP), (1.95, H_TOP), (2.3, H_TOP), (2.6, H_TOP - 0.005),
          (2.85, H_TOP - 0.01), (t_rw - 0.12, (RW[2] - R.base_z) / H + 0.004)]
_iw = nearest_idx(c1, RW); _tin = -tangent_at(c1, _iw)          # arrives heading south, the crown arch's direction
c5_raw = np.r_[RW[None], up_cut, eu_cut, th_pts(top_th), RW[None]]
c5 = smooth_skin(c5_raw, a=RW, b=RW, ta=tRW, tb=_tin)
EDGES.append(dict(name='upper_east_top', a='RW', b='RW', pts=c5, taper_a=True, taper_b=True, raw=c5_raw))

# ---- C7: J_vee -> across the north lobes just under the terrace planter -> NE corner -> down the east face
#          (E_low) -> E_S_base -> podium
el, eb = S['E_low'], S['E_S_base']
t_jv = to_th(JV[None])[0][0]
nw_th = [(t_jv - 0.05, TER_H - 0.3 * FL), (2.0, TER_H - 0.5 * FL), (np.pi / 2, TER_H - 0.9 * FL), (1.2, TER_H - 1.2 * FL), (0.95, TER_H - 1.3 * FL)]
el_cut = el[el[:, 1] < 12.0][::-1]                             # east face part, north end first
JV2, tJV2 = on_chain(c1, JV + np.array([0, 0, 0.5]), -1, 'J_vee', toward=th_pts(nw_th)[1])   # leaves upward-tangent, turns east
c7_raw = np.r_[JV[None], th_pts(nw_th), el_cut, eb[::-1][2:]]
c7_raw = podium_end(c7_raw)
c7 = smooth_skin(c7_raw, a=JV, b=c7_raw[-1], ta=tJV2)
node('P_SE', c7[-1], 'podium')
EDGES.append(dict(name='north_wrap_east', a='J_vee', b='P_SE', pts=c7, taper_a=True, raw=c7_raw))

# ---- C9: east eye, upper strand: SE (on C7) -> E_mid -> NE1 (on C7)
em = S['E_mid']
em_cut = em[em[:, 1] < 10.0]
SE, tSE = on_chain(c7, eb[-1], -1, 'SE', toward=em_cut[4])
iNE = nearest_idx(c7, el_cut[0]); NE1 = c7[iNE]; node('NE1', NE1, 'junction'); tNE = -tangent_at(c7, iNE)
c9_raw = np.r_[SE[None], em_cut[2:], NE1[None]]
c9 = smooth_skin(c9_raw, a=SE, b=NE1, ta=tSE, tb=tNE)
EDGES.append(dict(name='east_eye_upper', a='SE', b='NE1', pts=c9, taper_a=True, taper_b=True, raw=c9_raw))

# ---------------------------------------------------------------- checks + export
def frames_ok(P):
    T = np.diff(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ang = np.degrees(np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1)))
    return float(ang.max()) if len(ang) else 0.0

def band_normals(P, closed=False):
    """Face normal of the flat band per sample: the envelope's outward normal on the facade (width lies flat on
    the facade), carried by a rotation-minimising frame where the strap leaves the skin above the roof."""
    n = len(P)
    T = np.gradient(P, axis=0) if not closed else (np.roll(P, -1, 0) - np.roll(P, 1, 0))
    T /= np.linalg.norm(T, axis=1)[:, None]
    th = to_th(P); _, Ne = env(th[:, 0], th[:, 1], OFF)
    above = P[:, 2] - roof_z(P[:, 1]); w = np.clip(1 - (above - 0.5) / 3.0, 0, 1)
    # RMF (double reflection) seeded from the most "skin" sample, propagated both ways
    i0 = int(np.argmax(w)); Nr = np.zeros_like(P)
    v = Ne[i0] - T[i0] * (Ne[i0] @ T[i0]); Nr[i0] = v / np.linalg.norm(v)
    for rng in (range(i0 + 1, n), range(i0 - 1, -1, -1)):
        prev = i0
        for i in rng:
            v1 = P[i] - P[prev]; c1 = v1 @ v1
            if c1 < 1e-12: Nr[i] = Nr[prev]; prev = i; continue
            rL = Nr[prev] - (2 / c1) * (v1 @ Nr[prev]) * v1; tL = T[prev] - (2 / c1) * (v1 @ T[prev]) * v1
            v2 = T[i] - tL; c2 = v2 @ v2
            Nr[i] = rL - (2 / c2) * (v2 @ rL) * v2 if c2 > 1e-12 else rL
            prev = i
    Nb = Ne * w[:, None] + Nr * (1 - w[:, None])
    Nb = gsmooth(Nb, 4) if not closed else Nb
    Nb -= T * (Nb * T).sum(1)[:, None]; Nb /= np.linalg.norm(Nb, axis=1)[:, None]
    tw = np.degrees(np.arccos(np.clip((Nb[1:] * Nb[:-1]).sum(1), -1, 1)))
    return Nb, float(tw.max())

MAX_TURN = 7.0      # deg between 0.5 m sections (bend radius >= ~4 m, i.e. ~2.7 strap widths)
def limit_turn(P, closed=False, it=400):
    """Relax only the samples where the run bends tighter than MAX_TURN (ends pinned) - a cast band has no kinks."""
    P = P.copy(); n = len(P)
    for _ in range(it):
        A = np.roll(P, 1, 0); B = np.roll(P, -1, 0)
        t0 = P - A; t1 = B - P
        c = (t0 * t1).sum(1) / (np.linalg.norm(t0, axis=1) * np.linalg.norm(t1, axis=1) + 1e-12)
        ang = np.degrees(np.arccos(np.clip(c, -1, 1)))
        if not closed: ang[[0, n - 1]] = 0
        bad = ang > MAX_TURN
        if not bad.any(): break
        # widen the relaxed zone by 2 samples so the bend spreads out instead of moving the kink
        badw = bad | np.roll(bad, 1) | np.roll(bad, -1) | np.roll(bad, 2) | np.roll(bad, -2)
        if not closed: badw[[0, n - 1]] = False
        P[badw] += 0.4 * ((A + B) / 2 - P)[badw]
    return P

for e in EDGES:
    if not e.get('closed'): e['pts'] = limit_turn(e['pts'])
    e['nrm'], e['twist'] = band_normals(e['pts'], e.get('closed', False))

deg = {k: 0 for k in NODES}
for e in EDGES:
    if e.get('closed'): deg[e['a']] += 2; continue
    deg[e['a']] += 1; deg[e['b']] += 1
for k, v in NODES.items():   # junctions sit inside a chain that passes through them: +2
    if v['kind'] == 'junction' and any(not e.get('closed') and k not in (e['a'], e['b']) and
                                       np.min(np.linalg.norm(e['pts'] - np.array(v['p']), axis=1)) < 0.05 for e in EDGES):
        deg[k] += 2
LAND = {'crown', 'podium'}
free = [k for k, v in NODES.items() if v['kind'] not in LAND and deg[k] < 3]
print('FREE_ENDS', len(free), free)
out = dict(section=dict(w=STRAP_W, d=STRAP_D, r=STRAP_R, standoff=OFF, clear=CLEAR),
           nodes=NODES,
           edges=[dict(name=e['name'], a=e['a'], b=e['b'], closed=bool(e.get('closed')), taper_a=bool(e.get('taper_a')),
                       taper_b=bool(e.get('taper_b')), pts=np.round(e['pts'], 4).tolist(), nrm=np.round(e['nrm'], 4).tolist()) for e in EDGES],
           meta=dict(source='blender/suit_fit.py from ribbons_3d.json', cp_spacing=CP_SPACING, lam=LAM))
json.dump(out, open(os.path.join(HERE, 'suit_graph.json'), 'w'))
for e in EDGES:
    P = e['pts']; dev = np.linalg.norm(e['raw'][:, None] - P[None], axis=2).min(1) if 'raw' in e else np.zeros(1)
    print(f"dev from raw: mean {dev.mean():.2f} max {dev.max():.2f} m | ", end='')
    print(f"{e['name']:18s} {e['a']:>6s}->{e['b']:<6s} L={arclen(P)[-1]:6.1f} m  n={len(P):4d}  max step-turn={frames_ok(P):5.2f} twist={e['twist']:5.2f} deg  nan={np.isnan(P).any()}")
print('nodes', {k: (v['kind'], deg[k]) for k, v in NODES.items()})
