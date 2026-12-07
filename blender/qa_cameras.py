"""Overlay QA for the Isabella tower (owned by the overlay-qa agent; read-only on the .blend).

  Blender -b <out>/isabella_massing.blend --python blender/qa_cameras.py -- <qa_dir> [nobeauty]

For every reference frame it sets a matched camera, renders a beauty pass, a flat
silhouette pass (Workbench, alpha) and a bronze-only ribbon pass, then writes to <qa_dir>:
  <frame>_ref.png  <frame>_render.png  <frame>_overlay.png (50 % blend)
  <frame>_edges.png (red = reference edges, cyan = render edges, white = both)
  <frame>_mask.png  (red = ref silhouette only, green = model only, yellow = both;
                     white = ref ribbon, blue = model ribbon)
  scores.json       per frame: silhouette IoU, mean known-point error (solved frames),
                    ribbon offset (symmetric chamfer, ref px), edge offsets per height band.

Cameras
  * Round 2: every video camera (t000..t095, and t010/t050/t090 for the base crops) is
    solved directly (Levenberg-Marquardt, soft camera-height prior) from traced
    silhouette-tangent points (scratchpad/qa/cm/seeds.json plus the round-1 corner traces
    for t000/t095). The round-1 IoU search along an interpolated orbit is only a fallback.
  * The burnt-in title, rule and seal (t000-t040, base1) are blanked in both masks, and
    reference rows that bleed into the wall (> 1.25x the running median width) are
    replaced by the nearest clean row.
  * base1/base5/base9: crops of the t=1/5/9 s frames (offset found by normalised
    cross-correlation, see CROPS); camera = the solved camera for that time (t010/t050/t090), rendered
    full-frame and cropped exactly like the reference.
  * elev: brochure p.6 line elevation. Orthographic, from -x (west) and +x (east); the
    reference silhouette is fitted to the model bounding box, so the IoU scores shape,
    and the width/height ratio is reported separately.
  * facade_*: Facade design PDF renders. AI renders are not perspective-consistent, so
    these are azimuth-matched only (camera on an orbit at the azimuth in FACADE) and
    used for side-by-side reading of faces the model never shows. Not scored.
"""
import bpy, sys, os, json, math, subprocess
import numpy as np
from mathutils import Vector, Matrix
_dumps = json.dumps
json.dumps = lambda o, **k: _dumps(o, default=float, **k)
_dump = json.dump
json.dump = lambda o, f, **k: _dump(o, f, default=float, **k)

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0]); os.makedirs(OUT, exist_ok=True)
BEAUTY = 'nobeauty' not in ARGS
VIDEO = '/Users/lobzy/Downloads/Isabella achitecture model.MP4'
SCR = '/private/tmp/claude-501/s/711509588568/scratchpad'
REF = os.environ.get('QA_REF', SCR + '/qa/ref')
ELEV = SCR + '/ref/elev.png'
FACADE_DIR = SCR + '/qa/facade'
W, H, S = 2160, 3840, 0.5          # video frame size, render scale for video frames
SKYF = 28

# traced points: (object, direction, ref pixel at full res)
SOLVED = {
    't095': dict(t=9.5, init=((-430, -30, 60), (0, 0, 110), 72),
        pts=[('slab_49', (0, 1, .02), (794, 616)), ('slab_49', (0, -1, .02), (1390, 620)),
             ('slab_01', (0, 1, 0), (774, 2420)), ('slab_01', (0, -1, 0), (1390, 2420)),
             (f'slab_{SKYF-2:02d}', (0, 1, .02), (746, 1450)),
             ('podium_roof', (0, 1, .02), (580, 2520)), ('podium_roof', (0, -1, .02), (1464, 2510))]),
    't000': dict(t=0.0, init=((-170, 400, 60), (0, 0, 110), 72), zprior=(60, 15),
        pts=[('slab_49', (1, 0, .02), (890, 480)), ('slab_49', (-1, 0, .02), (1336, 500)),
             ('slab_01', (1, 0, 0), (880, 2290)), ('slab_01', (-1, 0, 0), (1324, 2300)),
             (f'slab_{SKYF-2:02d}', (1, 0, .02), (856, 1316)),
             ('podium_roof', (1, 0, .02), (780, 2435))]),
}
# Round 2 (T-014): every video camera is solved directly from traced silhouette-tangent
# points (seeds.json; 'L'/'R' = the object vertex that is extreme in image u under the
# current camera, re-picked every iteration). The round-1 terrace point (slab_26) is dropped
# from the solve: the modeller rebuilt the terrace, so it is a thing to measure, not an anchor.
# t000/t095 keep the round-1 hand-traced corner points (now as tangent points) plus the seeds.
_SEEDF = SCR + '/qa/cm/seeds.json'
_SEEDS = json.load(open(_SEEDF)) if os.path.exists(_SEEDF) else {}
_FEAT = {'RL': 'slab_49', 'BL': 'slab_01', 'BR': 'slab_01', 'PL': 'podium_roof', 'SL': 'podium_slab_0'}
def _seed_pts(key):
    return [(_FEAT[k], v[2], (v[0], v[1])) for k, v in _SEEDS.get(key, {}).items() if k in _FEAT]
