"""Crown landings: fuse the straps into the touch-up crown loop as one casting (plain python).

  python3 -I blender/suit_crown.py <loop_rings.npy> [out.npy]

<loop_rings.npy>: crown_loop vertices in world space, shape (rings, 24, 3), dumped from the .blend.
What it fixes (docs/cast-plan.md, "Crown landings"):
  1 RW: the perimeter strap's two ends stop 1.6 m beside the loop      -> fused with the loop
  2 V tip: nw_edge drops to a free point below the loop                -> its last metres become a merge into the loop
  3 the west arch runs alongside and through the loop                  -> fused where they meet
  4 vee's old landing ran under the pad to a stub                      -> new connector rising into the loop
All members (loop, straps, connectors) are exact distance fields; the region is blended with the same smooth
minimum as the facade joins (suit_joins.py) and meshed once. Output uses the same patch format, so
suit_joins_stitch.py swaps it in; DEAD samples mark original geometry to drop (nw_edge's old tail).
"""
import sys, os, json, math
import numpy as np
from scipy.spatial import cKDTree
from skimage import measure
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import suit_joins as SJ

G, W, D, R = SJ.G, SJ.W, SJ.D, SJ.R
K = float(os.environ.get('CROWN_K', '1.6'))
RES = float(os.environ.get('CROWN_RES', '0.055'))
SAMP = SJ.SAMP
NW_CUT = int(os.environ.get('NW_CUT', '14'))   # nw_edge keeps its fitted points from here on; earlier ones are replaced
LOOP_ROUND = float(os.environ.get('LOOP_ROUND', '0.12'))   # m: edge radius on the loop's polygon section
LOOP_NW = int(os.environ.get('LOOP_NW', '132')); LOOP_VEE = 120   # loop rings where the new connectors merge


def hermite(p0, t0, p1, t1, n=None):
    L = np.linalg.norm(p1 - p0); h = 0.55 * L
    n = n or max(8, int(L / 0.25))
    s = np.linspace(0, 1, n)[:, None]
    h00, h10, h01, h11 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2, s**3 - s**2
    return h00 * p0 + h10 * h * t0 + h01 * p1 + h11 * h * t1


def transport(P, n0):
    """band normals along P by parallel transport from n0."""
    N = [n0 / np.linalg.norm(n0)]
    for i in range(1, len(P)):
        t = P[min(i + 1, len(P) - 1)] - P[i - 1]; t /= np.linalg.norm(t)
        n = N[-1] - t * (N[-1] @ t); N.append(n / np.linalg.norm(n))
    return np.array(N)


def loop_member(rings):
    """Exact field of the touch-up loop: its own 24-vertex section, lerped between rings, closed."""
    n = len(rings); C = rings.mean(1)
    seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); sl = np.r_[0, np.cumsum(seg)]
    u = np.arange(0, sl[-1], SAMP)
    i = np.clip(np.searchsorted(sl, u, side='right') - 1, 0, n - 1); f = ((u - sl[i]) / seg[i])[:, None]
    nxt = (i + 1) % n
    p = C[i] * (1 - f) + C[nxt] * f
    V = rings[i] * (1 - f[:, :, None]) + rings[nxt] * f[:, :, None]        # (m, 24, 3)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]
    b = V[:, 0] - p; b -= t * np.sum(b * t, 1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]
    nn = np.cross(t, b)
    rel = V - p[:, None]
    poly = np.stack([np.sum(rel * b[:, None], 2), np.sum(rel * nn[:, None], 2)], -1)   # (m, 24, 2)
    ring_of = i
    return dict(name='loop', p=p, t=t, n=nn, b=b, poly=poly, closed=True, kd=cKDTree(p), ring=ring_of,
                hw=np.full(len(p), np.abs(poly[..., 0]).max(1).mean()))


def poly_sdf(q, poly):
    """signed distance of 2D points q (m,2) to per-point polygons poly (m,k,2)."""
    a = poly; bq = np.roll(poly, -1, 1)
    e = bq - a; w = q[:, None] - a
    h = np.clip(np.sum(w * e, 2) / np.maximum(np.sum(e * e, 2), 1e-12), 0, 1)
    d = np.sqrt(np.min(np.sum((w - e * h[..., None])**2, 2), 1))
    c1 = (a[..., 1] <= q[:, None, 1]) & (bq[..., 1] > q[:, None, 1])
    c2 = (a[..., 1] > q[:, None, 1]) & (bq[..., 1] <= q[:, None, 1])
    cross = e[..., 0] * w[..., 1] - e[..., 1] * w[..., 0]
    wn = np.sum(c1 & (cross > 0), 1) - np.sum(c2 & (cross < 0), 1)
    return np.where(wn != 0, -d, d)


