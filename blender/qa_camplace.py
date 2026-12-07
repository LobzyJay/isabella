"""T-017 step 2: one 7-dof similarity placing the libmv reconstruction into the model frame.

  python3 -I blender/qa_camplace.py <track_solve.json> <out_dir>

Anchors (model-independent apart from the stated conventions):
  * ground: the plane fitted (RANSAC) to bundles in the lower part of the frame -> z = 0
  * scale : floor-to-floor 3.5 m. Tower bundles' heights above the ground are folded
            modulo a trial pitch; the pitch that best stacks them is one floor
  * plan  : the tower bundles' plan centroid -> (0, 0); their principal (long) axis -> y,
            sign chosen so the first frame's camera sits on +y (north view at t = 0 s)
Writes <out_dir>/cameras_model.json: per-frame camera-to-world 4x4 in model metres,
the lens, and the reconstruction-space error.
"""
import json, sys, math
import numpy as np

S = json.load(open(sys.argv[1])); OUT = sys.argv[2]
B = {k: v for k, v in S['bundles'].items()}
names = list(B); X = np.array([B[k]['xyz'] for k in names])
cams = {int(k): np.array(v) for k, v in S['cameras'].items()}
f0 = min(cams); C0 = cams[f0]
# image position (normalised 0..1, y up as in Blender markers) of each bundle in its first observed frame
v_img = np.array([min(B[k]['obs'].items(), key=lambda kv: int(kv[0]))[1][1] for k in names])

# camera 'up' in frame 1 is a first guess for world up (Blender camera matrix: column 1 = up)
up0 = C0[:3, 1] / np.linalg.norm(C0[:3, 1])
# ground candidates: bundles low in the image (board and pedestal top)
low = X[v_img < 0.30]
rng = np.random.default_rng(0); best = (0, None)
span = np.ptp(X, 0).max()
for _ in range(3000):
    if len(low) < 3: break
    p = low[rng.choice(len(low), 3, replace=False)]; n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.linalg.norm(n) < 1e-9: continue
    n /= np.linalg.norm(n)
    if abs(n @ up0) < 0.85: continue
    d = np.abs((low - p[0]) @ n); inl = d < 0.004 * span
    if inl.sum() > best[0]: best = (inl.sum(), (n if n @ up0 > 0 else -n, p[0], inl))
n, p0, inl = best[1]
# refine plane on inliers
G = low[inl]; c = G.mean(0); _, _, vt = np.linalg.svd(G - c); n = vt[2] * np.sign(vt[2] @ up0)
h = (X - c) @ n                                       # height above ground, reconstruction units
tower = (h > 0.15 * h.max())
# pitch: fold heights of tower bundles; the period with the strongest phase concentration
ht = h[tower]
cands = np.linspace(h.max() / 120, h.max() / 25, 2000)
R = np.array([abs(np.exp(2j * np.pi * ht / P).mean()) for P in cands])
pitch = float(cands[R.argmax()]); scale = 3.5 / pitch
# plan frame
e1 = np.cross(n, [1, 0, 0]) if abs(n[0]) < 0.9 else np.cross(n, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
P2 = np.stack([(X[tower] - c) @ e1, (X[tower] - c) @ e2], 1); cen = P2.mean(0)
_, _, vt2 = np.linalg.svd(P2 - cen); ax = vt2[0]                # long axis in (e1, e2)
yw = ax[0] * e1 + ax[1] * e2; xw = np.cross(yw, n)
cpos = C0[:3, 3]
if (cpos - c) @ yw < 0: yw, xw = -yw, -xw
Rw = np.stack([xw, yw, n])                                       # rows: model x, y, z in recon coords
o = c + cen[0] * e1 + cen[1] * e2
def to_model(p): return scale * (Rw @ (p - o))
out = dict(scale_m_per_unit=scale, pitch_units=pitch, pitch_concentration=float(R.max()), ground_inliers=int(inl.sum()),
           lens_mm_36=S['focal_mm_36'], solve_error_px_fullres=S['solve_error_px_fullres'], cameras={})
for fr, M in cams.items():
    Mm = np.eye(4); Mm[:3, :3] = Rw @ M[:3, :3]; Mm[:3, 3] = to_model(M[:3, 3])
    out['cameras'][fr] = Mm.tolist()
out['tower_height_m'] = float(scale * h.max())
json.dump(out, open(f'{OUT}/cameras_model.json', 'w'), indent=1)
print('PLACE scale', round(scale, 3), 'pitch conc', round(float(R.max()), 3), 'ground inliers', int(inl.sum()), 'max height m', round(out['tower_height_m'], 1))
for fr in (1, 60, 150, 285):
    if fr in out['cameras']: print('CAM', fr, [round(v, 1) for v in np.array(out['cameras'][fr])[:3, 3]])