def _init(t):
    a = math.radians(90 + 77 * t / 9.5)
    return ((450 * math.cos(a), 450 * math.sin(a), 45), (0, 0, 110), 85)
SOLVED = {
    't000': dict(t=0.0, init=_init(0), zprior=(45, 20), pts=[
        ('slab_49', 'L', (890, 480)), ('slab_49', 'R', (1336, 500)), ('slab_01', 'L', (880, 2290)),
        ('slab_01', 'R', (1324, 2300)), ('podium_roof', 'L', (780, 2435)), ('podium_slab_0', 'L', (733, 2655))]),
    't095': dict(t=9.5, init=_init(9.5), zprior=(45, 20), pts=[
        ('slab_49', 'L', (794, 616)), ('slab_49', 'R', (1390, 620)), ('slab_01', 'L', (774, 2420)),
        ('slab_01', 'R', (1390, 2420)), ('podium_roof', 'L', (580, 2520)), ('podium_roof', 'R', (1464, 2510)),
        ('podium_slab_0', 'L', (556, 2760))]),
}
for _t, _k in ((2.0, 't2'), (4.0, 't4'), (6.0, 't6'), (8.0, 't8'), (1.0, 't1'), (5.0, 't5'), (9.0, 't9')):
    if _k in _SEEDS:
        SOLVED[f't{int(_t*10):03d}'] = dict(t=_t, init=_init(_t), zprior=(45, 20), pts=_seed_pts(_k))
VIDEO_T = [0.0, 2.0, 4.0, 6.0, 8.0, 9.5]
# Screen overlays burnt into the video (T-014): the gold 'Isabella' title + rule and the wax
# seal, frames 0-4.x s. Full-res rects (x0, y0, x1, y1); both masks are blanked there.
TITLE_RECTS = [(110, 2378, 1680, 2412), (100, 2400, 720, 2660), (1250, 2390, 1530, 2670)]
EXCL = {'t000': TITLE_RECTS, 't020': TITLE_RECTS, 't040': TITLE_RECTS, 'base1': TITLE_RECTS}
# traced reference points for the base crops (seeds.json, full-res): PL podium roof leftmost,
# SL first podium band leftmost, BL/BR tower base left/right
CM_SEEDS = SCR + '/qa/cm/seeds.json'
BASE_SEED = {'base1': 't1', 'base5': 't5', 'base9': 't9'}
def excl_mask(name, shape, scale=1.0, off=(0, 0)):
    m = np.zeros(shape[:2], bool)
    for x0, y0, x1, y1 in EXCL.get(name, []):
        X0, Y0 = int((x0 - off[0]) * scale), int((y0 - off[1]) * scale)
        X1, Y1 = int((x1 - off[0]) * scale), int((y1 - off[1]) * scale)
        m[max(0, Y0):max(0, Y1), max(0, X0):max(0, X1)] = True
    return m
# base crops: (video time, x, y, w, h) in full-res frame pixels; crop is scaled to 1500x850
CROPS = json.load(open(os.path.join(REF, 'crops.json'))) if os.path.exists(os.path.join(REF, 'crops.json')) else {}
# facade page -> (azimuth deg, camera elevation deg); azimuth 0 = from +x (east), 90 = from +y (north)
FACADE = {'f01': (330, 8), 'f02': (0, 5), 'f03': (120, 8), 'f04': (135, 8), 'f05': (90, 5), 'f06': (35, 40), 'f08': (60, 0)}

sc = bpy.context.scene
gnd = bpy.data.objects.get('ground')

# ---------------------------------------------------------------- camera maths
def model_pt(name, d):
    ob = bpy.data.objects[name]; M = ob.matrix_world; d = Vector(d)
    return max((M @ v.co for v in ob.data.vertices), key=lambda p: p.dot(d))

def basis(yaw, pitch, roll):
    d = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, d)
    c, s = math.cos(roll), math.sin(roll)
    return d, c * r + s * u, -s * r + c * u

def project(p, P):
    C, (yaw, pitch, roll, f) = p[:3], p[3:]
    d, r, u = basis(yaw, pitch, roll); v = P - C; z = v @ d
    return np.stack([W / 2 + f * (v @ r) / z, H / 2 - f * (v @ u) / z], 1)

VCACHE = {}
def verts(name):
    if name not in VCACHE:
        ob = bpy.data.objects[name]; M = ob.matrix_world
        VCACHE[name] = np.array([list(M @ v.co) for v in ob.data.vertices])
    return VCACHE[name]

def tangent_P(p, pts):
    out = []
    for o, d, _ in pts:
        if isinstance(d, str):
            uv = project(p, verts(o)); i = uv[:, 0].argmin() if d == 'L' else uv[:, 0].argmax(); out.append(verts(o)[i])
        else: out.append(np.array(list(model_pt(o, d))))
    return np.array(out)