def member_sdf(m, X):
    if 'poly' not in m:
        return SJ.run_sdf(m, X)
    _, j = m['kd'].query(X)
    d = X - m['p'][j]
    q = np.stack([np.sum(d * m['b'][j], 1), np.sum(d * m['n'][j], 1)], 1)
    if LOOP_ROUND > 0:   # round the loop's sharp section edges so marching cubes can't saw-tooth them
        pl = m['poly'][j]; c = pl.mean(1, keepdims=True); hw = np.abs(pl - c).max(1, keepdims=True)
        pl = c + (pl - c) * np.maximum(hw - LOOP_ROUND, 1e-3) / hw
        return poly_sdf(q, pl) - LOOP_ROUND
    return poly_sdf(q, m['poly'][j])


def strap_member(name, P, N, taper_a, taper_b):
    e = dict(name=name, pts=P.tolist(), nrm=N.tolist(), taper_a=taper_a, taper_b=taper_b)
    r = SJ.run_samples(e); r['hw'] = np.full(len(r['p']), W / 2); return r


def build(rings):
    E = {e['name']: e for e in G['edges']}
    loop = loop_member(rings)
    LC = rings.mean(1); LT = np.roll(LC, -1, 0) - np.roll(LC, 1, 0); LT /= np.linalg.norm(LT, axis=1)[:, None]
    # inward offset (towards the loop's plan centroid) so connector tips bury inside the loop band
    cen = LC.mean(0)

    # nw_edge: keep pts[NW_CUT:], new head that merges into the loop heading south
    P = np.array(E['nw_edge']['pts']); N = np.array(E['nw_edge']['nrm'])
    p1 = P[NW_CUT]; t1 = P[NW_CUT] - P[NW_CUT + 3]; t1 /= np.linalg.norm(t1)        # outward (towards the old tip)
    q = LC[LOOP_NW]; tl = LT[LOOP_NW] * np.sign(LT[LOOP_NW] @ t1)
    con = hermite(p1, t1, q, tl)[1:]
    con = np.vstack([con, q + tl * 1.0])                                             # bury 1 m along the loop
    Pn = np.vstack([con[::-1], P[NW_CUT:]]); Nn = np.vstack([transport(np.vstack([P[NW_CUT], con]), N[NW_CUT])[1:][::-1], N[NW_CUT:]])
    nw = strap_member('nw_edge', Pn, Nn, True, False); nw['min_walk'] = len(con) * 0.5 / SAMP + 40
    dead = SJ.run_samples(dict(name='nw_dead', pts=P[:NW_CUT + 1].tolist(), nrm=N[:NW_CUT + 1].tolist()))['p']

    # vee: keep all pts, new tail from CR2 rising into the loop heading north
    P = np.array(E['vee']['pts']); N = np.array(E['vee']['nrm'])
    p0 = P[-1]; t0 = P[-1] - P[-4]; t0 /= np.linalg.norm(t0)
    q = LC[LOOP_VEE]; tl = LT[LOOP_VEE] * np.sign(LT[LOOP_VEE] @ (q - p0))
    con = hermite(p0, t0, q, tl)[1:]
    con = np.vstack([con, q + tl * 1.0])
    Pv = np.vstack([P, con]); Nv = np.vstack([N, transport(np.vstack([P[-1], con]), N[-1])[1:]])
    vee = strap_member('vee', Pv, Nv, True, True)
    # the vee run is long: only its top matters here; cut the member to its last 60 m
    keep = vee['u'] > vee['u'][-1] - 60
    for k in ('p', 't', 'n', 'b', 's', 'u'): vee[k] = vee[k][keep]
    vee['kd'] = cKDTree(vee['p']); vee['hw'] = vee['hw'][keep]
    vee['min_walk'] = (np.linalg.norm(con[-1] - p0) * 1.6) / SAMP + 40

    # upper_east_top: two buried ends meet at RW; split into its two halves
    U = SJ.RUNS['upper_east_top']; h = len(U['p']) // 2
    halves = []
    for nm, sl_, tip in (('uet_a', slice(0, h), 0), ('uet_b', slice(h, None), -1)):
        m = {k: U[k][sl_] for k in ('p', 't', 'n', 'b', 's', 'u')}; m['name'] = nm
        m['kd'] = cKDTree(m['p']); m['hw'] = np.full(len(m['p']), W / 2); m['tip'] = tip
        m['cap'] = 'start' if tip == 0 else 'end'
        halves.append(m)
    members = [loop, nw, vee] + halves
    # the patch must cover every loop ring the old nw_edge stretch lay along (dead points), else old faces z-fight it
    dkd = cKDTree(dead); dd, _ = dkd.query(loop['p'])
    near = np.where(dd < 4.0)[0]
    a0 = int(np.argmin(np.abs(loop['ring'] - (LOOP_VEE + 160) // 2)))
    if len(near):
        n_l = len(loop['p']); fw = ((near - a0) % n_l); bw = ((a0 - near) % n_l)
        loop['min_walk'] = int(max(fw[fw < n_l // 2].max(initial=0), bw[bw < n_l // 2].max(initial=0))) + 60
    anchors = {'loop': [int(np.argmin(np.abs(loop['ring'] - (LOOP_VEE + 160) // 2)))], 'nw_edge': [0], 'vee': [len(vee['p']) - 1],
               'uet_a': [0], 'uet_b': [len(halves[1]['p']) - 1]}
    return members, anchors, dead


def walk(m, a, step, others):
    last = len(m['p']) - 1; j = a; free = 0.0; n = 0
    while True:
        jn = (j + step) % (last + 1) if m.get('closed') else j + step
        if not m.get('closed') and not (0 < jn < last): return None
        j = jn; n += 1
        q = m['p'][j]
        gap = min(o['kd'].query(q)[0] - o['hw'].mean() for o in others) - m['hw'].mean()
        free = free + SAMP if gap > K + 0.35 else 0.0
        if free > 0.6 and n > m.get('min_walk', 60): return j
        if n > len(m['p']): return None


def region(members, anchors):
    arms, inside = [], {}
    for m in members:
        others = [o for o in members if o is not m]
        ins = np.zeros(len(m['p']), bool)
        for a in anchors[m['name']]:
            steps = (+1, -1) if m.get('closed') else ((+1,) if a < len(m['p']) // 2 else (-1,))
            for st in steps:
                j = walk(m, a, st, others)
                if j is None: continue
                arms.append(dict(run=m['name'], j=j, dirn=st, p=m['p'][j].copy(), t=m['t'][j] * st))
                if m.get('closed'):
                    nst = ((j - a) * st) % len(m['p'])
                    idx = (a + st * np.arange(nst + 1)) % len(m['p'])
                else:
                    lo, hi = sorted((a, j)); idx = np.arange(lo, hi + 1)
                ins[idx] = True
        inside[m['name']] = ins
    return arms, inside


def field(members, X, chunk=400000):
    out = np.empty(len(X), np.float32)
    for s in range(0, len(X), chunk):
        x = X[s:s + chunk]; F = None
        for m in members:
            v = member_sdf(m, x)
            F = v if F is None else SJ.smin(F, v, K)
        out[s:s + chunk] = F
    return out


def main(rings_path, out):
    rings = np.load(rings_path)
    members, anchors, dead = build(rings)
    arms, inside = region(members, anchors)
    print('arms', [(a['run'], int(a['j']), a['dirn']) for a in arms])
    pts = np.vstack([m['p'][inside[m['name']]] for m in members])
    lo = pts.min(0) - 2.4; hi = pts.max(0) + 2.4
    shape = np.ceil((hi - lo) / RES).astype(int) + 1
    print('grid', shape, shape.prod() / 1e6, 'M')
    vol = np.full(shape, 9.0, np.float32)
    kds = [m['kd'] for m in members]
    gx = [lo[i] + RES * np.arange(shape[i]) for i in range(3)]
    YZ = np.stack(np.meshgrid(gx[1], gx[2], indexing='ij'), -1).reshape(-1, 2)
    for ix, x in enumerate(gx[0]):
        X = np.c_[np.full(len(YZ), x), YZ]
        dc = np.min([kd.query(X, distance_upper_bound=3.4)[0] for kd in kds], 0)
        msk = np.isfinite(dc)
        if msk.any():
            v = np.full(len(X), 9.0, np.float32); v[msk] = field(members, X[msk])
            vol[ix] = v.reshape(shape[1], shape[2])
    verts, faces, normals, _ = measure.marching_cubes(vol, SJ.ISO, spacing=(RES,) * 3, allow_degenerate=False)
    verts += lo
    # classifier samples: every member's samples, inside / keep (+ OVERLAP past each arm), plus the dead tail
    P, L, Kp = [], [], []
    for m in members:
        ins = inside[m['name']].copy(); kp = ins.copy()
        ext = int(SJ.OVERLAP / SAMP)
        for a in arms:
            if a['run'] != m['name']: continue
            idx = (a['j'] + a['dirn'] * np.arange(ext + 1))
            idx = idx % len(m['p']) if m.get('closed') else idx[(idx >= 0) & (idx < len(m['p']))]
            kp[idx] = True
        P.append(m['p']); L.append(ins); Kp.append(kp)
    P.append(dead); L.append(np.ones(len(dead), bool)); Kp.append(np.zeros(len(dead), bool))
    # the rest of the suit near the crown is outside
    for nm, r in SJ.RUNS.items():
        if nm in ('nw_edge', 'vee', 'upper_east_top'): continue
        sel = r['p'][:, 2] > 185; P.append(r['p'][sel]); L.append(np.zeros(sel.sum(), bool)); Kp.append(np.zeros(sel.sum(), bool))
    J = dict(name='CROWN', J=members[0]['p'][anchors['loop'][0]], arms=arms, verts=verts, faces=faces, normals=-normals,
             runs=[m['name'] for m in members], shape=shape.tolist(),
             cls_p=np.vstack(P), cls_l=np.concatenate(L), cls_k=np.concatenate(Kp), delete_radius=60.0,
             join_objects=['crown_loop'],
             keep_p=np.vstack([r['p'] for r in SJ.RUNS.values()] + [members[0]['p']]), drop_above=199.0, drop_dist=2.2)
    np.save(out, {'CROWN': J}, allow_pickle=True)
    print('CROWN verts', len(verts), 'faces', len(faces), '->', out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'work', 'suit_crown.npy'))
