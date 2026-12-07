"""Cast fillets at the bronze suit's Y-joins (step 1 of 2: build the patches, plain python).

  python3 -I blender/suit_joins.py [out.npz]

The suit runs (suit_graph.json) are rebuilt exactly as build_tower.py sweeps them (decimated sections,
0.8 m buried branch tips, SUIT_TAPER), but as analytic signed-distance fields of the rounded 1.5 x 0.6 m
section. At each junction the runs are blended with a polynomial smooth-min (radius JOIN_K), which is what a
casting does: the fork swells into one fillet instead of two bands meeting at a crease. Only the region
where the blend changes the surface is meshed (marching cubes); it ends at a cut plane across every arm,
and blender/suit_joins_stitch.py swaps it into ribbon_suit at those planes. Everywhere else the original
clean swept bands are kept.
"""
import sys, os, json, math
import numpy as np
from scipy.spatial import cKDTree
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, 'suit_graph.json')))
W, D, R = G['section']['w'], G['section']['d'], G['section']['r']
TAPER0, TAPER_L = 0.9, 5.0          # build_tower.py SUIT_TAPER
JOIN_K = float(os.environ.get('JOIN_K', '1.6'))   # fillet blend radius (m)
RES = float(os.environ.get('JOIN_RES', '0.045'))  # voxel (m)
ZMAX = 199.0                        # joins above this belong to the crown (touch-up crown, not rebuilt here)
SAMP = 0.04                         # centreline resampling (m)
ISO = 0.010                         # patch sits 1 cm inside the band: the swept band wins wherever they overlap
OVERLAP = 0.5                       # patch runs this far past each cut, under the band, so no seam is ever open


def decimate(P, N):
    keep = [0]; acc = 0.0
    for i in range(1, len(P) - 1):
        a = np.linalg.norm(P[i] - P[keep[-1]])
        t0 = P[i] - P[i - 1]; t0 /= np.linalg.norm(t0); t1 = P[i + 1] - P[i]; t1 /= np.linalg.norm(t1)
        ang = lambda u, v: math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12)))))
        acc += ang(t0, t1) + ang(N[i], N[i - 1])
        if a >= 2.5 or acc >= 2.5: keep.append(i); acc = 0.0
    keep.append(len(P) - 1)
    return P[keep], N[keep]


def run_samples(e):
    """Dense samples of one swept run: position, tangent, band normal (depth axis), width axis, scale, arc length."""
    P = np.array(e['pts'], float); N = np.array(e['nrm'], float)
    if e.get('taper_a'):
        t0 = P[1] - P[0]; t0 /= np.linalg.norm(t0); P = np.vstack([P[0] - t0 * 0.8, P]); N = np.vstack([N[0], N])
    if e.get('taper_b'):
        t1 = P[-1] - P[-2]; t1 /= np.linalg.norm(t1); P = np.vstack([P, P[-1] + t1 * 0.8]); N = np.vstack([N, N[-1]])
    P, N = decimate(P, N)
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    # section frames exactly as _sweep: T from neighbours, N orthogonalised, B = T x N
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]; T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
    T /= np.linalg.norm(T, axis=1)[:, None]
    Nn = N - T * np.sum(N * T, 1)[:, None]; Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    B = np.cross(T, Nn); B /= np.linalg.norm(B, axis=1)[:, None]
    s = np.ones(len(P))
    if e.get('taper_a'): s = np.minimum(s, TAPER0 + (1 - TAPER0) * np.minimum(1.0, sl / TAPER_L))
    if e.get('taper_b'): s = np.minimum(s, TAPER0 + (1 - TAPER0) * np.minimum(1.0, (sl[-1] - sl) / TAPER_L))
    # buried branch tips fade into the parent (field only: the cut planes sit beyond this ramp, so the bands match)
    TIP_FADE, TIP_S = 3.0, 0.35
    ss = lambda x: x * x * (3 - 2 * x)
    if e.get('taper_a'): s = s * (TIP_S + (1 - TIP_S) * ss(np.clip(sl / TIP_FADE, 0, 1)))
    if e.get('taper_b'): s = s * (TIP_S + (1 - TIP_S) * ss(np.clip((sl[-1] - sl) / TIP_FADE, 0, 1)))
    # the swept mesh interpolates linearly between sections: sample the same way
    u = np.arange(0, sl[-1], SAMP); u = np.r_[u, sl[-1]]
    i = np.clip(np.searchsorted(sl, u, side='right') - 1, 0, len(sl) - 2)
    f = ((u - sl[i]) / np.maximum(sl[i + 1] - sl[i], 1e-9))[:, None]
    lerp = lambda A: A[i] * (1 - f) + A[i + 1] * f
    p = lerp(P); n = lerp(Nn); b = lerp(B); sc = lerp(s[:, None])[:, 0]
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    n = n - t * np.sum(n * t, 1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]
    b = np.cross(t, n)
    return dict(name=e['name'], p=p, t=t, n=n, b=b, s=sc, u=u, kd=cKDTree(p))