def solve(P, uv, init, zprior=None, pts=None):
    loc, tgt, lens = init
    loc = np.array(loc, float); dv = np.array(tgt, float) - loc
    p = np.r_[loc, math.atan2(dv[1], dv[0]), math.atan2(dv[2], math.hypot(dv[0], dv[1])), 0.0, lens / 36 * W]
    f0, lam = p[6], 1e-2
    # zprior (z, sigma_m): soft camera-height prior. Without it t000 collapses to a camera
    # below ground (z = -7 m) because height and pitch trade off on a near-frontal view.
    zp = (lambda p: [(p[2] - zprior[0]) / zprior[1] * 10]) if zprior else (lambda p: [])
    PP = (lambda p: tangent_P(p, pts)) if pts is not None else (lambda p: P)
    res = lambda p: np.r_[(project(p, PP(p)) - uv).ravel(), 60 * math.log(p[6] / f0), zp(p)]
    e = res(p)
    for _ in range(400):
        J = np.zeros((e.size, p.size))
        for k in range(p.size):
            h = 1e-4 * max(1, abs(p[k])); q = p.copy(); q[k] += h; J[:, k] = (res(q) - e) / h
        A = J.T @ J; step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -(J.T @ e))
        q = p + step; e2 = res(q)
        if e2 @ e2 < e @ e: p, e, lam = q, e2, lam * 0.5
        else: lam *= 4
        if lam > 1e8: break
    return p

def to_cyl(p):
    x, y, z = p[:3]
    return np.array([math.atan2(y, x), math.hypot(x, y), z, p[3] - math.atan2(y, x), p[4], p[5], math.log(p[6])])

def from_cyl(c):
    a, r, z, dyaw, pitch, roll, lf = c
    return np.array([r * math.cos(a), r * math.sin(a), z, a + dyaw, pitch, roll, math.exp(lf)])

def interp(c0, c1, s):
    c = c0 + (c1 - c0) * s
    da = (c1[0] - c0[0] + math.pi) % (2 * math.pi) - math.pi; c[0] = c0[0] + da * s
    return from_cyl(c)

def set_cam(p, w, h, ortho=None):
    cam = bpy.data.objects.get('QA_cam')
    if cam is None:
        cam = bpy.data.objects.new('QA_cam', bpy.data.cameras.new('QA_cam')); sc.collection.objects.link(cam)
    d, r, u = basis(*p[3:6])
    R = Matrix(((r[0], u[0], -d[0]), (r[1], u[1], -d[1]), (r[2], u[2], -d[2])))
    cam.matrix_world = Matrix.Translation(Vector(p[:3])) @ R.to_4x4()
    cd = cam.data; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_end = 5000
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.type = 'PERSP'; cd.lens = p[6] / W * 36
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int(w), int(h), 100

# ---------------------------------------------------------------- render / io
def load(path):
    im = bpy.data.images.load(path); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(im); return a

def save(a, path):
    h, w = a.shape[:2]
    if a.ndim == 2: a = np.dstack([a, a, a])
    if a.shape[2] == 3: a = np.dstack([a, np.ones((h, w), np.float32)])
    im = bpy.data.images.new('qa_tmp', w, h); im.pixels[:] = np.ascontiguousarray(a[::-1], np.float32).ravel()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)

ENGINE = sc.render.engine
def render(path, mode):
    """mode: beauty | sil | rib"""
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    if mode == 'beauty':
        sc.render.engine = ENGINE; sc.render.film_transparent = False
        if gnd: gnd.hide_render = False
    else:
        # holdout needs a real engine for the ribbon pass; Workbench is fine for silhouettes
        sc.render.engine = ENGINE if mode == 'rib' else 'BLENDER_WORKBENCH'; sc.render.film_transparent = True
        if gnd: gnd.hide_render = True
        site = [o for o in meshes if o.name.startswith(('green', 'tree', 'palm', 'road', 'site'))]
        for o in site: o.hide_render = True
    if mode == 'rib':
        for o in meshes:
            o.is_holdout = not (o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('bronze'))
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    for o in meshes: o.is_holdout = False
    if mode != 'beauty':
        for o in meshes:
            if o.name.startswith(('green', 'tree', 'palm', 'road', 'site')): o.hide_render = False
    return load(path)

def ffimg(src, dst, vf=None, ss=None):
    cmd = ['ffmpeg', '-v', 'error', '-y'] + (['-ss', str(ss)] if ss is not None else []) + ['-i', src, '-frames:v', '1']
    if vf: cmd += ['-vf', vf]
    subprocess.run(cmd + [dst], check=True)

def video_frame(t, scale=S):
    p = os.path.join(OUT, f'_frame_{t:.1f}_{scale}.png')
    if not os.path.exists(p): ffimg(VIDEO, p, f'scale={int(W*scale)}:{int(H*scale)}', ss=t)
    return load(p)[..., :3]

