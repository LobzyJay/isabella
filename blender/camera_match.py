"""Camera matching + overlay scoring against reference frames.
Run after build_tower.py has saved the .blend:
  Blender -b <out>/isabella_massing.blend --python blender/camera_match.py -- <out> [solve]
For each reference frame in FRAMES:
  * (solve) fits camera location/rotation/focal so the listed model points land on the
    traced pixels (Levenberg-Marquardt), prints the per-point pixel error and writes
    blender/cameras.json (build_tower.py uses it for its matched shots);
  * renders the frame at the reference aspect (full beauty + silhouette + ribbon-only);
  * scores: tower silhouette IoU vs a colour-segmented reference mask, and the mean
    ribbon offset in pixels (symmetric chamfer between bronze masks).
Points: (object, direction) -> the object's vertex furthest along direction.
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1]
SOLVE = 'solve' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else os.path.join(os.getcwd(), 'blender')
CAMS = os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1])), 'cameras.json')
REF = os.environ.get('REFDIR', '/private/tmp/claude-501/s/711509588568/scratchpad/v5')

SKYF = int(os.environ.get('SKYF', '28'))
FRAMES = {
    # video t=9.5 s, west long face (2160x3840)
    'm_t095': dict(ref='t20.png', W=2160, H=3840, scale=0.5, rows=(560, 2440), init=((-430, -30, 60), (0, 0, 110), 72),
        pts=[('slab_49', (0, 1, .02), (794, 616)), ('slab_49', (0, -1, .02), (1390, 620)),
             ('slab_01', (0, 1, 0), (774, 2420)), ('slab_01', (0, -1, 0), (1390, 2420)),
             (f'slab_{SKYF-2:02d}', (0, 1, .02), (746, 1450)),
             ('podium_roof', (0, 1, .02), (580, 2520)), ('podium_roof', (0, -1, .02), (1464, 2510))]),
    # video t=0 s, lobed north end (+ west face on the right)
    'm_t000': dict(ref='t01.png', W=2160, H=3840, scale=0.5, rows=(470, 2290), init=((-170, 400, 60), (0, 0, 110), 72),
        pts=[('slab_49', (1, 0, .02), (890, 480)), ('slab_49', (-1, 0, .02), (1336, 500)),
             ('slab_01', (1, 0, 0), (880, 2290)), ('slab_01', (-1, 0, 0), (1324, 2300)),
             (f'slab_{SKYF-2:02d}', (1, 0, .02), (856, 1316))]),
    # model base close-up (base9, 1500x850): west face of the podium
    'm_base9': dict(ref='base9.png', W=1500, H=850, scale=1.0, rows=None, init=((-120, -10, 50), (0, 0, 15), 40),
        pts=[('podium_roof', (0, 1, .02), (262, 235)), ('podium_roof', (0, -1, .02), (1125, 240)),
             ('podium_slab_0', (0, 1, 0), (240, 412)), ('podium_slab_0', (0, -1, 0), (1125, 405)),
             ('slab_01', (0, 1, 0), (452, 75)), ('slab_01', (0, -1, 0), (1062, 72)),
             ('site_fountain', None, (730, 572))]),
}

def model_pt(name, d):
    ob = bpy.data.objects[name]; M = ob.matrix_world
    if d is None: return ob.matrix_world.translation.copy()
    d = Vector(d)
    return max((M @ v.co for v in ob.data.vertices), key=lambda p: p.dot(d))

def basis(yaw, pitch, roll):
    d = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, d)
    c, s = math.cos(roll), math.sin(roll)
    return d, c * r + s * u, -s * r + c * u

def project(p, P, W, H):
    C, (yaw, pitch, roll, f) = p[:3], p[3:]
    d, r, u = basis(yaw, pitch, roll)
    v = P - C; z = v @ d
    return np.stack([W / 2 + f * (v @ r) / z, H / 2 - f * (v @ u) / z], 1)

def solve(P, uv, W, H, init):
    loc, tgt, lens = init
    loc = np.array(loc, float); dv = np.array(tgt, float) - loc
    p = np.r_[loc, math.atan2(dv[1], dv[0]), math.atan2(dv[2], math.hypot(dv[0], dv[1])), 0.0, lens / 36 * W]
    lam = 1e-2
    f0 = p[6]
    def res(p): return np.r_[(project(p, P, W, H) - uv).ravel(), 60 * math.log(p[6] / f0)]
    e = res(p)
    for it in range(300):
        J = np.zeros((e.size, p.size))
        for k in range(p.size):
            h = 1e-4 * max(1, abs(p[k])); q = p.copy(); q[k] += h; J[:, k] = (res(q) - e) / h
        A = J.T @ J; g = J.T @ e
        step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
        q = p + step; e2 = res(q)
        if e2 @ e2 < e @ e: p, e, lam = q, e2, lam * 0.5
        else: lam *= 4
        if lam > 1e8: break
    return p, None

def set_cam(name, p, W, H, scale):
    sc = bpy.context.scene
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(cam)
    d, r, u = basis(*p[3:6])
    R = Matrix(((r[0], u[0], -d[0]), (r[1], u[1], -d[1]), (r[2], u[2], -d[2])))
    cam.matrix_world = Matrix.Translation(Vector(p[:3])) @ R.to_4x4()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36; cam.data.lens = p[6] / W * 36
    cam.data.clip_end = 5000
    sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = int(W * scale), int(H * scale)
    sc.render.resolution_percentage = 100
    return cam

def load(path):
    im = bpy.data.images.load(path); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im); return a

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); return load(path)

def ref_masks(img, rows):
    r, g, b = img[..., 0] * 255, img[..., 1] * 255, img[..., 2] * 255
    build = (b - r) > -18                       # navy glass + white slabs vs warm wall
    sil = np.zeros_like(build)
    for y in range(rows[0], rows[1]):
        xs = np.nonzero(build[y])[0]
        if len(xs) > 8: sil[y, xs[2]:xs[-3] + 1] = True
    rib = sil & ((r - b) > 20) & (r > 30)
    return sil, rib

def chamfer(a, b, n=2500):
    pa, pb = np.argwhere(a), np.argwhere(b)
    if len(pa) == 0 or len(pb) == 0: return float('nan')
    rng = np.random.default_rng(0)
    pa = pa[rng.choice(len(pa), min(n, len(pa)), replace=False)]
    pb = pb[rng.choice(len(pb), min(n, len(pb)), replace=False)]
    def one(x, y):
        return np.mean([np.sqrt(((y - x[i:i + 500, None]) ** 2).sum(-1)).min(1).mean() for i in range(0, len(x), 500)])
    return 0.5 * (one(pa, pb) + one(pb, pa))

sc = bpy.context.scene
cams = json.load(open(CAMS)) if os.path.exists(CAMS) else {}
scores = {}
gnd = bpy.data.objects.get('ground')
for name, F in FRAMES.items():
    W, H, s = F['W'], F['H'], F['scale']
    P = np.array([list(model_pt(o, d)) for o, d, _ in F['pts']]); uv = np.array([q for _, _, q in F['pts']], float)
    if SOLVE or name not in cams:
        init = cams[name]['init'] if name in cams else F['init']
        p, err = solve(P, uv, W, H, init)
        cams[name] = dict(p=list(map(float, p)), W=W, H=H, scale=s, init=F['init'])
    p = np.array(cams[name]['p'])
    err = np.linalg.norm(project(p, P, W, H) - uv, axis=1)
    set_cam(name, p, W, H, s)
    out = dict(proj=[[int(a), int(b)] for a, b in project(p, P, W, H)], point_err_px=[round(float(e), 1) for e in err], mean_point_err=round(float(err.mean()), 1),
               lens_mm=round(p[6] / W * 36, 1), loc=[round(float(v), 1) for v in p[:3]])
    sc.render.film_transparent = False
    if gnd: gnd.hide_render = False
    render(os.path.join(OUT, name + '.png'))
    if F['rows']:
        ref = load(os.path.join(REF, F['ref']))
        if s != 1: ref = ref[::int(1 / s), ::int(1 / s)]
        rows = (int(F['rows'][0] * s), int(F['rows'][1] * s))
        rsil, rrib = ref_masks(ref, rows)
        sc.render.film_transparent = True
        if gnd: gnd.hide_render = True
        m = render(os.path.join(OUT, name + '_sil.png'))[..., 3] > 0.5
        msil = np.zeros_like(m); msil[rows[0]:rows[1]] = m[rows[0]:rows[1]]
        bronze = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('bronze')]
        for o in bpy.data.objects:
            if o.type == 'MESH': o.is_holdout = o not in bronze
        mr = render(os.path.join(OUT, name + '_rib.png'))[..., 3] > 0.5
        for o in bpy.data.objects:
            if o.type == 'MESH': o.is_holdout = False
        mrib = np.zeros_like(mr); mrib[rows[0]:rows[1]] = mr[rows[0]:rows[1]]
        out['tower_iou'] = round(float((rsil & msil).sum() / max(1, (rsil | msil).sum())), 3)
        out['ribbon_offset_px'] = round(chamfer(rrib, mrib) / s, 1)   # in reference full-res pixels
        # mask debug image: ref sil (red), model sil (green), ref ribbons (white), model ribbons (blue)
        dbg = np.zeros(rsil.shape + (4,), np.float32); dbg[..., 3] = 1
        dbg[..., 0] = rsil * 0.6; dbg[..., 1] = msil * 0.6
        dbg[rrib] = (1, 1, 1, 1); dbg[mrib, 2] = 1
        im = bpy.data.images.new(name + '_mask', dbg.shape[1], dbg.shape[0]); im.pixels[:] = dbg[::-1].ravel()
        im.filepath_raw = os.path.join(OUT, name + '_mask.png'); im.file_format = 'PNG'; im.save()
        sc.render.film_transparent = False
        if gnd: gnd.hide_render = False
    scores[name] = out
    print('MATCH', name, json.dumps(out))
json.dump(cams, open(CAMS, 'w'), indent=1)
json.dump(scores, open(os.path.join(OUT, 'scores.json'), 'w'), indent=1)
