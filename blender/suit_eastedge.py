"""East roof edge: upper_east_top hugs the roof band along the east edge, then dives.

The strap used to start its dive at the NE corner (y ~ +12), so from above it read as a free end.
New path: hold ~z 199.3 along x ~18.9 down to y ~ +1, then bend into the dive and rejoin the
original run lower down. Output is a stitch dict for suit_joins_stitch.py.

    python3 -I blender/suit_eastedge.py blender/work/suit_eastedge.npy
"""
import os, sys
import numpy as np
from scipy.spatial import cKDTree
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import suit_joins as SJ

I_LO = int(os.environ.get('EE_LO', '262'))      # rejoin the original run here (lower end of the dive)
I_HI = int(os.environ.get('EE_HI', '334'))      # leave the original run here (NE corner)
HOLD_Z = float(os.environ.get('EE_Z', '198.4'))  # band centre height along the edge
HOLD_X = float(os.environ.get('EE_X', '18.9'))
DIVE_Y = float(os.environ.get('EE_Y', '1.0'))    # where the hold ends and the dive starts
MARGIN = 22                                      # original points kept past each join (cover the overlap)
RES = 0.045


def hermite(p0, t0, p1, t1, step=0.25):
    L = np.linalg.norm(p1 - p0); h = 0.55 * L
    s = np.linspace(0, 1, max(8, int(L / step)))[:, None]
    h00, h10, h01, h11 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2, s**3 - s**2
    return h00 * p0 + h10 * h * t0 + h01 * p1 + h11 * h * t1


def unit(v): return v / np.linalg.norm(v)


def build():
    E = {e['name']: e for e in SJ.G['edges']}
    P = np.array(E['upper_east_top']['pts']); N = np.array(E['upper_east_top']['nrm'])
    # run order goes up the dive towards the corner (index rises with y); build the new span low -> high
    pl, ph = P[I_LO], P[I_HI]
    tl = unit(P[I_LO + 2] - P[I_LO - 2]); th = unit(P[I_HI + 2] - P[I_HI - 2])
    A = np.array([HOLD_X, DIVE_Y, HOLD_Z - 0.4])           # end of the dive bend (low end of the hold)
    B = np.array([HOLD_X + 0.05, 7.0, HOLD_Z])             # mid hold
    s1 = hermite(pl, tl, A, unit(np.array([0, 0.55, 0.30])))
    s2 = hermite(A, unit(np.array([0, 0.55, 0.30])), B, np.array([0, 1.0, 0.03]))
    s3 = hermite(B, np.array([0, 1.0, 0.03]), ph, th)
    new = np.vstack([s1, s2[1:], s3[1:-1]])
    # the dive hugs the facade exactly as the old strap did: x follows the original x(y)
    o = np.argsort(P[I_LO:I_HI + 1, 1]); oy, ox = P[I_LO:I_HI + 1, 1][o], P[I_LO:I_HI + 1, 0][o]
    lowp = new[:, 1] < DIVE_Y; new[lowp, 0] = np.maximum(new[lowp, 0], np.interp(new[lowp, 1], oy, ox))
    new[lowp, 0] = np.interp(new[lowp, 1], oy, ox)
    # band normals: lerp the original normals at the two ends by arc length, keep them facing out (+x-ish)
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(new, axis=0), axis=1))]; f = (sl / sl[-1])[:, None]
    Nn = unit_rows(N[I_LO] * (1 - f) + N[I_HI] * f)
    pts = np.vstack([P[I_LO - MARGIN:I_LO], new, P[I_HI:I_HI + MARGIN]])
    nrm = np.vstack([N[I_LO - MARGIN:I_LO], Nn, N[I_HI:I_HI + MARGIN]])
    m = SJ.run_samples(dict(name='upper_east_top', pts=pts.tolist(), nrm=nrm.tolist()))
    # region = the new span (between the two joins)
    j_lo = int(m['kd'].query(pl)[1]); j_hi = int(m['kd'].query(ph)[1])
    dead = SJ.run_samples(dict(name='old', pts=P[I_LO:I_HI + 1].tolist(), nrm=N[I_LO:I_HI + 1].tolist()))['p']
    return m, j_lo, j_hi, dead


def unit_rows(A): return A / np.linalg.norm(A, axis=1)[:, None]


def main(out):
    m, j_lo, j_hi, dead = build()
    ins = np.zeros(len(m['p']), bool); ins[j_lo:j_hi + 1] = True
    arms = [dict(run='upper_east_top', j=j_lo, dirn=-1, p=m['p'][j_lo].copy(), t=-m['t'][j_lo]),
            dict(run='upper_east_top', j=j_hi, dirn=1, p=m['p'][j_hi].copy(), t=m['t'][j_hi])]
    pts = np.vstack([m['p'][ins], dead])
    lo = pts.min(0) - 2.0; hi = pts.max(0) + 2.0
    shape = np.ceil((hi - lo) / RES).astype(int) + 1
    print('grid', shape, shape.prod() / 1e6, 'M')
    gx = [lo[i] + RES * np.arange(shape[i]) for i in range(3)]
    vol = np.full(shape, 9.0, np.float32)
    YZ = np.stack(np.meshgrid(gx[1], gx[2], indexing='ij'), -1).reshape(-1, 2)
    for ix, x in enumerate(gx[0]):
        X = np.c_[np.full(len(YZ), x), YZ]
        d = m['kd'].query(X, distance_upper_bound=2.0)[0]; msk = np.isfinite(d)
        if msk.any():
            v = np.full(len(X), 9.0, np.float32); v[msk] = SJ.run_sdf(m, X[msk]); vol[ix] = v.reshape(shape[1], shape[2])
    verts, faces, normals, _ = measure.marching_cubes(vol, SJ.ISO, spacing=(RES,) * 3, allow_degenerate=False)
    verts += lo
    ext = int(SJ.OVERLAP / SAMP())
    kp = ins.copy(); kp[max(0, j_lo - ext):j_lo] = True; kp[j_hi:j_hi + ext + 1] = True
    P, L, K = [m['p'], dead], [ins, np.ones(len(dead), bool)], [kp, np.ones(len(dead), bool)]
    # the rest of upper_east_top and every other run nearby are outside
    U = SJ.RUNS['upper_east_top']; far = np.min(np.linalg.norm(U['p'][:, None] - np.vstack([dead, m['p'][ins]])[None, ::25], axis=2), 1) > 1.2
    P.append(U['p'][far]); L.append(np.zeros(far.sum(), bool)); K.append(np.zeros(far.sum(), bool))
    for nm, r in SJ.RUNS.items():
        if nm == 'upper_east_top': continue
        sel = (r['p'][:, 2] > 160) & (r['p'][:, 0] > 8); P.append(r['p'][sel]); L.append(np.zeros(sel.sum(), bool)); K.append(np.zeros(sel.sum(), bool))
    J = dict(name='EAST', J=m['p'][(j_lo + j_hi) // 2], arms=arms, verts=verts, faces=faces, normals=-normals,
             runs=['upper_east_top'], shape=shape.tolist(), cls_p=np.vstack(P), cls_l=np.concatenate(L),
             cls_k=np.concatenate(K), delete_radius=30.0)
    np.save(out, {'EAST': J}, allow_pickle=True)
    print('EAST verts', len(verts), 'faces', len(faces), 'span', j_lo, j_hi, '->', out)


def SAMP(): return SJ.SAMP


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work', 'suit_eastedge.npy'))