# ---------------------------------------------------------------- masks / scores
def tower_sil_ref(img, rows):
    r, g, b = img[..., 0] * 255, img[..., 1] * 255, img[..., 2] * 255
    build = (b - r) > -18                       # navy glass + white slabs vs warm wall
    sil = np.zeros(build.shape, bool)
    for y in range(max(0, rows[0]), min(len(sil), rows[1])):
        xs = np.nonzero(build[y])[0]
        if len(xs) > 8: sil[y, xs[2]:xs[-3] + 1] = True
    # round 2 (T-014): terrace / slab light rows bleed into the warm wall (t040: +158 px).
    # Rows wider than 1.25x the running median width take the extents of the nearest clean row.
    ys = [y for y in range(max(0, rows[0]), min(len(sil), rows[1])) if sil[y].any()]
    if ys:
        L = {y: np.argmax(sil[y]) for y in ys}; R = {y: len(sil[y]) - 1 - np.argmax(sil[y][::-1]) for y in ys}
        wd = np.array([R[y] - L[y] for y in ys]); bad = set()
        for i, y in enumerate(ys):
            med = np.median(wd[max(0, i - 60):i + 61])
            if wd[i] > 1.25 * med: bad.add(y)
        good = [y for y in ys if y not in bad]
        for y in bad:
            if not good: break
            g = min(good, key=lambda q: abs(q - y)); sil[y] = False; sil[y, L[g]:R[g] + 1] = True
    return sil

def envelope(m, rows, k=15):
    """Row-wise fill between the outermost pixels, with the left/right extremes taken over
    +-k rows. Slab lips stick out past the glass between them, so a plain per-row fill
    leaves comb-like stripes; this gives the outline an architect would draw. Applied
    identically to the reference and the model."""
    h, w = m.shape; L = np.full(h, np.inf); R = np.full(h, -np.inf)
    for y in range(max(0, rows[0]), min(h, rows[1])):
        xs = np.nonzero(m[y])[0]
        if len(xs) > 4: L[y], R[y] = xs[0], xs[-1]
    out = np.zeros_like(m)
    for y in range(max(0, rows[0]), min(h, rows[1])):
        l, r = L[max(0, y - k):y + k + 1].min(), R[max(0, y - k):y + k + 1].max()
        if np.isfinite(l) and r >= l: out[y, int(l):int(r) + 1] = True
    return out

def box_count(m, k, axis):
    c = np.cumsum(np.pad(m.astype(np.int32), [(k + 1, k)] if m.ndim == 1 else ([(0, 0), (k + 1, k)] if axis == 1 else [(k + 1, k), (0, 0)])), axis=axis)
    return (c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) if axis == 1 else (c[2 * k + 1:] - c[:-2 * k - 1])

def ribbon_ref(img, sil, exclude_rows):
    """Bronze ribbons: saturated warm, mid value, inside the tower, NOT part of a long
    horizontal run (slab glow / terrace lights are horizontal), not in the terrace band."""
    mx, mn = img.max(-1), img.min(-1)
    sat = (mx - mn) / (mx + 1e-4)
    warm = (img[..., 0] - img[..., 2]) > 0.10
    m = sil & warm & (sat > 0.38) & (mx > 0.22) & (mx < 0.92)
    k = 18
    horiz = box_count(m, k, 1) > 1.6 * k        # >80 % of a 37-px horizontal window
    m &= ~horiz
    m &= box_count(m, 3, 1) * 1 > 0
    dens = box_count(box_count(m, 4, 1), 4, 0)  # drop isolated specks (<6 px in 9x9)
    m &= dens >= 6
    for a, b in exclude_rows: m[max(0, a):b] = False
    return m

def chamfer(a, b, n=3000):
    pa, pb = np.argwhere(a), np.argwhere(b)
    if len(pa) == 0 or len(pb) == 0: return float('nan')
    g = np.random.default_rng(0)
    pa = pa[g.choice(len(pa), min(n, len(pa)), replace=False)].astype(np.float32)
    pb = pb[g.choice(len(pb), min(n, len(pb)), replace=False)].astype(np.float32)
    def one(x, y): return np.mean([np.sqrt(((y - x[i:i + 400, None]) ** 2).sum(-1)).min(1).mean() for i in range(0, len(x), 400)])
    return 0.5 * (one(pa, pb) + one(pb, pa))