def run_sdf(r, X):
    """Signed distance of points X to one run's band (rounded-rectangle section, flat end caps)."""
    _, j = r['kd'].query(X)
    d = X - r['p'][j]
    x = np.abs(np.sum(d * r['b'][j], 1)); y = np.abs(np.sum(d * r['n'][j], 1)); z = np.sum(d * r['t'][j], 1)
    s = r['s'][j]; hw, hd, rr = W / 2 * s, D / 2 * s, R * s
    qx = x - (hw - rr); qy = y - (hd - rr)
    sd2 = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr
    # end caps: past the first / last sample the band stops
    zo = np.where(j == 0, np.maximum(-z, 0), np.where(j == len(r['p']) - 1, np.maximum(z, 0), 0.0))
    return np.where(zo > 0, np.hypot(np.maximum(sd2, 0), zo) + np.minimum(np.maximum(sd2, zo), 0), sd2)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


RUNS = {e['name']: run_samples(e) for e in G['edges']}


def junction(name, node):
    J = np.array(node['p'])
    near = [r for r in RUNS.values() if r['kd'].query(J)[0] < 3.0]
    if len(near) < 2: return None
    # arms: from the sample nearest J, walk each direction until the blend can no longer act there
    arms = []
    for r in near:
        j0 = r['kd'].query(J)[1]
        for step in (+1, -1):
            j = j0; last = len(r['p']) - 1
            if (step > 0 and j0 >= last - 2) or (step < 0 and j0 <= 2): continue
            free = 0.0
            while 0 < j < last:
                q = r['p'][j]
                gap = min(o['kd'].query(q)[0] for o in near if o is not r) - W * 0.5 - W * 0.5
                free = free + SAMP if gap > JOIN_K + 0.35 else 0.0
                if free > 0.6 and np.linalg.norm(q - J) > 2.5: break
                j += step
            if 0 < j < last:
                arms.append(dict(run=r['name'], j=j, dirn=step, p=r['p'][j].copy(), t=r['t'][j] * step))
    # grid box over every arm's span
    pts = [J]
    for a in arms:
        r = RUNS[a['run']]; j0 = r['kd'].query(J)[1]
        lo, hi = sorted((j0, a['j'])); pts.append(r['p'][lo:hi + 1])
    pts = np.vstack(pts)
    lo = pts.min(0) - (W + 0.6); hi = pts.max(0) + (W + 0.6)
    shape = np.ceil((hi - lo) / RES).astype(int) + 1
    gx = [lo[i] + RES * np.arange(shape[i]) for i in range(3)]
    X = np.stack(np.meshgrid(*gx, indexing='ij'), -1).reshape(-1, 3)
    # narrow band: only points near a centreline get exact distances
    band = np.full(len(X), 9.0)
    dc = np.min([r['kd'].query(X, distance_upper_bound=W + 1.2)[0] for r in near], 0)
    m = np.isfinite(dc)
    F = None
    for r in near:
        v = run_sdf(r, X[m])
        F = v if F is None else smin(F, v, JOIN_K)
    band[m] = F
    vol = band.reshape(shape)
    verts, faces, normals, _ = measure.marching_cubes(vol, ISO, spacing=(RES, RES, RES), allow_degenerate=False)
    verts += lo
    return dict(name=name, J=J, arms=arms, verts=verts, faces=faces, normals=-normals,
                runs=[r['name'] for r in near], shape=shape.tolist())


def classifier_samples(jn):
    """Centreline samples near the junction, labelled inside (between J and each arm's cut) or outside."""
    pts, lab, labk = [], [], []
    Jp = jn['J']
    for name, r in RUNS.items():
        inside = np.zeros(len(r['p']), bool); keep = np.zeros(len(r['p']), bool)
        if name in jn['runs']:
            j0 = int(r['kd'].query(Jp)[1])
            arms = [a for a in jn['arms'] if a['run'] == name]
            for a in arms:
                lo, hi = sorted((j0, a['j'])); inside[lo:hi + 1] = True
                ext = int(OVERLAP / SAMP); lo2, hi2 = (lo - ext, hi) if a['dirn'] < 0 else (lo, hi + ext)
                keep[max(0, lo2):hi2 + 1] = True
            dirs = {a['dirn'] for a in arms}
            nb = int(2.4 / SAMP)              # a direction with no arm is a buried branch tip: all inside
            if +1 not in dirs: inside[j0:j0 + nb + 1] = True
            if -1 not in dirs: inside[max(0, j0 - nb):j0 + 1] = True
            keep |= inside
        sel = np.where(np.linalg.norm(r['p'] - Jp, axis=1) < 40)[0]
        pts.append(r['p'][sel]); lab.append(inside[sel]); labk.append(keep[sel])
    return np.vstack(pts), np.concatenate(lab), np.concatenate(labk)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work', 'suit_joins.npz')
    res = {}
    for k, n in G['nodes'].items():
        if n['kind'] != 'junction' or n['p'][2] > ZMAX: continue
        J = junction(k, n)
        if J is None: print('skip', k); continue
        print('JOIN %-7s runs %s arms %d grid %s verts %d faces %d' % (k, J['runs'], len(J['arms']), J['shape'], len(J['verts']), len(J['faces'])))
        J['cls_p'], J['cls_l'], J['cls_k'] = classifier_samples(J)
        res[k] = J
    np.save(out.replace('.npz', '.npy'), res, allow_pickle=True)
    print('saved', out.replace('.npz', '.npy'))
