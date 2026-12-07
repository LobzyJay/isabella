import json, numpy as np
S = json.load(open('ref/silhouettes.json')); V = S['views']; cx = S['cx0']
NZ = 48
# body extent: from top to the row where podium starts (width jumps near the bottom); use common crop
def profile(v):
    rows = v['rows']; top = v['top']; bot = 330            # stop above podium/crop
    zs = np.linspace(0, 1, NZ)                              # 0 = bottom of body, 1 = top
    Ls, Rs, Bs = [], [], []
    for z in zs:
        y = int(round(bot - z*(bot - top))); r = None
        for dy in range(4):
            r = rows[min(y+dy, len(rows)-1)] or rows[max(y-dy, 0)]
            if r: break
        Ls.append(r[0] if r else np.nan); Rs.append(r[1] if r else np.nan); Bs.append(r[2] if r and r[2] else np.nan)
    return np.array(Ls), np.array(Rs), np.array(Bs)
P = [profile(v) for v in V]
L = np.array([p[0] for p in P]); R = np.array([p[1] for p in P]); B = np.array([p[2] for p in P])
W = R - L
# solve step angle: projected width has period 180 -> fit low-order Fourier in 2a
def resid(step, sign):
    a = sign*np.radians(step)*np.arange(8)
    X = np.stack([np.ones(8), np.cos(2*a), np.sin(2*a), np.cos(4*a), np.sin(4*a)], 1)
    err = 0
    for zi in range(NZ):
        y = W[:, zi]; ok = ~np.isnan(y)
        if ok.sum() < 6: continue
        c, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None); err += ((X[ok]@c - y[ok])**2).mean()
    return err
steps = np.arange(15, 90, 0.5)
errs = [resid(s, 1) for s in steps]; best = steps[int(np.argmin(errs))]
print('STEP', best, 'err', min(errs), 'err@45', resid(45, 1))
# support function samples: right edge -> h(a), left edge -> h(a+pi); fit Fourier (4 harmonics) per z
def table(sign):
    a = sign*np.radians(best)*np.arange(8)
    phis = np.concatenate([a, a+np.pi]); NT = 72; th = np.linspace(0, 2*np.pi, NT, endpoint=False)
    X = lambda p: np.stack([np.ones_like(p)] + [f(k*p) for k in (1,2,3) for f in (np.cos, np.sin)], 1)
    tab = []
    for zi in range(NZ):
        hs = np.concatenate([R[:, zi]-cx, cx-L[:, zi]]); ok = ~np.isnan(hs)
        c, *_ = np.linalg.lstsq(X(phis[ok]), hs[ok], rcond=None); tab.append((X(th)@c).tolist())
    # glass angle: blue centroid offset s=(bx-cx)/h ; visible front point theta = a - acos(s) (camera on -y side)
    gl = []
    for i in range(8):
        hz = (R[i]-L[i])/2; s = np.clip((B[i]-cx)/hz, -1, 1); s = s[~np.isnan(s)]
        if len(s) > 5: gl.append((a[i] - np.arccos(np.median(s))) % (2*np.pi))
    return tab, gl
for sign in (1, -1):
    tab, gl = table(sign)
    v = np.abs(np.mean(np.exp(1j*np.array(gl))))   # circular concentration of glass angles
    print('SIGN', sign, 'glass angles deg', [round(np.degrees(g)) for g in gl], 'concentration', round(v, 3))
json.dump({'step': float(best), 'NZ': NZ, 'heightpx': float(np.mean([330 - v['top'] for v in V])), 'R': R.tolist(), 'L': L.tolist(), 'cx': cx}, open('ref/solve_raw.json', 'w'))

tab, _ = table(-1)
hp = float(np.mean([330 - v['top'] for v in V]))
json.dump({'NZ': NZ, 'NT': 72, 'r_over_h': (np.array(tab)/hp).tolist()}, open('ref/plan_table.json', 'w'))
t = np.array(tab)/hp
print('TABLE r/h min', t.min().round(3), 'max', t.max().round(3), 'mid-height radii (deg 0,90,180,270):', t[NZ//2][[0,18,36,54]].round(3))