def edge_offsets(ref, mod, rows, nb=3):
    """Per height band: mean signed offset of the left edge, right edge and width
    (model - reference, + = model wider/right), in mask pixels."""
    out = []
    a, b = rows; step = (b - a) / nb
    for k in range(nb):
        L, R, Wd = [], [], []
        for y in range(int(a + k * step), int(a + (k + 1) * step)):
            xr, xm = np.nonzero(ref[y])[0], np.nonzero(mod[y])[0]
            if len(xr) > 4 and len(xm) > 4:
                L.append(xm[0] - xr[0]); R.append(xm[-1] - xr[-1]); Wd.append((xm[-1] - xm[0]) - (xr[-1] - xr[0]))
        out.append(dict(band=['top', 'mid', 'bottom'][k] if nb == 3 else k,
                        left=round(float(np.mean(L)), 1) if L else None, right=round(float(np.mean(R)), 1) if R else None,
                        width=round(float(np.mean(Wd)), 1) if Wd else None,
                        ref_width=round(float(np.mean([np.ptp(np.nonzero(ref[y])[0]) for y in range(int(a + k * step), int(a + (k + 1) * step)) if ref[y].any()] or [0])), 1)))
    return out

def gray(a): return a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
def edges(a, thr=0.12):
    g = gray(a); gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; gy[1:-1] = g[2:] - g[:-2]
    return np.hypot(gx, gy) > thr

def write_set(name, ref, beauty, rsil=None, msil=None, rrib=None, mrib=None):
    save(ref, os.path.join(OUT, name + '_ref.png'))
    if beauty is None: return
    save(beauty[..., :3], os.path.join(OUT, name + '_render.png'))
    save(0.5 * ref[..., :3] + 0.5 * beauty[..., :3], os.path.join(OUT, name + '_overlay.png'))
    er, em = edges(ref), edges(beauty)
    e = np.zeros(er.shape + (3,), np.float32); e[..., 0] = er; e[..., 1] = em; e[..., 2] = em
    save(0.35 * gray(ref)[..., None] + 0.65 * e, os.path.join(OUT, name + '_edges.png'))
    if rsil is not None:
        d = np.zeros(rsil.shape + (3,), np.float32); d[..., 0] = rsil * 0.7; d[..., 1] = msil * 0.7
        if rrib is not None: d[rrib] = 1
        if mrib is not None: d[mrib, 2] = 1
        save(d, os.path.join(OUT, name + '_mask.png'))

# ---------------------------------------------------------------- run
scores = {}
cams = {}
P_all = {}
for name, F in SOLVED.items():
    tang = any(isinstance(d, str) for _, d, _ in F['pts'])
    uv = np.array([q for _, _, q in F['pts']], float)
    if tang:
        p0 = solve(None, uv, F['init'], F.get('zprior'), pts=F['pts']); P = tangent_P(p0, F['pts']); p = p0
    else:
        P = np.array([list(model_pt(o, d)) for o, d, _ in F['pts']])
        p = solve(P, uv, F['init'], F.get('zprior'))
    cams[name] = p
    err = np.linalg.norm(project(p, P) - uv, axis=1)
    scores[name] = dict(point_err_px=[round(float(e), 1) for e in err], mean_point_err=round(float(err.mean()), 1),
                        cam_loc=[round(float(v), 1) for v in p[:3]], lens_mm=round(float(p[6] / W * 36), 1))
# crown-loop tip validation (not used in the solve): rightmost crown_loop vertex vs traced CT
if os.path.exists(CM_SEEDS) and 'crown_loop' in bpy.data.objects:
    sd = json.load(open(CM_SEEDS))
    for name, key in (('t000', 't0'), ('t080', 't8'), ('t095', 't9.5')):
        if name in cams and 'CT' in sd.get(key, {}):
            uv = project(cams[name], verts('crown_loop')); i = uv[:, 0].argmax()
            q = sd[key]['CT'][:2]
            scores[name]['crown_tip'] = dict(ref=q, model=[round(float(uv[i, 0]), 1), round(float(uv[i, 1]), 1)],
                                             err=round(float(math.hypot(uv[i, 0] - q[0], uv[i, 1] - q[1])), 1))
c0, c1 = to_cyl(cams['t000']), to_cyl(cams['t095'])

top_pt, bot_pt = model_pt('slab_49', (0, 0, 1)), model_pt('slab_01', (0, 0, -1))
def tower_rows(p, scale):
    ys = project(p, np.array([list(top_pt), list(bot_pt)]))[:, 1] * scale
    return int(ys[0]) - 8, int(ys[1])

def terrace_rows(p, scale):
    o = bpy.data.objects.get('sky_terrace_glow') or bpy.data.objects.get(f'slab_{SKYF:02d}')
    zs = [(o.matrix_world @ v.co) for v in o.data.vertices]
    lo, hi = min(zs, key=lambda v: v.z), max(zs, key=lambda v: v.z)
    ys = project(p, np.array([list(lo), list(hi)]))[:, 1] * scale
    return int(min(ys)) - 40, int(max(ys)) + 40

def iou_for(p, ref, scale, tag):
    set_cam(p, W * scale, H * scale)
    m = render(os.path.join(OUT, '_search.png'), 'sil')[..., 3] > 0.5
    rows = tower_rows(p, scale); rs = envelope(tower_sil_ref(ref, rows), rows, 8)
    ms = np.zeros_like(m); ms[rows[0]:rows[1]] = m[rows[0]:rows[1]]; ms = envelope(ms, rows, 8)
    return (rs & ms).sum() / max(1, (rs | ms).sum())

def cam_for_time(t):
    """Interpolated camera for video time t, interpolation parameter refined by IoU."""
    if t == 0.0: return cams['t000'], 0.0
    if t == 9.5: return cams['t095'], 1.0
    nm = f't{int(round(t*10)):03d}'
    if nm in cams: return cams[nm], -1.0
    ref = video_frame(t, 0.25)
    s0 = t / 9.5; best = None
    for s in np.linspace(max(0, s0 - 0.25), min(1, s0 + 0.25), 11):
        v = iou_for(interp(c0, c1, s), ref, 0.25, 'c'); best = max(best or (v, s), (v, s))
    s1 = best[1]
    for s in np.linspace(max(0, s1 - 0.05), min(1, s1 + 0.05), 9):
        v = iou_for(interp(c0, c1, s), ref, 0.25, 'f'); best = max(best, (v, s))
    return interp(c0, c1, best[1]), float(best[1])

FR = {}
# --- video frames
for t in VIDEO_T:
    name = f't{int(round(t*10)):03d}'
    p, s = cam_for_time(t)
    ref = video_frame(t, S)
    set_cam(p, W * S, H * S)
    rows = tower_rows(p, S)
    m = render(os.path.join(OUT, name + '_sil.png'), 'sil')[..., 3] > 0.5
    msil = np.zeros_like(m); msil[rows[0]:rows[1]] = m[rows[0]:rows[1]]
    rsil = envelope(tower_sil_ref(ref, rows), rows); msil = envelope(msil, rows)
    mr = render(os.path.join(OUT, name + '_rib.png'), 'rib')[..., 3] > 0.5
    mrib = np.zeros_like(mr); mrib[rows[0]:rows[1]] = mr[rows[0]:rows[1]]
    rrib = ribbon_ref(ref, rsil, [terrace_rows(p, S)])
    ex = excl_mask(name, rsil.shape, S)
    rsil &= ~ex; msil &= ~ex; rrib &= ~ex; mrib &= ~ex
    beauty = render(os.path.join(OUT, name + '_render.png'), 'beauty') if BEAUTY else None
    d = scores.setdefault(name, {})
    d.update(interp_s=round(s, 3), tower_rows_ref_px=[int(rows[0] / S), int(rows[1] / S)],
             tower_iou=round(float((rsil & msil).sum() / max(1, (rsil | msil).sum())), 3),
             ribbon_offset_px=round(chamfer(rrib, mrib) / S, 1),
             edge_offsets_ref_px=[{k: (round(v / S, 1) if isinstance(v, float) else v) for k, v in b.items()} for b in edge_offsets(rsil, msil, rows)],
             cam_loc=[round(float(v), 1) for v in p[:3]], lens_mm=round(float(p[6] / W * 36), 1))
    write_set(name, ref, beauty, rsil, msil, rrib, mrib)
    FR[name] = dict(p=p, map=lambda uv, S=S: uv * S, ref=ref, beauty=beauty, rrib=rrib, mrib=mrib)
    print('QA', name, json.dumps(d))

# --- base crops (podium)
for name, (t, x, y, w, h) in CROPS.items():
    p, s = cam_for_time(t)
    ref = load(os.path.join(SCR, 'model', name + '.jpg'))[..., :3] if os.path.exists(os.path.join(SCR, 'model', name + '.jpg')) else None
    if ref is None:
        jp = os.path.join(OUT, f'_{name}.png'); ffimg(os.path.join(SCR, 'model', name + '.jpg'), jp); ref = load(jp)[..., :3]
    set_cam(p, W, H)
    if BEAUTY:
        full = render(os.path.join(OUT, '_full.png'), 'beauty')
        crop = os.path.join(OUT, name + '_render.png')
        save(full[..., :3], os.path.join(OUT, '_full.png'))
        ffimg(os.path.join(OUT, '_full.png'), crop, f'crop={w}:{h}:{x}:{y},scale=1500:850')
        beauty = load(crop)
    else: beauty = None
    sil = render(os.path.join(OUT, '_fsil.png'), 'sil')
    save(np.dstack([sil[..., 3]] * 3), os.path.join(OUT, '_fsil.png'))
    ffimg(os.path.join(OUT, '_fsil.png'), os.path.join(OUT, name + '_sil.png'), f'crop={w}:{h}:{x}:{y},scale=1500:850')
    # known points: podium roof edge (top of podium) and podium ground line, left/right extremes in view
    d, r, u = basis(*p[3:6]); r3 = Vector(tuple(r))
    pts = {k: model_pt(o, tuple(sg * r3)) for k, (o, sg) in
           dict(roof_L=('podium_roof', -1), roof_R=('podium_roof', 1), slab0_L=('podium_slab_0', -1), slab0_R=('podium_slab_0', 1),
                tower_L=('slab_01', -1), tower_R=('slab_01', 1)).items()}
    uv = project(p, np.array([list(v) for v in pts.values()]))
    uvc = [[round(float((a - x) * 1500 / w), 1), round(float((b - y) * 850 / h), 1)] for a, b in uv]
    scores[name] = dict(video_t=t, crop=[x, y, w, h], interp_s=round(s, 3), model_pts_px=dict(zip(pts.keys(), uvc)))
    if os.path.exists(CM_SEEDS) and name in BASE_SEED:
        sd = json.load(open(CM_SEEDS)).get(BASE_SEED[name], {})
        pair = dict(roof_L='PL', slab0_L='SL', tower_L='BL', tower_R='BR')
        mp = dict(zip(pts.keys(), uvc)); errs = {}
        for k, sk in pair.items():
            if sk in sd:
                rx, ry = (sd[sk][0] - x) * 1500 / w, (sd[sk][1] - y) * 850 / h
                errs[k] = dict(ref=[round(rx, 1), round(ry, 1)], model=mp[k], err=round(float(math.hypot(mp[k][0] - rx, mp[k][1] - ry)), 1))
        scores[name]['traced_pts'] = errs
        if errs: scores[name]['mean_point_err'] = round(float(np.mean([e['err'] for e in errs.values()])), 1)
    write_set(name, ref, beauty)
    FR[name] = dict(p=p, map=lambda uv, x=x, y=y, w=w, h=h: (uv - [x, y]) * [1500 / w, 850 / h], ref=ref, beauty=beauty, rrib=None, mrib=None)
    print('QA', name, json.dumps(scores[name]))

# --- brochure p.6 elevation (orthographic, both long faces)
if os.path.exists(ELEV):
    jp = os.path.join(OUT, '_elev.png'); ffimg(ELEV, jp); E = load(jp)[..., :3]
    ink = gray(E) < 0.45
    ys = np.nonzero(ink.any(1))[0]
    # filled silhouette: per row between extreme ink pixels (ignore the page curl on the right)
    rsil = np.zeros_like(ink)
    for y in range(len(ink)):
        xs = np.nonzero(ink[y, :int(ink.shape[1] * 0.93)])[0]
        if len(xs) > 2: rsil[y, xs[0]:xs[-1] + 1] = True
    hE, wE = rsil.shape
    # drawing extent on the page (tower top .. podium base line), measured on elev.png
    rsil[:int(0.07 * hE)] = False; rsil[int(0.935 * hE):] = False
    best = None
    for side, yaw in (('west', 0.0), ('east', math.pi)):
        cx = -400 if side == 'west' else 400
        p = np.array([cx, 0, 110, yaw, 0.0, 0.0, 1.0])
        set_cam(p, wE, hE, ortho=240 * wE / hE)
        m = render(os.path.join(OUT, f'_elev_{side}.png'), 'sil')[..., 3] > 0.5
        m[int(hE / 2 + 110 * hE / 240) + 1:] = False      # drop everything below ground (z < 0)
        def bb(a):
            yy, xx = np.nonzero(a); return yy.min(), yy.max(), xx.min(), xx.max()
        # fit reference bbox (tower+podium, rows above the ground line) to the model bbox
        ry0, ry1, rx0, rx1 = bb(rsil); my0, my1, mx0, mx1 = bb(m)
        Y = np.clip(((np.arange(hE) - my0) * (ry1 - ry0) / max(1, my1 - my0) + ry0).astype(int), 0, hE - 1)
        X = np.clip(((np.arange(wE) - mx0) * (rx1 - rx0) / max(1, mx1 - mx0) + rx0).astype(int), 0, wE - 1)
        rfit = rsil[Y][:, X]; rfit[:my0] = False; rfit[my1 + 1:] = False
        iou = float((rfit & m).sum() / max(1, (rfit | m).sum()))
        ar_ref = (rx1 - rx0) / (ry1 - ry0); ar_mod = (mx1 - mx0) / (my1 - my0)
        rec = dict(iou=round(iou, 3), ref_w_over_h=round(float(ar_ref), 3), model_w_over_h=round(float(ar_mod), 3),
                   edge_offsets_px=edge_offsets(rfit, m, (my0, my1), 5))
        scores[f'elev_{side}'] = rec
        dbg = np.zeros(m.shape + (3,), np.float32); dbg[..., 0] = rfit * 0.7; dbg[..., 1] = m * 0.7
        inkfit = ink[Y][:, X]; dbg[inkfit] = (1, 1, 1)
        save(dbg, os.path.join(OUT, f'elev_{side}_mask.png'))
        if BEAUTY:
            b = render(os.path.join(OUT, f'elev_{side}_render.png'), 'beauty')
            ov = b[..., :3].copy(); ov[inkfit] = (1, 0.2, 0.2)
            save(ov, os.path.join(OUT, f'elev_{side}_overlay.png'))
        print('QA', f'elev_{side}', json.dumps(rec))
    save(E, os.path.join(OUT, 'elev_ref.png'))

# --- facade renders: azimuth-matched side-by-sides (not scored)
if BEAUTY:
    for pg, (az, el) in FACADE.items():
        src = os.path.join(FACADE_DIR, pg + '.png')
        if not os.path.exists(src): continue
        a, e = math.radians(az), math.radians(el); R = 520
        C = np.array([R * math.cos(a) * math.cos(e), R * math.sin(a) * math.cos(e), 110 + R * math.sin(e)])
        p = np.r_[C, a + math.pi, -e, 0.0, 130 / 36 * W]
        set_cam(p, 1012, 1688)
        render(os.path.join(OUT, f'facade_{pg}_render.png'), 'beauty')
        ffimg(src, os.path.join(OUT, f'facade_{pg}_ref.png'), 'scale=1012:1688')
        scores[f'facade_{pg}'] = dict(azimuth_deg=az, elevation_deg=el, note='azimuth-matched by eye; not scored')


# --- section-by-section detail QA: each section is a world-space box projected into every
# frame that sees it; crop ref/render/edges, score edge chamfer (ref px) and, for ribbons,
# bronze-mask chamfer inside the crop.
TX, TY, PXY = (-20, 21), (-33, 31), ((-32, 31), (-44, 43))
SECTIONS = {
    'a_crown':   ((TX, TY, (196, 232)), ['t000', 't060', 't095']),
    'b_ribbons': ((TX, TY, (125, 200)), ['t000', 't060', 't095']),
    'c_terrace': ((TX, TY, (112, 132)), ['t000', 't060', 't095']),
    'd_bay':     (((-20, 21), (-6, 6), (70, 84)), ['t095']),
    'e_podroof': ((PXY[0], PXY[1], (25, 42)), ['base5', 'base9', 't000']),
    'f_screens': ((PXY[0], PXY[1], (9, 27)), ['base5', 'base9']),
    'g_ground':  ((PXY[0], PXY[1], (0, 10)), ['base5', 'base9']),
    'h_site':    (((-90, 90), (-110, 110), (0, 2)), ['base1', 'base5', 'base9']),
}
import itertools
def sec_crop(box, F):
    pts = np.array(list(itertools.product(*box)), float)
    d, r, u = basis(*F['p'][3:6]); 
    if ((pts - F['p'][:3]) @ d <= 1).any(): return None
    uv = F['map'](project(F['p'], pts)); h, w = F['ref'].shape[:2]
    x0, y0 = uv.min(0); x1, y1 = uv.max(0); px, py = 0.08 * (x1 - x0), 0.08 * (y1 - y0)
    x0, x1 = int(max(0, x0 - px)), int(min(w, x1 + px)); y0, y1 = int(max(0, y0 - py)), int(min(h, y1 + py))
    return (x0, y0, x1, y1) if x1 - x0 > 40 and y1 - y0 > 30 else None

sec_scores = {}
if BEAUTY:
    for sname, (box, frames) in SECTIONS.items():
        for fname in frames:
            F = FR.get(fname)
            if F is None or F['beauty'] is None: continue
            c = sec_crop(box, F)
            if c is None: continue
            x0, y0, x1, y1 = c; R = F['ref'][y0:y1, x0:x1, :3]; B = F['beauty'][y0:y1, x0:x1, :3]
            er, eb = edges(R), edges(B)
            if fname in EXCL:
                exm = excl_mask(fname, F['ref'].shape, S if fname.startswith('t') else 1.0,
                                (0, 0) if fname.startswith('t') else tuple(CROPS[fname][1:3]))[y0:y1, x0:x1]
                er &= ~exm; eb &= ~exm
            k = 1.0 / (S if fname.startswith('t') else 1.0)
            rec = dict(crop=[x0, y0, x1, y1], edge_chamfer_px=round(chamfer(er, eb) * k, 1))
            if F['rrib'] is not None and sname in ('a_crown', 'b_ribbons', 'c_terrace'):
                rec['ribbon_chamfer_px'] = round(chamfer(F['rrib'][y0:y1, x0:x1], F['mrib'][y0:y1, x0:x1]) * k, 1)
            e = np.zeros(er.shape + (3,), np.float32); e[..., 0] = er; e[..., 1] = eb; e[..., 2] = eb
            sc_ = max(1, int(600 / max(1, y1 - y0)))
            pair = np.concatenate([R, B, 0.35 * gray(R)[..., None] + 0.65 * e], 1)
            if sc_ > 1: pair = np.repeat(np.repeat(pair, sc_, 0), sc_, 1)
            save(pair, os.path.join(OUT, f'sec_{sname}_{fname}.png'))
            sec_scores.setdefault(sname, {})[fname] = rec
            print('SEC', sname, fname, json.dumps(rec))
scores['sections'] = sec_scores
json.dump(scores, open(os.path.join(OUT, 'scores.json'), 'w'), indent=1)
print('QA_DONE', os.path.join(OUT, 'scores.json'))
