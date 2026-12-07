"""Multi-view fit of the bronze ribbon straps from the physical-model turntable (T-004).

Pure numpy (runs under the system python3 or Blender's bundled python; no bpy, no scipy).
Images are read/written through ffmpeg raw-video pipes.

  python3 -I blender/ribbon_fit.py <stage> [options]

Stages (each caches its result in WORK, default the session scratchpad):
  frames   extract frames every 0.25 s, 0..10 s (half-res 1080x1920)
  evidence per-frame bronze-strap probability maps + skeletons -> docs/ribbons/evid_XX.jpg
  cams     cameras for all frames: smooth turntable orbit fitted to the tower silhouette on the
           training frames, then per-frame silhouette refinement (no ribbon pixels used)
  unwrap   back-project the training evidence onto the strap skin (plan angle t, height z01)
  fit      joint chamfer fit of all strap control points (+ stand-offs, camera nuisance)
  validate held-out error + docs/ribbons/validation.jpg, writes blender/ribbons_3d.json

Geometry (plan_pt / belly / shear / surf) is a read-only numpy copy of build_tower.py.
"""
import sys, os, json, math, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
VIDEO = '/Users/lobzy/Downloads/Isabella achitecture model.MP4'
WORK = os.environ.get('RIBWORK', '/private/tmp/claude-501/s/979501559577/scratchpad/rib')
DOCS = os.path.join(REPO, 'docs', 'ribbons')
FW, FH = 1080, 1920            # working resolution (half of the 2160x3840 video)
FULL_W, FULL_H = 2160, 3840
TIMES = [0.25 * i for i in range(41)]
HELD = [i for i in range(41) if i % 4 == 0]          # validation frames: never fitted on
TRAIN = [i for i in range(41) if i % 4 != 0]

# ---------------------------------------------------------------- geometry (copy of build_tower.py)
FLOORS, FLOOR_H, PODIUM_H, LOBBY_H, TILT = 49, 3.5, 27.5, 8.0, 0.10
HALF_LONG, HALF_SHORT, SQUARENESS, BALCONY = 27.5, 17.0, 3.2, 1.0
SKY_FLOOR = 28; TER_FLOOR = SKY_FLOOR - 3
LOBE_Y0 = HALF_LONG - 9.5; LOBE_CC = 0.485; SOUTH_Y0 = HALF_LONG - 14.0
GAP, STRAP_W, STRAP_T = 0.35, 1.2, 0.4
# read the live proportions from build_tower.py (the modeller may tweak them); the copy above is the fallback
def _sync_constants():
    import re
    src = open(os.path.join(HERE, 'build_tower.py')).read()
    g = globals(); got = {}
    for name in ('FLOORS', 'FLOOR_H', 'PODIUM_H', 'LOBBY_H', 'TILT', 'HALF_LONG', 'HALF_SHORT', 'SQUARENESS', 'BALCONY',
                 'SKY_FLOOR', 'LOBE_CC', 'GAP'):
        m = re.search(r'^' + name + r'\s*=\s*([0-9.]+)', src, re.M)
        if m: g[name] = type(g[name])(float(m.group(1))); got[name] = g[name]
    m = re.search(r'^STRAP_W,\s*STRAP_T\s*=\s*([0-9.]+),\s*([0-9.]+)', src, re.M)
    if m: g['STRAP_W'], g['STRAP_T'] = float(m.group(1)), float(m.group(2))
    g['TER_FLOOR'] = g['SKY_FLOOR'] - 3; g['LOBE_Y0'] = g['HALF_LONG'] - 9.5; g['SOUTH_Y0'] = g['HALF_LONG'] - 14.0
    g['WAVE_FADE'] = 'fade = max(0.0, min(1.0, (LOBE_Y0 - y) / 4.0))' in src
    return got
SYNCED = _sync_constants()
# Physical-model floor structure (counted from the slab-nose lines in the video, see report): the fit runs in
# this frame and heights are mapped piecewise (base / terrace floor / terrace ceiling / roof) onto build_tower's.
CAD = dict(FLOORS=FLOORS, TER_FLOOR=TER_FLOOR, SKY_FLOOR=SKY_FLOOR)
PHYS = dict(FLOORS=int(os.environ.get('PHYS_FLOORS', 43)), TER_FLOOR=int(os.environ.get('PHYS_TER', 23)),
            SKY_FLOOR=int(os.environ.get('PHYS_SKY', 27)))
if os.environ.get('GEOM', 'phys') == 'phys':
    FLOORS, TER_FLOOR, SKY_FLOOR = PHYS['FLOORS'], PHYS['TER_FLOOR'], PHYS['SKY_FLOOR']
base_z = PODIUM_H + LOBBY_H
top_z = base_z + FLOORS * FLOOR_H
SKY, TER = SKY_FLOOR / FLOORS, TER_FLOOR / FLOORS

def phys_to_cad_floor(f):
    """Piecewise-linear floor mapping physical model -> build_tower (anchors: 0, terrace floor, terrace ceiling, roof)."""
    return np.interp(f, [0, PHYS['TER_FLOOR'], PHYS['SKY_FLOOR'], PHYS['FLOORS']], [0, CAD['TER_FLOOR'], CAD['SKY_FLOOR'], CAD['FLOORS']],
                     left=None, right=None) if np.all(np.asarray(f) <= PHYS['FLOORS']) else np.where(np.asarray(f) > PHYS['FLOORS'], np.asarray(f) - PHYS['FLOORS'] + CAD['FLOORS'], np.interp(f, [0, PHYS['TER_FLOOR'], PHYS['SKY_FLOOR'], PHYS['FLOORS']], [0, CAD['TER_FLOOR'], CAD['SKY_FLOOR'], CAD['FLOORS']]))

def belly(z):
    z = np.asarray(z, float)
    return 0.94 + 0.05 * np.sin(np.pi * np.minimum(1, z * 0.95)) - 0.02 * np.maximum(0, z - 0.85) / 0.15

def xe_at(yy): return HALF_SHORT * (1 - (yy / HALF_LONG) ** SQUARENESS) ** (1 / SQUARENESS)

def plan_pt(t, z01, inflate=0.0):
    """Vectorised plan_pt: returns (x, y, nx, ny) arrays (n = outward plan normal)."""
    t, z01 = np.broadcast_arrays(np.asarray(t, float), np.asarray(z01, float))
    c, s = np.cos(t), np.sin(t)
    e = 2 / SQUARENESS
    x = HALF_SHORT * np.sign(c) * np.abs(c) ** e
    y = HALF_LONG * np.sign(s) * np.abs(s) ** e
    nx, ny = x / HALF_SHORT ** 2, y / HALF_LONG ** 2
    L = np.hypot(nx, ny) + 1e-12; nx, ny = nx / L, ny / L
    tt = np.mod(t, 2 * np.pi)
    if WAVE_FADE:
        fade = np.clip((LOBE_Y0 - y) / 4.0, 0, 1) * np.clip((y + SOUTH_Y0) / 4.0, 0, 1)
        fade = fade * fade * (3 - 2 * fade)
    else:
        fade = 1.0
    x = x + nx * fade * np.abs(c) ** 2 * 2.4 * np.sin(3.0 * tt + 7.0 * z01 + np.where(c > 0, 0.8, 2.3))
    sx = np.where(x >= 0, 1.0, -1.0)
    # north lobes
    xe = xe_at(LOBE_Y0); cc = LOBE_CC * xe; r = xe - cc
    ax = np.minimum(np.abs(x), xe); dy = np.sqrt(np.maximum(0.0, r * r - (ax - cc) ** 2))
    m = y > LOBE_Y0
    lnx, lny = sx * (ax - cc), dy; L = np.hypot(lnx, lny) + 1e-12
    x = np.where(m, sx * ax, x); ny_ = np.where(m, lny / L, ny); nx = np.where(m, lnx / L, nx); y2 = np.where(m, LOBE_Y0 + dy, y)
    ny = ny_
    # south round end
    xs = xe_at(SOUTH_Y0); a = HALF_LONG - SOUTH_Y0 + 2.0
    ax = np.minimum(np.abs(x), xs); q = np.sqrt(np.maximum(0.0, 1 - (ax / xs) ** 2))
    m = y < -SOUTH_Y0
    snx, sny = sx * ax / xs ** 2, -np.maximum(q, 1e-3) / a; L = np.hypot(snx, sny) + 1e-12
    x = np.where(m, sx * ax, x); y2 = np.where(m, -(SOUTH_Y0 + a * q), y2)
    nx = np.where(m, snx / L, nx); ny = np.where(m, sny / L, ny)
    k = belly(z01)
    return (x + nx * inflate) * k, (y2 + ny * inflate) * k, nx, ny

def shear(y, z):
    z0 = base_z + SKY_FLOOR * FLOOR_H
    w = np.clip((z - z0) / (top_z - z0), 0, 1)
    return -TILT * y * w ** 1.5

def surf(t, z01, out):
    """Strap-skin point(s) (N,3) at plan angle t, height fraction z01, stand-off out (m beyond slab edge),
    plus the outward plan normal (N,2). Same rule as build_tower.surf (outermost of the 3 nearby floors)."""
    t, z01, out = np.broadcast_arrays(np.asarray(t, float), np.asarray(z01, float), np.asarray(out, float))
    zc = np.clip(z01, 0, 1)
    best = None
    for d in (-1, 0, 1):
        zs = np.clip(zc + d / FLOORS, 0, 1)
        x, y, nx, ny = plan_pt(t, zs, out)
        if best is None: best = [x, y, nx, ny]
        else:
            m = x * x + y * y > best[0] ** 2 + best[1] ** 2
            best = [np.where(m, a, b) for a, b in zip((x, y, nx, ny), best)]
    x, y, nx, ny = best
    z = base_z + z01 * FLOORS * FLOOR_H
    z = z + shear(y, np.minimum(z, top_z))
    return np.stack([x, y, z], -1), np.stack([nx, ny], -1)

# ---------------------------------------------------------------- cameras (camera_match.py convention)
def basis(yaw, pitch, roll):
    d = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, d)
    c, s = math.cos(roll), math.sin(roll)
    return d, c * r + s * u, -s * r + c * u

def project(p, P, scale=0.5):
    """p = [x, y, z, yaw, pitch, roll, f_fullres_px]; returns (N,2) px at working res and depth."""
    C = np.asarray(p[:3]); d, r, u = basis(*p[3:6]); f = p[6]
    v = P - C; z = v @ d
    uv = np.stack([FULL_W / 2 + f * (v @ r) / z, FULL_H / 2 - f * (v @ u) / z], 1) * scale
    return uv, z

# ---------------------------------------------------------------- image IO via ffmpeg
def read_img(path, w=None, h=None):
    if w is None:
        out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                              '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip().split(',')
        w, h = int(out[0]), int(out[1])
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255

def write_img(path, a):
    a = np.asarray(a)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    h, w = a.shape[:2]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', '-',
                    '-q:v', '3', path], input=a.tobytes(), check=True)

def frame(i):
    return read_img(os.path.join(WORK, 'fr', f'f{i:02d}.png'), FW, FH)

def draw_pts(img, uv, col, r=1):
    h, w = img.shape[:2]
    uv = np.round(uv).astype(int)
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            x, y = uv[:, 0] + dx, uv[:, 1] + dy
            m = (x >= 0) & (x < w) & (y >= 0) & (y < h)
            img[y[m], x[m]] = col
    return img

def draw_poly(img, uv, col, r=1):
    """Polyline drawn as densely interpolated points."""
    if len(uv) < 2: return img
    seg = np.linalg.norm(np.diff(uv, axis=0), axis=1)
    n = np.maximum(1, np.ceil(seg).astype(int))
    pts = np.concatenate([uv[k] + (uv[k + 1] - uv[k]) * (np.arange(n[k])[:, None] / n[k]) for k in range(len(uv) - 1)] + [uv[-1:]])
    return draw_pts(img, pts, col, r)


# ---------------------------------------------------------------- image ops (numpy only)
def box(a, r, axis):
    """Box filter of radius r along axis (edge-clamped)."""
    if r < 1: return a
    pad = [(0, 0)] * a.ndim; pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)

def blur(a, s):
    """~Gaussian blur (3 box passes per axis), sigma ~ s."""
    r = max(1, int(round(s * 0.9)))
    for _ in range(3):
        a = box(box(a, r, 0), r, 1)
    return a

def dilate(m, r):
    return box(box(m.astype(np.float32), r, 0), r, 1) > 1e-3

def erode(m, r):
    return box(box(m.astype(np.float32), r, 0), r, 1) > 1 - 1e-3

def edt(m, T=48):
    """Euclidean distance (px) to the nearest True pixel of m, truncated at T."""
    h, w = m.shape
    big = 1e6
    # 1D column distance via forward/backward accumulate
    idx = np.arange(h)[:, None].astype(np.float64)
    last = np.where(m, idx, -big); last = np.maximum.accumulate(last, axis=0)
    nxt = np.where(m, idx, big); nxt = np.minimum.accumulate(nxt[::-1], axis=0)[::-1]
    g = np.minimum(idx - last, nxt - idx); g = np.minimum(g, T + 1)
    g2 = g * g
    D = g2.copy()
    for k in range(1, T + 1):
        D[:, k:] = np.minimum(D[:, k:], g2[:, :-k] + k * k)
        D[:, :-k] = np.minimum(D[:, :-k], g2[:, k:] + k * k)
    return np.minimum(np.sqrt(D), T).astype(np.float32)

def thin(m, maxit=60):
    """Zhang-Suen thinning (vectorised)."""
    m = np.pad(m.astype(bool), 1)
    for _ in range(maxit):
        changed = False
        for step in (0, 1):
            P = m
            p2, p3, p4 = np.roll(P, 1, 0), np.roll(np.roll(P, 1, 0), -1, 1), np.roll(P, -1, 1)
            p5, p6, p7 = np.roll(np.roll(P, -1, 0), -1, 1), np.roll(P, -1, 0), np.roll(np.roll(P, -1, 0), 1, 1)
            p8, p9 = np.roll(P, 1, 1), np.roll(np.roll(P, 1, 0), 1, 1)
            nb = [p2, p3, p4, p5, p6, p7, p8, p9]
            B = sum(x.astype(np.int8) for x in nb)
            A = sum(((~nb[k]) & nb[(k + 1) % 8]).astype(np.int8) for k in range(8))
            if step == 0: c = ~(p2 & p4 & p6) & ~(p4 & p6 & p8)
            else: c = ~(p2 & p4 & p8) & ~(p2 & p6 & p8)
            rem = P & (B >= 2) & (B <= 6) & (A == 1) & c
            if rem.any(): m = m & ~rem; changed = True
        if not changed: break
    return m[1:-1, 1:-1]

def label_sizes(m):
    """Connected components (8-conn) by iterative min-label propagation; returns label image and sizes."""
    h, w = m.shape
    lab = np.where(m, np.arange(h * w).reshape(h, w) + 1, 0).astype(np.int64)
    BIG = h * w + 10
    for _ in range(4000):
        l = np.where(m, lab, BIG)
        nb = l.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    nb = np.minimum(nb, np.roll(np.roll(l, dy, 0), dx, 1))
        new = np.where(m, nb, 0)
        if (new == lab).all(): break
        lab = new
    u, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True)
    sizes = cnt[inv].reshape(h, w); sizes[lab == 0] = 0
    return lab, sizes

# ---------------------------------------------------------------- stage: evidence
def tower_mask(a):
    """Tower silhouette from slab-stripe texture (vertical-gradient energy): the wall is smooth."""
    L = a.mean(2)
    E = blur(np.abs(np.diff(L, axis=0, prepend=L[:1])), 5)
    tex = E > 0.010
    h, w = tex.shape
    colsum = box(tex[: int(h * 0.55)].sum(0).astype(np.float32)[None], 60, 1)[0]
    cx = int(np.argmax(colsum))
    sil = np.zeros_like(tex); ext = np.full((h, 2), -1)
    for y in range(h):
        xs = np.nonzero(tex[y, max(0, cx - 450):cx + 450])[0] + max(0, cx - 450)
        if len(xs) < 20: continue
        gaps = np.nonzero(np.diff(xs) > 25)[0]
        segs = [sg for sg in np.split(xs, gaps + 1) if len(sg) > 10]
        if not segs: continue
        # the segment containing (or nearest to) the centre column
        best = min(segs, key=lambda sg: 0 if sg[0] <= cx <= sg[-1] else min(abs(sg[0] - cx), abs(sg[-1] - cx)))
        if not (best[0] - 40 <= cx <= best[-1] + 40): continue
        sil[y, best[0]:best[-1] + 1] = True; ext[y] = (best[0], best[-1])
    return sil, ext, cx

def tower_rows(ext):
    """First row of the full-width tower top and the podium-top row (first width jump below)."""
    wd = (ext[:, 1] - ext[:, 0]).astype(float); wd[ext[:, 0] < 0] = 0
    med = np.median(wd[wd > 60])
    top = int(np.argmax(wd > 0.6 * med))
    sm = np.convolve(wd, np.ones(9) / 9, 'same')
    pod = top + 400 + int(np.argmax((sm[top + 400:] > med * 1.25) | (sm[top + 400:] < 20)))
    return top, pod, med

def strap_evidence(a, sil):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = (r + g + b) / 3
    chroma = (r - b) / (lum + 0.03)
    warm = np.clip((chroma - 0.28) / 0.14, 0, 1) * np.clip((lum - 0.06) / 0.05, 0, 1)
    ws = blur(warm, 1.2)
    # ridge (line) detector: Hessian of the smoothed warmth, scale ~ strap half-width
    H = blur(warm, 2.5)
    gy, gx = np.gradient(H)
    hyy, hyx = np.gradient(gy); hxy, hxx = np.gradient(gx)
    tr, det = hxx + hyy, hxx * hyy - hxy * hyx
    disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    l1 = tr / 2 - disc                                   # most negative eigenvalue (across the ridge)
    ridge = np.clip(-l1 / 0.02, 0, 1)
    # eigenvector of l1 = direction ACROSS the line; line direction is perpendicular to it
    vx, vy = hxy, l1 - hxx                                  # (hxx - l1) vx + hxy vy = 0
    nrm = np.hypot(vx, vy) + 1e-9; vx, vy = vx / nrm, vy / nrm
    # line direction = (-vy, vx); horizontal line <=> across-vector vertical (|vy| ~ 1)
    ang = np.degrees(np.arcsin(np.clip(np.abs(vx), 0, 1)))   # angle of the LINE from horizontal
    orient = np.clip((ang - 18) / 14, 0, 1)
    # structure-tensor coherence at a larger scale, also rejects horizontal bands (slab glow)
    Jxx, Jyy, Jxy = blur(gx * gx, 6), blur(gy * gy, 6), blur(gx * gy, 6)
    th = 0.5 * np.degrees(np.arctan2(2 * Jxy, Jxx - Jyy))    # gradient direction
    lang = np.abs(((th + 90) + 90) % 180 - 90)              # line direction from horizontal 0..90
    orient2 = np.clip((lang - 15) / 15, 0, 1)
    inside = blur(dilate(sil, 6).astype(np.float32), 2)
    # terrace / lit-floor band: rows where much of the tower width is warm and bright
    rowwarm = (warm * sil).sum(1) / np.maximum(sil.sum(1), 1)
    band = np.zeros(a.shape[0], np.float32)       # terrace band is masked by projection (terrace_mask)
    P = ws * ridge * np.maximum(orient * orient2, 0.0) * inside * (1 - band)[:, None]
    return P.astype(np.float32), dict(warm=warm, ridge=ridge, orient=orient * orient2, band=band)

def recess_np(x, y):
    sm = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    return np.maximum(7.0 * sm((y - 6) / 8), np.where(x < 0, 4.5 * sm((y - 2) / 6), 0.0))

def terrace_mask(p, pad=10):
    """Image mask of the open sky-terrace band (floors TER..SKY where the glass is set back), dilated."""
    t = np.linspace(0, 2 * np.pi, 400)
    m = np.zeros((FH, FW), bool)
    for f in np.linspace(TER_FLOOR - 0.3, SKY_FLOOR + 0.3, 16):
        x, y, nx, ny = plan_pt(t, f / FLOORS)
        z = base_z + f * FLOOR_H
        P = np.stack([x, y, z + shear(y, z)], 1)
        keep = recess_np(x, y) > 0.5
        uv, _ = project(p, P[keep]); uv = np.round(uv).astype(int)
        ok = (uv[:, 0] >= 0) & (uv[:, 0] < FW) & (uv[:, 1] >= 0) & (uv[:, 1] < FH)
        m[uv[ok, 1], uv[ok, 0]] = True
    return dilate(m, pad)

CAMS = None
def load_cams(name='cams.json'):
    d = json.load(open(os.path.join(WORK, name)))
    return {int(k): np.array(v) for k, v in d['cams'].items()}

def stage_evidence(idx=None):
    global CAMS
    if os.path.exists(os.path.join(WORK, 'cams.json')): CAMS = load_cams()
    os.makedirs(DOCS, exist_ok=True); os.makedirs(os.path.join(WORK, 'ev'), exist_ok=True)
    for i in (idx or range(41)):
        a = frame(i)
        sil, ext, cx = tower_mask(a)
        # tower rows only: from the first row with a wide span to the podium top (width jump)
        P, dbg = strap_evidence(a, sil)
        if CAMS is not None: P *= ~terrace_mask(CAMS[i])
        # restrict to the tower above the podium: podium top = first row (from top) where the width jumps
        top, pod, med = tower_rows(ext)
        P[:max(0, top - 60)] = 0; P[pod - 10:] = 0
        mk = P > 0.25
        mk &= box(box(mk.astype(np.float32), 9, 0), 9, 1) * 361 >= 45     # drop specks (cheap blob-size filter)
        sk = thin(mk)
        D = edt(sk)
        np.savez_compressed(os.path.join(WORK, 'ev', f'e{i:02d}.npz'), P=P.astype(np.float16), sk=sk, D=D.astype(np.float16),
                            sil=sil, ext=ext, top=top, pod=pod)
        vis = a * 0.45
        vis[..., 0] += P * 0.8; vis[..., 1] += P * 0.5
        vis[sk] = (0, 1, 1)
        vis[np.arange(FH), np.clip(ext[:, 0], 0, FW - 1)] = (0, 1, 0)
        vis[np.arange(FH), np.clip(ext[:, 1], 0, FW - 1)] = (0, 1, 0)
        vis[top] = (1, 0, 1); vis[pod] = (1, 0, 1)
        write_img(os.path.join(DOCS, f'evid_{i:02d}.jpg'), vis[::2, ::2] if False else vis)
        print('evidence', i, 'top', top, 'pod', pod, 'skel px', int(sk.sum()), flush=True)


# ---------------------------------------------------------------- stage: cameras
def outline_pts(nt=160):
    """Slab-edge rings (every floor) as 3D points, with floor index."""
    t = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    P = []
    for f in range(1, FLOORS + 1):
        x, y, _, _ = plan_pt(t, f / FLOORS)
        z = base_z + f * FLOOR_H
        P.append(np.stack([x, y, z + shear(y, z)], 1))
    return np.concatenate(P)

OUTLINE = None
def sil_residual(p, obs, scale=0.5, binh=6):
    """obs: dict(top, pod, ext). Residual of model silhouette vs image silhouette per row bin."""
    global OUTLINE
    if OUTLINE is None: OUTLINE = outline_pts()
    uv, z = project(p, OUTLINE, scale)
    top, pod, ext = obs['top'], obs['pod'], obs['ext']
    U = uv[:, 0].reshape(FLOORS, -1); V = uv[:, 1].reshape(FLOORS, -1)
    il, ir = U.argmin(1), U.argmax(1); k = np.arange(FLOORS)
    vl, ul, vr, ur = V[k, il], U[k, il], V[k, ir], U[k, ir]       # per-floor extreme points (v decreasing with floor)
    rows = np.arange(top + 3, pod - 25, binh)
    iL, iR = ext[rows, 0].astype(float), ext[rows, 1].astype(float)
    mL = np.interp(rows, vl[::-1], ul[::-1], left=np.nan, right=np.nan)
    mR = np.interp(rows, vr[::-1], ur[::-1], left=np.nan, right=np.nan)
    valid = (iL >= 0) & np.isfinite(mL) & np.isfinite(mR)
    res = np.concatenate([np.where(valid, mL - iL, 0), np.where(valid, mR - iR, 0)])
    vmin = V.min() if (z > 0).all() else -1e4
    # podium top ~ the tower footprint ring at the podium roof (front-most point)
    uvb, _ = project(p, PODRING, scale)
    res = np.concatenate([res, [ANCW * (vmin - top), ANCW * (uvb[:, 1].max() - pod)], [200.0 * max(0, abs(p[4]) - 0.6)]])
    return huber(res, 15.0)

ANCW = float(os.environ.get('ANCW', 3.0))
def huber(r, c):
    a = np.abs(r)
    return np.where(a <= c, r, np.sign(r) * np.sqrt(np.maximum(2 * c * a - c * c, 0)))

_tp = np.linspace(0, 2 * np.pi, 120, endpoint=False)
_x, _y, _, _ = plan_pt(_tp, 0.0, -BALCONY)
PODRING = np.stack([_x, _y, np.full_like(_x, PODIUM_H)], 1)

def lookat(C, T, f):
    C, T = np.asarray(C, float), np.asarray(T, float); dv = T - C
    return np.r_[C, math.atan2(dv[1], dv[0]), math.atan2(dv[2], math.hypot(dv[0], dv[1])), 0.0, f]

def lm(fun, p, mask=None, iters=60, lam=1e-2, steps=None):
    p = np.array(p, float); e = fun(p)
    idx = np.arange(len(p)) if mask is None else np.nonzero(mask)[0]
    steps = steps if steps is not None else np.where(np.arange(len(p)) < 3, 0.05, np.where(np.arange(len(p)) < 6, 1e-4, 1.0))
    for _ in range(iters):
        J = np.zeros((e.size, len(idx)))
        for j, k in enumerate(idx):
            q = p.copy(); q[k] += steps[k]; J[:, j] = (fun(q) - e) / steps[k]
        A = J.T @ J; g = J.T @ e
        improved = False
        for _ in range(8):
            st = np.linalg.solve(A + lam * (np.diag(np.diag(A)) + 1e-6 * np.eye(len(idx))), -g)
            q = p.copy(); q[idx] += st; e2 = fun(q)
            if e2 @ e2 < e @ e:
                p, e, lam, improved = q, e2, lam * 0.3, True; break
            lam *= 5
        if not improved or lam > 1e9: break
    return p, e

def load_obs(i):
    d = np.load(os.path.join(WORK, 'ev', f'e{i:02d}.npz'))
    return {k: d[k] for k in d.files}

def orbit_cam(o, F):
    phi, R, h, tx, ty, tz, roll = o
    p = lookat((R * math.cos(phi), R * math.sin(phi), h), (tx, ty, tz), F); p[5] = roll
    return p

def glob_orbit(g, t):
    s = t / 10.0
    phi = g[0] + g[1] * s + g[2] * s * s + g[3] * s ** 3
    return np.r_[phi, g[4] + g[5] * s, g[6] + g[7] * s, g[8], g[9], g[10] + g[11] * s, g[12] + g[13] * s]

def groove_obs(a, ext, top, pod):
    """Column of the dark north-end groove between the two lobes (upper tower), or None."""
    y0, y1 = top + 40, top + int(0.35 * (pod - top))
    L = a.mean(2)[y0:y1]
    l0, l1 = int(np.median(ext[y0:y1, 0])), int(np.median(ext[y0:y1, 1]))
    prof = blur(L.mean(0)[None].repeat(3, 0), 2)[1]
    seg = prof[l0 + 20:l1 - 20]; u = l0 + 20 + int(np.argmin(seg))
    depth = float(np.median(seg) - seg.min())
    return dict(u=u, v=(y0 + y1) / 2, depth=depth)

def groove_res(p, g, scale=0.5):
    z = np.linspace(0.45, 0.95, 12); x, y, _, _ = plan_pt(np.full(12, np.pi / 2), z)
    zz = base_z + z * FLOORS * FLOOR_H
    uv, _ = project(p, np.stack([x, y, zz + shear(y, zz)], 1), scale)
    u = np.interp(g['v'], uv[::-1, 1], uv[::-1, 0])
    return np.array([4.0 * (u - g['u'])])

def slab_lines(a, sil):
    """Bright thin horizontal slab-nose lines inside the tower (DT image, truncated at 10 px)."""
    L = blur(a.mean(2), 0.8)
    r, b = a[..., 0], a[..., 2]
    chroma = (r - b) / (a.mean(2) + 0.03)
    up, dn = np.roll(L, 3, 0), np.roll(L, -3, 0)
    ridge = (L - 0.5 * (up + dn) > 0.03) & (L >= np.roll(L, 1, 0)) & (L >= np.roll(L, -1, 0)) & (chroma < 0.3)
    m = ridge & erode(sil, 6)
    return edt(m, 10)

_SLABPTS = {}
def slab_pts(step=1, nt=90):
    if step not in _SLABPTS:
        t = np.linspace(0, 2 * np.pi, nt, endpoint=False); P, Nn = [], []
        for f in range(1, FLOORS + 1, step):
            if TER_FLOOR <= f <= SKY_FLOOR: continue
            x, y, nx, ny = plan_pt(t, f / FLOORS)
            z = base_z + f * FLOOR_H
            P.append(np.stack([x, y, np.full_like(x, z) + shear(y, z)], 1)); Nn.append(np.stack([nx, ny], 1))
        _SLABPTS[step] = (np.concatenate(P), np.concatenate(Nn))
    return _SLABPTS[step]

def slab_res(p, D, step=2, w=0.5):
    P, n = slab_pts(step)
    C = np.asarray(p[:3]); vv = C - P
    cosv = (n[:, 0] * vv[:, 0] + n[:, 1] * vv[:, 1]) / np.linalg.norm(vv, axis=1)
    wv = np.clip((cosv - 0.3) / 0.15, 0, 1)
    uv, z = project(p, P)
    return w * wv * bilinear(D, uv)

def get_slabD(i):
    f = os.path.join(WORK, 'ev', f'slab{i:02d}.npy')
    if os.path.exists(f): return np.load(f)
    a = frame(i); sil, ext, cx = tower_mask(a); D = slab_lines(a, sil); np.save(f, D.astype(np.float32)); return D

SLABW = float(os.environ.get('SLABW', '0.6'))
def stage_orbit():
    """Smooth global orbit fitted to the tower silhouette of the TRAINING frames only."""
    obs = {}
    for i in range(41):
        a = frame(i); sil, ext, cx = tower_mask(a); top, pod, med = tower_rows(ext)
        obs[i] = dict(ext=ext, top=top, pod=pod, slabD=get_slabD(i))
        gr = groove_obs(a, ext, top, pod)
        if i <= 10 and gr['depth'] > 0.08: obs[i]['groove'] = gr
    best = None
    for F in [int(x) for x in os.environ.get('FOCALS', '3000,3700,4500,5500').split(',')]:
        def fun(g):
            out = []
            for i in TRAIN:
                pc = orbit_cam(glob_orbit(g, TIMES[i]), F)
                out.append(sil_residual(pc, obs[i]))
                if 'groove' in obs[i]: out.append(huber(groove_res(pc, obs[i]['groove']), 15.0))
                if SLABW: out.append(slab_res(pc, obs[i]['slabD'], 3, SLABW))
            return np.concatenate(out)
        g0 = np.r_[math.radians(108), math.radians(100), 0, 0, float(os.environ.get("R0", 340)) * F / 3700, 0, float(os.environ.get("H0", 60)), 0, 0, 0, float(os.environ.get("TZ0", 75)), 0, 0, 0]
        if os.environ.get('INIT_FROM'):
            g0 = np.array(json.load(open(os.path.join(WORK, os.environ['INIT_FROM'])))['orbit_params'])
        steps = np.array([2e-3] * 4 + [0.5, 0.5, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 1e-3, 1e-3])
        g, e = lm(fun, g0, iters=80, steps=steps)
        rms = float(np.sqrt(e @ e / len(e)))
        print('F', F, 'rms', round(rms, 2), 'phi0/phi10', round(math.degrees(glob_orbit(g, 0)[0]), 1), round(math.degrees(glob_orbit(g, 10)[0]), 1), np.round(g, 3).tolist(), flush=True)
        if best is None or rms < best[0]: best = (rms, F, g)
    rms, F, g = best
    cams = {i: orbit_cam(glob_orbit(g, TIMES[i]), F) for i in range(41)}
    per = {i: float(np.sqrt(np.mean(sil_residual(cams[i], obs[i]) ** 2))) for i in range(41)}
    json.dump(dict(focal_fullres=F, W=FULL_W, H=FULL_H, times=TIMES, orbit_params=list(map(float, g)), sil_rms_px_halfres=per,
                   cams={str(i): list(map(float, cams[i])) for i in cams},
                   obs={str(i): dict(top=int(obs[i]['top']), pod=int(obs[i]['pod']), groove=obs[i].get('groove')) for i in obs}),
              open(os.path.join(WORK, 'cams_orbit.json'), 'w'), indent=1)
    for i in (0, 12, 20, 28, 40):
        img = frame(i) * 0.7
        uv, _ = project(cams[i], outline_pts(), 0.5); draw_pts(img, uv, (0, 1, 0), 0)
        e = obs[i]['ext']; ok = e[:, 0] >= 0
        draw_pts(img, np.stack([e[ok, 0], np.nonzero(ok)[0]], 1).astype(float), (1, 0, 1), 0)
        draw_pts(img, np.stack([e[ok, 1], np.nonzero(ok)[0]], 1).astype(float), (1, 0, 1), 0)
        write_img(os.path.join(WORK, f'orb_{i:02d}.jpg'), img[100:1400, 200:900])

def stage_cams():
    obs = {}
    for i in range(41):
        a = frame(i); sil, ext, cx = tower_mask(a); top, pod, med = tower_rows(ext)
        obs[i] = dict(ext=ext, top=top, pod=pod)
    def solve_all(F, verbose=False):
        cams, orb, tot = {}, {}, 0
        prev = None
        steps = np.array([2e-3, 0.5, 0.3, 0.3, 0.3, 0.3, 1e-3])
        for i in range(41):
            fun = lambda o: sil_residual(orbit_cam(o, F), obs[i])
            grid = np.radians(np.arange(70, 210, 4)) if prev is None else prev[0] + np.radians(np.arange(-10, 11, 2))
            best = None
            for phi in grid:
                o0 = np.r_[phi, (prev[1:] if prev is not None else [340, 60, 0, 0, 115, 0])]
                o, e = lm(fun, o0, mask=[0, 1, 1, 1, 1, 1, 1], iters=10, steps=steps)
                if best is None or e @ e < best[1] @ best[1]: best = (o, e)
            o, e = lm(fun, best[0], iters=40, steps=steps)
            prev = o; orb[i] = o; cams[i] = orbit_cam(o, F); tot += float(e @ e)
            if verbose: print(i, 'phi', round(math.degrees(o[0]), 1), np.round(o[1:], 2).tolist(), 'rms', round(float(np.sqrt(e @ e / len(e))), 2), flush=True)
        return cams, tot, orb
    res = {}
    for F in [int(x) for x in os.environ.get('FOCALS', '3200,3700,4200,4800,5500').split(',')]:
        cams, tot, orb = solve_all(F); res[F] = (cams, tot); print('focal', F, 'cost', round(tot), flush=True)
    Fb = min(res, key=lambda k: res[k][1])
    cams, tot, orb = solve_all(Fb, verbose=True)
    json.dump(dict(focal_fullres=Fb, W=FULL_W, H=FULL_H, times=TIMES,
                   cams={str(i): list(map(float, cams[i])) for i in cams}, orbit={str(i): list(map(float, orb[i])) for i in orb},
                   obs={str(i): dict(top=int(obs[i]['top']), pod=int(obs[i]['pod'])) for i in obs}),
              open(os.path.join(WORK, 'cams_sil.json'), 'w'), indent=1)
    # overlay a few
    for i in (0, 10, 20, 30, 40):
        img = frame(i) * 0.7
        uv, _ = project(cams[i], outline_pts(), 0.5); draw_pts(img, uv, (0, 1, 0), 0)
        e = obs[i]['ext']; ok = e[:, 0] >= 0
        draw_pts(img, np.stack([e[ok, 0], np.nonzero(ok)[0]], 1).astype(float), (1, 0, 1), 0)
        draw_pts(img, np.stack([e[ok, 1], np.nonzero(ok)[0]], 1).astype(float), (1, 0, 1), 0)
        write_img(os.path.join(WORK, f'cam_{i:02d}.jpg'), img)



def stage_refine():
    """Per-frame 7-dof refinement (focal fixed) of the orbit cameras on silhouette (+ groove); every frame,
    since no ribbon pixels are involved. Then a light temporal smoothing."""
    d = json.load(open(os.path.join(WORK, 'cams_orbit.json')))
    F = d['focal_fullres']; g = np.array(d['orbit_params'])
    orb = {}
    for i in range(41):
        a = frame(i); sil, ext, cx = tower_mask(a); top, pod, med = tower_rows(ext)
        ob = dict(ext=ext, top=top, pod=pod); slabD = get_slabD(i)
        gr = d['obs'][str(i)].get('groove')
        def fun(o):
            pc = orbit_cam(o, F); r = [sil_residual(pc, ob)]
            if gr: r.append(huber(groove_res(pc, gr), 15.0))
            if SLABW: r.append(slab_res(pc, slabD, 1, SLABW))
            r.append((o - o0) * np.array([300, 0.3, 0.3, 0.3, 0.3, 0.3, 300]))   # weak prior to the orbit
            return np.concatenate(r)
        o0 = glob_orbit(g, TIMES[i])
        o, e = lm(fun, o0, iters=40, steps=np.array([2e-3, 0.5, 0.3, 0.3, 0.3, 0.3, 1e-3]))
        orb[i] = o
        print(i, 'dphi', round(math.degrees(o[0] - o0[0]), 2), 'dR', round(o[1] - o0[1], 1), 'dh', round(o[2] - o0[2], 1),
              'rms', round(float(np.sqrt(np.mean(sil_residual(orbit_cam(o, F), ob) ** 2))), 2), flush=True)
    O = np.array([orb[i] for i in range(41)])
    K = np.array([1, 2, 3, 2, 1], float); K /= K.sum()
    Os = np.array([np.convolve(np.pad(O[:, k], 2, mode='edge'), K, 'valid') for k in range(7)]).T
    cams = {i: orbit_cam(Os[i], F) for i in range(41)}
    json.dump(dict(focal_fullres=F, W=FULL_W, H=FULL_H, times=TIMES, orbit={str(i): list(map(float, Os[i])) for i in range(41)},
                   cams={str(i): list(map(float, cams[i])) for i in cams}), open(os.path.join(WORK, 'cams.json'), 'w'), indent=1)


# ---------------------------------------------------------------- stage: unwrap (multi-view fusion on the strap skin)
UT, UZ = 720, 432
UZ0, UZ1 = -0.02, 1.06
OUT0 = 0.9                     # strap centreline stand-off used for fusion (m beyond the slab envelope)

def skin_grid(out=OUT0):
    t = np.linspace(0, 2 * np.pi, UT, endpoint=False)
    z = np.linspace(UZ1, UZ0, UZ)                  # row 0 = top
    T, Z = np.meshgrid(t, z)
    P, n = surf(T.ravel(), Z.ravel(), out)
    return T, Z, P, n

def sample(img, uv):
    x = np.clip(np.round(uv[:, 0]).astype(int), 0, img.shape[1] - 1)
    y = np.clip(np.round(uv[:, 1]).astype(int), 0, img.shape[0] - 1)
    inside = (uv[:, 0] >= 0) & (uv[:, 0] < img.shape[1]) & (uv[:, 1] >= 0) & (uv[:, 1] < img.shape[0])
    return np.where(inside, img[y, x], 0), inside

def visible(p, P, n, cmin=0.2):
    C = np.asarray(p[:3]); v = C - P; v2 = v[:, :2]
    cosv = (n[:, 0] * v2[:, 0] + n[:, 1] * v2[:, 1]) / np.linalg.norm(v, axis=1)
    above = P[:, 2] > top_z + 1.0                     # above the roof: nothing in front (crown excepted)
    return (cosv > cmin) | above

def stage_unwrap(frames=None, cams=None, tag='train'):
    cams = cams or load_cams()
    frames = frames or TRAIN
    T, Z, P, n = skin_grid()
    S = np.zeros(len(P)); N = np.zeros(len(P)); M = []
    for i in frames:
        e = load_obs(i); Pm = e['P'].astype(np.float32)
        Pm = blur(Pm, 1.5) * 1.6
        uv, z = project(cams[i], P)
        val, ins = sample(Pm, uv)
        vis = visible(cams[i], P, n) & ins & (z > 0)
        S += val * vis; N += vis
    F = np.where(N >= 3, S / np.maximum(N, 1), 0).reshape(UZ, UT)
    np.savez_compressed(os.path.join(WORK, f'unwrap_{tag}.npz'), F=F, N=N.reshape(UZ, UT))
    img = np.repeat(np.clip(F / max(np.percentile(F, 99.5), 1e-3), 0, 1)[..., None], 3, 2)
    img[..., 2] = np.maximum(img[..., 2], (N.reshape(UZ, UT) < 3) * 0.25)
    # guides: terrace, roof, faces
    for zz in (TER, SKY, 1.0):
        img[int(round((UZ1 - zz) / (UZ1 - UZ0) * (UZ - 1)))] = (0.3, 0.3, 0.6)
    for tt in (0, np.pi / 2, np.pi, 1.5 * np.pi):
        img[:, int(tt / (2 * np.pi) * UT) % UT] = (0.6, 0.2, 0.2)
    write_img(os.path.join(DOCS, f'unwrap_{tag}.jpg'), np.kron(img, np.ones((2, 2, 1))))
    print('unwrap', tag, 'coverage', float((N >= 3).mean()))
    return F


# ---------------------------------------------------------------- strap curves
OUT_MIN = 0.30 + STRAP_T / 2 + 0.25   # strap back >= 0.30 m outside the slab-nose envelope (+0.25 m for curved noses, as keep_outside)

def catmull_np(C, n=12, closed=False):
    C = np.asarray(C, float)
    P = np.concatenate([C, C[:3]]) if closed else np.concatenate([C[:1], C, C[-1:]])
    u = (np.arange(n) / n)[:, None]
    out = []
    for k in range(len(P) - 3):
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    if not closed: out.append(P[-2][None])
    return np.concatenate(out)

def strap_samples(ctrl, out, n=12, closed=False):
    """ctrl: (K,2) (t, z01). Returns 3D points, plan normals, (t,z) samples."""
    tz = catmull_np(ctrl, n, closed)
    P, nr = surf(tz[:, 0], tz[:, 1], out)
    return P, nr, tz

def bilinear(img, uv):
    h, w = img.shape
    x = np.clip(uv[:, 0], 0, w - 1.001); y = np.clip(uv[:, 1], 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

CAM_BOUND = np.array([float(os.environ.get('CAM_BM', 2.0))] * 3 + [math.radians(float(os.environ.get('CAM_BDEG', 2.0)))] * 3)
def bound_delta(d):
    """Nuisance camera refinement limited to +-2 m / +-2 deg (smooth tanh bound)."""
    return CAM_BOUND * np.tanh(np.asarray(d) / CAM_BOUND)

def cam_delta(p, d):
    """Nuisance camera refinement: d = (dx, dy, dz [m], dyaw, dpitch, droll [rad])."""
    q = np.array(p, float); q[:6] += d; return q

# ---------------------------------------------------------------- trace strap chains on the unwrapped map
def nbrs8(m):
    c = np.zeros(m.shape, np.int8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx: c += np.roll(np.roll(m, dy, 0), dx, 1)
    return c

def components(m):
    lab, sz = label_sizes(m)
    out = {}
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs): out.setdefault(lab[y, x], []).append((y, x))
    return out

def order_path(pix, W):
    """Order the pixels of a thin open path (8-conn, horizontal wrap)."""
    S = set(pix)
    def nb(p):
        y, x = p
        return [((y + dy), (x + dx) % W) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and ((y + dy), (x + dx) % W) in S]
    ends = [p for p in pix if len(nb(p)) <= 1]
    start = ends[0] if ends else pix[0]
    path, seen = [start], {start}
    while True:
        cand = [q for q in nb(path[-1]) if q not in seen]
        if not cand: break
        # prefer 4-neighbours
        cand.sort(key=lambda q: abs(q[0] - path[-1][0]) + min(abs(q[1] - path[-1][1]), W - abs(q[1] - path[-1][1])))
        path.append(cand[0]); seen.add(cand[0])
    return path

def trace_chains(F, thr, min_len=25):
    """Skeleton the fused map, split at junctions, re-join edges straight through crossings."""
    H, W = F.shape
    sk = thin(np.pad(F > thr, ((0, 0), (8, 8)), mode='wrap'))[:, 8:-8]
    lab, sz = label_sizes(sk); sk &= sz >= 15
    c = nbrs8(sk)
    junc = sk & (c >= 3)
    jd = dilate(junc, 1) & sk
    edges = sk & ~jd
    comps = components(edges)
    E = []
    for k, pix in comps.items():
        if len(pix) < 6: continue
        E.append(np.array(order_path(pix, W), float))
    jcomp = components(jd)
    jcent = [np.mean(np.array(v, float), 0) for v in jcomp.values()]
    # endpoints of each edge, its outward direction
    def end_info(e, which):
        p = e[0] if which == 0 else e[-1]
        q = e[min(8, len(e) - 1)] if which == 0 else e[max(-9, -len(e))]
        d = p - q; d[1] = (d[1] + W / 2) % W - W / 2
        return p, d / (np.linalg.norm(d) + 1e-9)
    ends = []
    for ei, e in enumerate(E):
        for w in (0, 1):
            p, d = end_info(e, w)
            ends.append((ei, w, p, d))
    # attach endpoints to junction clusters
    links = {}
    for jc in jcent:
        near = []
        for (ei, w, p, d) in ends:
            dd = p - jc; dd[1] = (dd[1] + W / 2) % W - W / 2
            if np.linalg.norm(dd) < 5: near.append((ei, w, p, d))
        used = set()
        pairs = sorted(((float(a[3] @ b[3]), ia, ib) for ia, a in enumerate(near) for ib, b in enumerate(near) if ia < ib and a[0] != b[0]))
        for dot, ia, ib in pairs:
            if dot > -0.5 or ia in used or ib in used: continue     # straight through only (>120 deg)
            used |= {ia, ib}
            a, b = near[ia], near[ib]
            links[(a[0], a[1])] = (b[0], b[1]); links[(b[0], b[1])] = (a[0], a[1])
    # walk chains
    seen = set(); chains = []
    for ei in range(len(E)):
        if ei in seen: continue
        # go to one end of the chain
        cur, w = ei, 0; guard = 0
        while (cur, w) in links and guard < 100:
            nxt = links[(cur, w)]
            if nxt[0] == ei: break
            cur, w = nxt[0], 1 - nxt[1]; guard += 1
        # now walk from (cur, w) side outward the other way
        chain = []; c_, entry = cur, w; guard = 0
        while guard < 100:
            seen.add(c_)
            e = E[c_] if entry == 0 else E[c_][::-1]
            chain.append(e)
            exitk = (c_, 1 - entry)
            if exitk not in links: break
            n_, nw = links[exitk]
            if n_ in seen: break
            c_, entry = n_, nw; guard += 1
        pts = np.concatenate(chain)
        # unwrap t across the seam
        x = pts[:, 1].copy()
        for k in range(1, len(x)):
            x[k] = x[k - 1] + ((x[k] - x[k - 1] + W / 2) % W - W / 2)
        pts[:, 1] = x
        if len(pts) >= min_len: chains.append(pts)
    return chains, sk

def px_to_tz(pts):
    t = pts[:, 1] / UT * 2 * np.pi
    z = UZ1 - pts[:, 0] / (UZ - 1) * (UZ1 - UZ0)
    return np.stack([t, z], 1)

def resample(tz, step):
    """Resample a (t,z) polyline at ~step metres along the skin (t scaled by ~22 m radius, z by tower height)."""
    q = np.stack([tz[:, 0] * 22.0, tz[:, 1] * FLOORS * FLOOR_H], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = max(2, int(round(s[-1] / step)) + 1)
    si = np.linspace(0, s[-1], n)
    return np.stack([np.interp(si, s, tz[:, 0]), np.interp(si, s, tz[:, 1])], 1)

# ---------------------------------------------------------------- stage: joint fit
CAMREG = float(os.environ.get('CAMREG', 4.0))
ANCHOR_W = float(os.environ.get('ANCHOR_W', 0.0))
LINKW = float(os.environ.get('LINKW', 3.0))
SMOOTHW = float(os.environ.get('SMOOTHW', 0.6))
PRIORW = float(os.environ.get('PRIORW', 0.15))
NSEG = 8                       # curve samples per control-point segment
CAM_SIG = np.array([1.0, 1.0, 1.0, math.radians(1.0), math.radians(1.0), math.radians(1.0)])

class Problem:
    def __init__(self, straps, frames, cams, max_skel=700, cam_free=True):
        self.straps = straps                       # list of dict(name, ctrl (K,2), out, closed)
        for st_ in straps: st_.setdefault('ctrl0', np.array(st_['ctrl'], float).copy())
        self.frames = frames; self.cams0 = cams; self.cam_free = cam_free
        self.D, self.S, self.D2, self.S2 = {}, {}, {}, {}
        rng = np.random.default_rng(1)
        self.kind = [s_.get('kind', 'skin') for s_ in straps]
        for i in frames:
            e = load_obs(i)
            self.D[i] = e['D'].astype(np.float32)
            ys, xs = np.nonzero(e['sk'])
            pts = np.stack([xs, ys], 1).astype(float)
            if len(pts) > max_skel: pts = pts[rng.choice(len(pts), max_skel, replace=False)]
            self.S[i] = pts
            f2 = os.path.join(WORK, 'ev', f'f{i:02d}.npz')
            if 'free' in self.kind and os.path.exists(f2):
                e2 = np.load(f2); self.D2[i] = e2['D'].astype(np.float32)
                ys, xs = np.nonzero(e2['sk']); pts = np.stack([xs, ys], 1).astype(float)
                if len(pts) > max_skel: pts = pts[rng.choice(len(pts), max_skel, replace=False)]
                self.S2[i] = pts
            else:
                self.D2[i] = np.full_like(self.D[i], 0.0); self.S2[i] = np.zeros((0, 2))
        self.links = []
        self.anchor = {}
        if ANCHOR_W > 0:
            for i in frames:
                a = frame(i); sil, ext, cx = tower_mask(a); top, pod, med = tower_rows(ext)
                self.anchor[i] = (dict(ext=ext, top=top, pod=pod), get_slabD(i))
        self.layout()

    def anchor_block(self, x, i):
        if i not in self.anchor: return np.zeros(0)
        ob, sD = self.anchor[i]; pc = self.cam(x, i)
        return ANCHOR_W * np.r_[sil_residual(pc, ob), slab_res(pc, sD, 2, 0.6)]

    def layout(self):
        self.sl = []; k = 0
        for s in self.straps:
            n = s['ctrl'].size + 1; self.sl.append(slice(k, k + n)); k += n
        self.ncurve = k
        self.cl = {i: slice(k + 6 * j, k + 6 * j + 6) for j, i in enumerate(self.frames)}
        self.n = k + (6 * len(self.frames) if self.cam_free else 0)

    def pack(self, dc=None):
        x = np.zeros(self.n)
        for s, sl in zip(self.straps, self.sl): x[sl] = np.r_[s['ctrl'].ravel(), math.log(max(s['out'] - OUT_MIN, 1e-3))]
        if self.cam_free and dc is not None:
            for i in self.frames: x[self.cl[i]] = dc[i]
        return x

    def strap_of(self, x, si):
        v = x[self.sl[si]]; s = self.straps[si]
        return v[:-1].reshape(-1, 3 if self.kind[si] == 'free' else 2), OUT_MIN + math.exp(min(max(v[-1], -7.0), 1.5))

    def cam(self, x, i):
        return cam_delta(self.cams0[i], bound_delta(x[self.cl[i]])) if self.cam_free else self.cams0[i]

    def pts3d(self, x, si):
        ctrl, out = self.strap_of(x, si)
        if self.kind[si] == 'free':
            P = catmull_np(ctrl, NSEG, self.straps[si].get('closed', False))
            r = np.stack([P[:, 0], P[:, 1] - np.clip(P[:, 1], -12, 12)], 1)
            nr = r / (np.linalg.norm(r, axis=1, keepdims=True) + 1e-9)
            return P, nr
        P, nr, tz = strap_samples(ctrl, out, NSEG, self.straps[si].get('closed', False))
        return P, nr

    def proj(self, x, si, i):
        P, nr = self.pts3d(x, si)
        p = self.cam(x, i)
        uv, z = project(p, P)
        if self.kind[si] == 'free':
            return uv, (visible(p, P, nr, 0.0) | (P[:, 2] > top_z + 0.3)) & (z > 0)
        return uv, visible(p, P, nr, 0.15) & (z > 0)

    def assign(self, x, cut=float(os.environ.get('ASSIGN_CUT', 18))):
        """Visibility + skeleton->curve correspondences (fixed during an inner LM run)."""
        self.vis, self.pairs = {}, {}
        for i in self.frames:
            allp = []
            for si in range(len(self.straps)):
                uv, v = self.proj(x, si, i); self.vis[(si, i)] = v
                k = np.nonzero(v)[0]; allp.append(np.c_[np.full(len(k), si), k, uv[k]])
            Aall = np.concatenate(allp) if allp else np.zeros((0, 4))
            prs = {}
            for kind, S in (('skin', self.S[i]), ('free', self.S2[i])):
                A = Aall[[self.kind[int(q)] == kind for q in Aall[:, 0]]] if len(Aall) else Aall
                if not (len(A) and len(S)): continue
                d2 = ((S[:, None, :] - A[None, :, 2:]) ** 2).sum(-1)
                j = d2.argmin(1); dmin = np.sqrt(d2[np.arange(len(S)), j])
                for q in np.nonzero(dmin < cut)[0]:
                    si, k = int(A[j[q], 0]), int(A[j[q], 1])
                    prs.setdefault(si, []).append((k, q))
            for si in range(len(self.straps)):
                pr = np.array(prs.get(si, []), int).reshape(-1, 2)
                self.pairs[(si, i)] = pr

    def res_block(self, x, si, i):
        uv, _ = self.proj(x, si, i)
        v = self.vis[(si, i)]
        free = self.kind[si] == 'free'
        D, S = (self.D2[i], self.S2[i]) if free else (self.D[i], self.S[i])
        a = bilinear(D, uv[v]) if v.any() else np.zeros(0)
        pr = self.pairs[(si, i)]
        b = (uv[pr[:, 0]] - S[pr[:, 1]]).ravel() if len(pr) else np.zeros(0)
        return np.r_[0.7 * a, b]

    def reg(self, x):
        r = []
        for si in range(len(self.straps)):
            ctrl, out = self.strap_of(x, si)
            if self.kind[si] == 'free':
                q = ctrl; q0 = self.straps[si]['ctrl0']
                qq = np.concatenate([q[-1:], q, q[:1]]) if self.straps[si].get('closed') else q
                if len(qq) >= 3: r.append(SMOOTHW * 1.5 * (qq[2:] - 2 * qq[1:-1] + qq[:-2]).ravel())
                r.append(PRIORW * (q - q0).ravel())
                r.append([2.0 * (out - 0.8)])
                continue
            q = np.stack([ctrl[:, 0] * 22.0, ctrl[:, 1] * FLOORS * FLOOR_H], 1)
            if len(q) >= 3: r.append(SMOOTHW * (q[2:] - 2 * q[1:-1] + q[:-2]).ravel())
            q0 = self.straps[si]['ctrl0']; q0 = np.stack([q0[:, 0] * 22.0, q0[:, 1] * FLOORS * FLOOR_H], 1)
            r.append(PRIORW * (q - q0).ravel())
            r.append([2.0 * (out - 0.8)])
            # stay on the faces the video sees (t in [0.6, 1.62] pi): beyond it there is no evidence to hold the curve
            r.append(50.0 * (np.maximum(0, ctrl[:, 0] - 1.62 * np.pi) + np.maximum(0, 0.6 * np.pi - ctrl[:, 0])) * 22.0)
        for (a, ea, b, eb) in self.links:
            Pa, _ = self.pts3d(x, a); Pb, _ = self.pts3d(x, b)
            pa = Pa[0] if ea == 'start' else Pa[-1]
            if eb == 'nearest': pb = Pb[np.argmin(((Pb - pa) ** 2).sum(1))]
            else: pb = Pb[0] if eb == 'start' else Pb[-1]
            r.append(LINKW * (pa - pb))
        if self.cam_free:
            for i in self.frames: r.append(CAMREG * x[self.cl[i]] / CAM_SIG)
        return np.concatenate(r)

    def residual(self, x):
        return np.concatenate([self.res_block(x, si, i) for si in range(len(self.straps)) for i in self.frames]
                              + [self.anchor_block(x, i) for i in self.frames] + [self.reg(x)])

    def jacobian(self, x, r0):
        blocks = [(si, i) for si in range(len(self.straps)) for i in self.frames]
        sizes = [len(self.res_block(x, si, i)) for si, i in blocks]
        asz = [len(self.anchor_block(x, i)) for i in self.frames]
        aoff = np.r_[0, np.cumsum(asz)] + sum(sizes)
        offs = np.r_[0, np.cumsum(sizes)]; nd = offs[-1]
        J = np.zeros((len(r0), self.n), np.float32)
        h_c = 1e-3
        for si in range(len(self.straps)):
            if self.straps[si].get('fixed'): continue
            for k in range(self.sl[si].start, self.sl[si].stop):
                xx = x.copy(); h = h_c if k < self.sl[si].stop - 1 else 1e-2; xx[k] += h
                for bi, (sj, i) in enumerate(blocks):
                    if sj != si: continue
                    J[offs[bi]:offs[bi + 1], k] = (self.res_block(xx, si, i) - r0[offs[bi]:offs[bi + 1]]) / h
        if self.cam_free:
            hs = np.array([0.05, 0.05, 0.05, 2e-4, 2e-4, 2e-4])
            for i in self.frames:
                for c in range(6):
                    k = self.cl[i].start + c; xx = x.copy(); xx[k] += hs[c]
                    for bi, (sj, ii) in enumerate(blocks):
                        if ii != i: continue
                        J[offs[bi]:offs[bi + 1], k] = (self.res_block(xx, sj, i) - r0[offs[bi]:offs[bi + 1]]) / hs[c]
                    fi = self.frames.index(i)
                    if asz[fi]: J[aoff[fi]:aoff[fi + 1], k] = (self.anchor_block(xx, i) - r0[aoff[fi]:aoff[fi + 1]]) / hs[c]
        # regulariser part numerically (cheap)
        nd = aoff[-1]; rr0 = r0[nd:]
        for k in range(self.n):
            xx = x.copy(); xx[k] += 1e-3
            J[nd:, k] = (self.reg(xx) - rr0) / 1e-3
        return J

    def solve(self, x, outer=6, inner=4, huber_c=6.0, log=None):
        lam = 1e-2
        for o in range(outer):
            self.assign(x)
            for it in range(inner):
                r = self.residual(x)
                w = np.where(np.abs(r) <= huber_c, 1.0, huber_c / np.maximum(np.abs(r), 1e-9))
                sw = np.sqrt(w)
                J = self.jacobian(x, r)
                Jw = J * sw[:, None]; rw = r * sw
                A = (Jw.T @ Jw).astype(np.float64); g = (Jw.T @ rw).astype(np.float64)
                cost0 = float(np.sum(w * r * r))
                for _ in range(8):
                    st = np.linalg.solve(A + lam * (np.diag(np.diag(A)) + 1e-6 * np.eye(len(x))), -g)
                    xn = x + st; rn = self.residual(xn)
                    wn = np.where(np.abs(rn) <= huber_c, 1.0, huber_c / np.maximum(np.abs(rn), 1e-9))
                    cn = float(np.sum(np.where(np.abs(rn) <= huber_c, rn * rn, 2 * huber_c * np.abs(rn) - huber_c ** 2)))
                    c0 = float(np.sum(np.where(np.abs(r) <= huber_c, r * r, 2 * huber_c * np.abs(r) - huber_c ** 2)))
                    if cn < c0: x, lam = xn, lam * 0.3; break
                    lam *= 6
                if log: log(o, it, c0, cn, lam)
        return x


# ---------------------------------------------------------------- initial topology (video unwrap, see docs/ribbons/unwrap_train.jpg)
# Polylines read off the fused unwrap (display px of unwrap_train.jpg: 2x map px; x -> plan angle t, y -> height).
INIT_DISPLAY = {
    'V_W_upper':   [(722, 65), (800, 170), (880, 240), (960, 290), (1040, 330), (1076, 380)],
    'V_NW_upper':  [(722, 65), (680, 150), (640, 235), (600, 320)],
    'V_W_vee':     [(480, 440), (600, 500), (720, 600), (800, 680), (870, 728), (960, 690), (1030, 655),
                    (1076, 560), (1080, 420), (1076, 250), (1050, 110)],
    'V_W_mid':     [(735, 465), (800, 540), (900, 600), (1000, 640), (1032, 652)],
    'V_SW_lower':  [(872, 732), (882, 790), (892, 850), (898, 866)],
    'V_NW_lower':  [(480, 440), (540, 540), (585, 680), (605, 840)],
}

def disp_to_tz(pts):
    a = np.asarray(pts, float) / 2.0
    return np.stack([a[:, 0] / UT * 2 * np.pi, UZ1 - a[:, 1] / (UZ - 1) * (UZ1 - UZ0)], 1)

def init_straps(step=9.0):
    out = []
    for name, pts in INIT_DISPLAY.items():
        tz = resample(disp_to_tz(pts), step)
        out.append(dict(name=name, ctrl=tz, out=0.9, closed=False, tier='video'))
    return out

def strap_pts(s, ns=10):
    """3D samples + plan normals of a saved strap (skin: (t, z) control points; free: xyz control points)."""
    if s.get('kind', 'skin') == 'free':
        P = catmull_np(np.asarray(s['ctrl'], float), ns, s.get('closed', False))
        r = np.stack([P[:, 0], P[:, 1] - np.clip(P[:, 1], -12, 12)], 1)
        return P, r / (np.linalg.norm(r, axis=1, keepdims=True) + 1e-9), None
    return strap_samples(np.asarray(s['ctrl'], float), s['out'], ns, s.get('closed', False))

def strap_vis(s, cam, P, nr, cmin):
    if s.get('kind', 'skin') == 'free':
        return visible(cam, P, nr, 0.0) | (P[:, 2] > top_z + 0.3)
    return visible(cam, P, nr, cmin)

def overlay_straps(img, straps, cam, col=(0, 1, 1), r=1, vis_only=True):
    for s in straps:
        P, nr, tz = strap_pts(s, 10)
        uv, z = project(cam, P)
        v = strap_vis(s, cam, P, nr, 0.15) & (z > 0) if vis_only else np.ones(len(P), bool)
        # draw visible runs
        idx = np.nonzero(v)[0]
        if len(idx) < 2: continue
        runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
        for rr in runs:
            if len(rr) > 1: draw_poly(img, uv[rr], col, r)
    return img

def stage_initview():
    cams = load_cams(); st = init_straps(); outs = []
    for i in (5, 20, 30, 39):
        img = frame(i) * 0.6; e = load_obs(i); img[e['sk']] = (1, 0.6, 0)
        overlay_straps(img, st, cams[i])
        outs.append(img[150:1300, 250:850])
    write_img(os.path.join(DOCS, 'init_overlay.jpg'), np.concatenate(outs, 1))



def cam_file():
    """Camera source: env CAMFILE (json in the cams.json format, in WORK or absolute), default WORK/cams.json."""
    return os.environ.get('CAMFILE', 'cams.json')

def save_fit(path, prob, x, extra=None):
    st = []
    for si, s in enumerate(prob.straps):
        ctrl, out = prob.strap_of(x, si)
        st.append(dict(name=s['name'], ctrl=ctrl.tolist(), out=float(out), closed=s.get('closed', False), tier=s.get('tier', 'video'), kind=s.get('kind', 'skin')))
    dc = {str(i): bound_delta(x[prob.cl[i]]).tolist() for i in prob.frames} if prob.cam_free else {}
    d = dict(straps=st, cam_delta=dc, camfile=cam_file()); d.update(extra or {})
    json.dump(d, open(path, 'w'), indent=1)

def load_fit(path):
    d = json.load(open(path))
    st = [dict(s, ctrl=np.array(s['ctrl'])) for s in d['straps']]
    dc = {int(k): np.array(v) for k, v in d.get('cam_delta', {}).items()}
    return st, dc, d

def crown_loop_init(n=12):
    CX, CY, CZ = -14.0, -HALF_LONG * float(belly(1.0)) + 1.0, top_z + 7.0
    CRX, CRY, CT = 8.5, 6.5, 0.85
    out = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        ca = math.cos(a); x = CRX * ca * (1 + 0.12 * max(0.0, ca)); y = CRY * math.sin(a)
        out.append([CX + x, CY + y * math.cos(CT), CZ - y * math.sin(CT) + 2.2 * max(0.0, ca) ** 3])
    return np.array(out)

def init_free(skin):
    by = {s_['name']: s_ for s_ in skin}
    loop = crown_loop_init()
    a0, _ = surf(by['V_W_upper']['ctrl'][0, 0], min(by['V_W_upper']['ctrl'][0, 1], 1.0), 0.9)
    a0 = a0 + np.array([0, 0, 1.5])
    tgt = loop[np.argmax(loop[:, 1])]
    arch = np.array([a0, a0 * 0.6 + tgt * 0.4 + [0, 0, 5.0], a0 * 0.3 + tgt * 0.7 + [0, 0, 5.0], tgt])
    tt = np.array([0.80, 0.85, 0.90, 0.95, 1.0]) * np.pi
    zz = np.array([TER, (TER + SKY) / 2 + 0.01, SKY + 0.01, (TER + SKY) / 2, TER])
    ter, _ = surf(tt, zz, 1.2)
    return [dict(name='V_crown_loop', ctrl=loop, out=0.9, closed=True, tier='video', kind='free'),
            dict(name='V_crown_arch', ctrl=arch, out=0.9, closed=False, tier='video', kind='free'),
            dict(name='V_terrace', ctrl=ter, out=0.9, closed=False, tier='video', kind='free')]

# endpoint joins (no gaps): (strap, end, strap, end|'nearest')
FREE_LINKS = [('V_crown_arch', 'start', 'V_W_upper', 'start'), ('V_crown_arch', 'end', 'V_crown_loop', 'nearest'),
              ('V_terrace', 'start', 'V_NW_lower', 'start'), ('V_terrace', 'end', 'V_W_mid', 'start')]

def stage_fitfree(outer='6', inner='4'):
    """Stage 2: crown arch, crown loop and terrace arch as free 3D straps, with the skin straps and the
    (refined) training cameras held fixed; endpoints are linked to the skin straps they meet."""
    cams = load_cams(cam_file())
    path = os.path.join(WORK, 'fit.json')
    straps, dc, _ = load_fit(path)
    skin = [s_ for s_ in straps if s_.get('kind', 'skin') == 'skin']
    for s_ in skin: s_['fixed'] = True
    free = init_free(skin)
    allst = skin + free
    cams2 = {i: cam_delta(cams[i], dc.get(i, np.zeros(6))) for i in TRAIN}
    prob = Problem(allst, TRAIN, cams2, cam_free=False)
    names = [s_['name'] for s_ in allst]
    for a, ea, b, eb in FREE_LINKS: prob.links.append((names.index(a), ea, names.index(b), eb))
    # coarse search of the crown-loop placement/size/tilt against the crown evidence before the LM
    li = names.index('V_crown_loop'); base = prob.straps[li]['ctrl'].copy(); c0 = base.mean(0)
    def score(ctrl):
        tot, n = 0.0, 0
        P = catmull_np(ctrl, 8, True)
        for i in TRAIN[::2]:
            uv, z = project(cams2[i], P); tot += np.minimum(bilinear(prob.D2[i], uv), 30).sum(); n += len(uv)
        return tot / n
    best = (score(base), base)
    for dx in (-6, -3, 0, 3, 6):
        for dy in (-9, -6, -3, 0, 3):
            for dz in (-3, 0, 3, 6):
                for sc in (0.9, 1.15, 1.4):
                    for tl in (-0.3, 0.0, 0.3):
                        q = (base - c0) * sc
                        ct, st_ = math.cos(tl), math.sin(tl)        # extra tilt about the x axis
                        q = np.stack([q[:, 0], q[:, 1] * ct - q[:, 2] * st_, q[:, 1] * st_ + q[:, 2] * ct], 1)
                        cand = q + c0 + [dx, dy, dz]
                        sc_ = score(cand)
                        if sc_ < best[0]: best = (sc_, cand)
    print('crown loop search: score', round(best[0], 2), 'centre', np.round(best[1].mean(0), 1))
    prob.straps[li]['ctrl'] = best[1]; prob.straps[li]['ctrl0'] = best[1].copy()
    x = prob.pack()
    import time; t0 = time.time()
    def log(o, it, c0, cn, lam): print(f'free outer {o} it {it} cost {c0:.0f} -> {cn:.0f} t {time.time() - t0:.0f}s', flush=True)
    x = prob.solve(x, outer=int(outer), inner=int(inner), log=log)
    save_fit(path, prob, x)
    d = json.load(open(path)); d['cam_delta'] = {str(k): list(map(float, v)) for k, v in dc.items()}
    json.dump(d, open(path, 'w'), indent=1)
    print('saved', path)

def stage_fit(outer='5', inner='3'):
    cams = load_cams(cam_file())
    init = os.path.join(WORK, 'fit.json')
    if os.environ.get('FIT_RESUME') and os.path.exists(init):
        straps, dc, _ = load_fit(init)
    else:
        straps, dc = init_straps(), {}
    prob = Problem(straps, TRAIN, cams)
    names = [s_['name'] for s_ in straps]
    for a, ea, b, eb in FREE_LINKS:
        if a in names and b in names: prob.links.append((names.index(a), ea, names.index(b), eb))
    x = prob.pack({i: np.arctanh(np.clip(dc.get(i, np.zeros(6)) / CAM_BOUND, -0.99, 0.99)) * CAM_BOUND for i in TRAIN})
    import time; t0 = time.time()
    def log(o, it, c0, cn, lam): print(f'outer {o} it {it} cost {c0:.0f} -> {cn:.0f} lam {lam:.1e} t {time.time() - t0:.0f}s', flush=True)
    x = prob.solve(x, outer=int(outer), inner=int(inner), log=log)
    save_fit(init, prob, x)
    print('saved', init)



def held_cam(cams, dc, i):
    nb = [j for j in (i - 1, i + 1) if j in dc]
    d = np.mean([dc[j] for j in nb], 0) if nb else np.zeros(6)
    return cam_delta(cams[i], d)

def strap_errors(straps, cam, D, ns=10, D2=None):
    """Per strap: distances (full-res px) from visible fitted-centreline samples to the nearest evidence skeleton."""
    out = {}
    for s in straps:
        P, nr, tz = strap_pts(s, ns)
        uv, z = project(cam, P)
        v = strap_vis(s, cam, P, nr, 0.25) & (z > 0) & (uv[:, 0] > 2) & (uv[:, 0] < FW - 3) & (uv[:, 1] > 2) & (uv[:, 1] < FH - 3)
        DD = D2 if (s.get('kind', 'skin') == 'free' and D2 is not None) else D
        out[s['name']] = bilinear(DD, uv[v]) * 2.0 if v.any() else np.zeros(0)
    return out

COLS = [(0, 1, 1), (1, 0, 1), (0.3, 1, 0.3), (1, 1, 0), (0.4, 0.6, 1), (1, 0.4, 0.3), (1, 1, 1), (0.6, 0.3, 1), (1, 0.7, 0.2)]

def stage_validate(fitname='fit.json', tag=''):
    cams = load_cams(cam_file())
    straps, dc, meta = load_fit(os.path.join(WORK, fitname))
    straps = [s for s in straps if s.get('tier', 'video') == 'video']
    agg = {s['name']: [] for s in straps}; outs = []
    for i in HELD:
        e = load_obs(i); D = e['D'].astype(np.float32)
        f2 = os.path.join(WORK, 'ev', f'f{i:02d}.npz')
        D2 = np.load(f2)['D'].astype(np.float32) if os.path.exists(f2) else None
        cam = held_cam(cams, dc, i)
        err = strap_errors(straps, cam, D, D2=D2)
        for k, v in err.items(): agg[k].append(v)
        img = frame(i) * 0.55; img[e['sk']] = (1, 0.55, 0)
        for k, s in enumerate(straps): overlay_straps(img, [s], cam, COLS[k % len(COLS)], 1)
        outs.append(img[120:1320, 230:870])
    rep = {}
    for k, v in agg.items():
        a = np.concatenate(v) if v else np.zeros(0)
        rep[k] = dict(n=int(len(a)), mean_px=round(float(a.mean()), 2) if len(a) else None,
                      p95_px=round(float(np.percentile(a, 95)), 2) if len(a) else None)
    allv = np.concatenate([np.concatenate(v) for v in agg.values() if v])
    rep['ALL'] = dict(n=int(len(allv)), mean_px=round(float(allv.mean()), 2), p95_px=round(float(np.percentile(allv, 95)), 2))
    print(json.dumps(rep, indent=1))
    json.dump(rep, open(os.path.join(DOCS, f'validation{tag}.json'), 'w'), indent=1)
    row1 = np.concatenate(outs[:6], 1); row2 = np.concatenate(outs[6:] + [np.zeros_like(outs[0])] * (12 - len(outs)), 1)
    sheet = np.concatenate([row1, row2], 0)
    write_img(os.path.join(DOCS, f'validation{tag}.jpg'), sheet[::2, ::2] if sheet.shape[1] > 4000 else sheet)



# ---------------------------------------------------------------- east face: digitise the AI strap sheets (second-tier)
SHEETS = os.path.join(REPO, 'docs', 'refs', 'chatgpt-straps')
# east-elevation panel crops (x, y, w, h) per sheet; drawing left = south, right = north (viewer at +x)
EAST_PANELS = {'sheet_7': (420, 20, 330, 540), 'sheet_6': (445, 20, 330, 560), 'sheet_4': (185, 40, 330, 560)}

def digitise_east(sheet, dbg=None):
    x0, y0, w, h = EAST_PANELS[sheet]
    a = read_img(os.path.join(SHEETS, sheet + '.webp'))[y0:y0 + h, x0:x0 + w]
    L = a.mean(2)
    ink = L < 0.30
    thick = erode(ink, 1)                                   # strap strokes are ~5 px; outlines / leaders 1-2 px
    thick = dilate(thick, 1) & ink
    boxes = box(box(ink.astype(np.float32), 6, 0), 6, 1) > 0.80   # filled label boxes
    thick &= ~dilate(boxes, 4)
    # tower outline: per-row extent of the grey drawing (exclude far-left/right text columns)
    gray = blur((L < 0.88).astype(np.float32), 1) > 0.5
    ext = np.full((h, 2), -1)
    for y in range(h):
        xs = np.nonzero(gray[y, 30:w - 30])[0] + 30
        if len(xs) > 40: ext[y] = (xs[0], xs[-1])
    wd = np.where(ext[:, 0] >= 0, ext[:, 1] - ext[:, 0], 0).astype(float)
    med = np.median(wd[wd > 0])
    roof = int(np.argmax(wd > 0.8 * med))
    # tower base = lowest end of the strap strokes (S1 starts at the podium top in every sheet)
    rows = np.nonzero(thick[:, int(w * 0.1):int(w * 0.9)].any(1))[0]
    pod = int(rows[rows > roof + 200].max())
    ch, sk = trace_chains(thick.astype(np.float32), 0.5, min_len=25)
    straps = []
    for k, c in enumerate(ch):
        y, x = c[:, 0], c[:, 1]
        yi = np.clip(y.astype(int), roof, pod)
        l, r = ext[yi, 0].astype(float), ext[yi, 1].astype(float)
        mid = int((roof + pod) / 2)
        l = np.where(l < 0, ext[mid, 0], l); r = np.where(r < 0, ext[mid, 1], r)
        u = np.clip((x - l) / np.maximum(r - l, 1), -0.05, 1.05)            # 0 = south edge, 1 = north edge
        hf = (pod - y) / (pod - roof)                                         # 0 = tower base, 1 = roof
        straps.append(np.stack([u, hf], 1))
    if dbg is not None:
        img = a.copy(); img[thick] = (1, 0.6, 0)
        for k, c in enumerate(ch): draw_pts(img, c[:, ::-1], COLS[k % len(COLS)], 1)
        img[roof] = (1, 0, 1); img[pod] = (1, 0, 1)
        write_img(dbg, img)
    return straps

def east_u_to_t(u, z01):
    """Plan angle on the east (x > 0) half whose y spans the face: u = 0 south extreme .. 1 north extreme."""
    tt = np.linspace(-np.pi / 2 + 1e-3, np.pi / 2 - 1e-3, 721)
    out = []
    for uu, zz in zip(u, z01):
        x, y, _, _ = plan_pt(tt, np.clip(zz, 0, 1))
        ymin, ymax = y.min(), y.max()
        target = ymin + np.clip(uu, 0, 1) * (ymax - ymin)
        out.append(np.interp(target, y, tt))
    return np.array(out)

def stage_east():
    res = {}
    for sh in EAST_PANELS:
        res[sh] = digitise_east(sh, os.path.join(DOCS, f'east_digitised_{sh}.jpg'))
        print(sh, 'chains', len(res[sh]), [len(c) for c in res[sh]])
    json.dump({k: [c.tolist() for c in v] for k, v in res.items()}, open(os.path.join(WORK, 'east_uh.json'), 'w'))



# east-face topology prior (majority of sheets 6 and 7; sheet 4 mirrors its own west face and is the outlier)
# (u: 0 = south edge .. 1 = north edge as seen from the east, h: 0 = tower base .. 1 = roof)
EAST_PRIOR = {
    'E_N_edge': [(.96, .99), (1.0, .78), (1.0, .55), (.96, .32), (.91, .0)],
    'E_S_base': [(.09, .0), (.11, .21), (.02, .34)],
    'E_low':    [(.02, .34), (.13, .24), (.33, .26), (.63, .39), (1.0, .54)],
    'E_mid':    [(.02, .36), (.28, .44), (.50, .54), (.63, .64), (.98, .67)],
    'E_upper':  [(.0, .67), (.15, .78), (.33, .86), (.59, .99), (.80, .99), (.96, .99)],
}

def east_fit_sheet(sheet):
    """Fit the prior polylines to the digitised strokes of one sheet (2D chamfer in drawing pixels)."""
    x0, y0, w, h = EAST_PANELS[sheet]
    a = read_img(os.path.join(SHEETS, sheet + '.webp'))[y0:y0 + h, x0:x0 + w]
    L = a.mean(2); ink = L < 0.30
    thick = dilate(erode(ink, 1), 1) & ink
    boxes = box(box(ink.astype(np.float32), 6, 0), 6, 1) > 0.80
    thick &= ~dilate(boxes, 4)
    gray = blur((L < 0.93).astype(np.float32), 1) > 0.5
    ext = np.full((h, 2), -1)
    for y in range(h):
        xs = np.nonzero(gray[y, 30:w - 30])[0] + 30
        if len(xs) > 40: ext[y] = (xs[0], xs[-1])
    wd = np.where(ext[:, 0] >= 0, ext[:, 1] - ext[:, 0], 0).astype(float); med = np.median(wd[wd > 0])
    roof = int(np.argmax(wd > 0.8 * med))
    rows = np.nonzero(thick[:, int(w * 0.1):int(w * 0.9)].any(1))[0]; pod = int(rows[rows > roof + 200].max())
    thick[pod + 3:] = False
    D = edt(thick, 30)
    mid = (roof + pod) // 2
    def to_px(uh):
        uh = np.stack([np.clip(uh[:, 0], -0.1, 1.1), np.clip(uh[:, 1], -0.05, 1.1)], 1)
        y = pod - uh[:, 1] * (pod - roof)
        yi = np.clip(y.astype(int), 0, h - 1)
        l = np.where(ext[yi, 0] >= 0, ext[yi, 0], ext[mid, 0]).astype(float)
        r = np.where(ext[yi, 1] >= 0, ext[yi, 1], ext[mid, 1]).astype(float)
        return np.stack([l + uh[:, 0] * (r - l), y], 1)
    out = {}
    for name, pts in EAST_PRIOR.items():
        c0 = resample(np.array(pts, float) * [1 / 22.0 * 40, 1.0 / (FLOORS * FLOOR_H) * 150], 1.0)   # ~even spacing
        c0 = c0 / [1 / 22.0 * 40, 1.0 / (FLOORS * FLOOR_H) * 150]
        c0 = resample_n(np.array(pts, float), max(5, len(pts) + 2))
        def fun(v):
            c = v.reshape(-1, 2); smp = catmull_np(c, 10)
            r1 = bilinear(D, to_px(smp))
            r2 = 80 * (c[2:] - 2 * c[1:-1] + c[:-2]).ravel()
            r3 = 8 * (c - c0).ravel()
            return np.r_[r1, r2, r3]
        v, e = lm(fun, c0.ravel(), iters=60, steps=np.full(c0.size, 2e-3))
        c = v.reshape(-1, 2); smp = catmull_np(c, 10)
        out[name] = dict(ctrl=c, resid_px=float(np.mean(bilinear(D, to_px(smp)))), px=to_px(smp))
    img = a.copy(); img[thick] = (1, 0.6, 0)
    for k, (n, d) in enumerate(out.items()): draw_poly(img, d['px'], COLS[k % len(COLS)], 1)
    write_img(os.path.join(DOCS, f'east_fit_{sheet}.jpg'), img)
    return out, (pod - roof)

def resample_n(pts, n):
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    si = np.linspace(0, s_[-1], n)
    return np.stack([np.interp(si, s_, pts[:, 0]), np.interp(si, s_, pts[:, 1])], 1)

def stage_eastfit():
    res = {}
    for sh in ('sheet_7', 'sheet_6', 'sheet_4'):
        res[sh], H = east_fit_sheet(sh)
        print(sh, {k: round(v['resid_px'], 2) for k, v in res[sh].items()})
    # majority: average of sheets 6 and 7 (they agree); sheet-to-sheet disagreement in metres on our tower
    tower_h = CAD['FLOORS'] * FLOOR_H; face_w = 2 * HALF_LONG
    final, dis = {}, {}
    for name in EAST_PRIOR:
        a6, a7 = res['sheet_6'][name]['ctrl'], res['sheet_7'][name]['ctrl']
        m = (a6 + a7) / 2; final[name] = m
        s6, s7, s4 = catmull_np(a6, 10), catmull_np(a7, 10), catmull_np(res['sheet_4'][name]['ctrl'], 10)
        sc = np.array([face_w, tower_h])
        d67 = np.sqrt((((s6 - s7) * sc) ** 2).sum(1)).mean()
        d74 = np.sqrt((((s4 - s7) * sc) ** 2).sum(1)).mean()
        dis[name] = dict(sheet6_vs_7_m=round(float(d67), 1), sheet4_vs_7_m=round(float(d74), 1),
                         stroke_resid_px={k: round(res[k][name]['resid_px'], 1) for k in res})
    json.dump(dict(final={k: v.tolist() for k, v in final.items()}, disagreement=dis), open(os.path.join(WORK, 'east_fit.json'), 'w'), indent=1)
    print(json.dumps(dis, indent=1))



# ---------------------------------------------------------------- widths, export
BLUR_PX = 2.0      # edge blur of the warm mask (half-res px, ~1 px per side), removed from the run length
def stage_width(fitname='fit.json'):
    cams = load_cams(cam_file()); straps, dc, _ = load_fit(os.path.join(WORK, fitname))
    straps = [s for s in straps if s.get('tier', 'video') == 'video' and s.get('kind', 'skin') == 'skin']
    W = {s['name']: [] for s in straps}
    for i in [j for j in TRAIN if j >= 21]:
        a = frame(i); r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = a.mean(2)
        warm = ((r - b) / (lum + 0.03) > 0.28) & (lum > 0.06)
        cam = cam_delta(cams[i], dc.get(i, np.zeros(6))); f = cam[6] * 0.5
        for s in straps:
            P, nr, tz = strap_samples(s['ctrl'], s['out'], 10)
            uv, z = project(cam, P); v = visible(cam, P, nr, 0.5) & (z > 0)
            for k in np.nonzero(v)[0][2:-2:3]:
                tg = uv[k + 1] - uv[k - 1]; tg /= np.linalg.norm(tg) + 1e-9; nn = np.array([-tg[1], tg[0]])
                if abs(tg[1]) < 0.35: continue                       # skip near-horizontal runs (slab confusion)
                o = np.arange(-14, 14.01, 0.5); q = uv[k] + o[:, None] * nn
                inside = (q[:, 0] > 0) & (q[:, 0] < FW - 1) & (q[:, 1] > 0) & (q[:, 1] < FH - 1)
                if not inside.all(): continue
                m = warm[q[:, 1].astype(int), q[:, 0].astype(int)]
                c = len(o) // 2
                j0 = c + np.argmin(np.abs(np.nonzero(m)[0] - c)) - c if m.any() else None
                if j0 is None: continue
                j = np.nonzero(m)[0][np.argmin(np.abs(np.nonzero(m)[0] - c))]
                if abs(j - c) > 6: continue
                lo = j; hi = j
                while lo > 0 and m[lo - 1]: lo -= 1
                while hi < len(m) - 1 and m[hi + 1]: hi += 1
                wpx = (hi - lo + 1) * 0.5
                # face width seen obliquely: divide by the cosine between the strap face normal and the view ray
                cosv = abs(np.dot(np.r_[nr[k], 0], (cam[:3] - P[k]) / np.linalg.norm(cam[:3] - P[k])))
                if wpx < 2 or wpx > 20: continue
                W[s['name']].append(max(wpx - BLUR_PX, 0.5) * z[k] / f / max(cosv, 0.8))
    out = {k: dict(median_m=round(float(np.median(v)), 2), iqr_m=[round(float(np.percentile(v, 25)), 2), round(float(np.percentile(v, 75)), 2)], n=len(v))
           for k, v in W.items() if v}
    allw = np.concatenate([np.array(v) for v in W.values() if v])
    out['ALL'] = dict(median_m=round(float(np.median(allw)), 2), n=int(len(allw)))
    json.dump(out, open(os.path.join(WORK, 'widths.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))

def _use_cad():
    g = globals()
    g['FLOORS'], g['TER_FLOOR'], g['SKY_FLOOR'] = CAD['FLOORS'], CAD['TER_FLOOR'], CAD['SKY_FLOOR']
    g['top_z'] = base_z + g['FLOORS'] * FLOOR_H; g['SKY'] = g['SKY_FLOOR'] / g['FLOORS']; g['TER'] = g['TER_FLOOR'] / g['FLOORS']

def _use_phys():
    g = globals()
    g['FLOORS'], g['TER_FLOOR'], g['SKY_FLOOR'] = PHYS['FLOORS'], PHYS['TER_FLOOR'], PHYS['SKY_FLOOR']
    g['top_z'] = base_z + g['FLOORS'] * FLOOR_H; g['SKY'] = g['SKY_FLOOR'] / g['FLOORS']; g['TER'] = g['TER_FLOOR'] / g['FLOORS']

def dense3d(tz, out, step=2.0):
    P, _ = surf(tz[:, 0], tz[:, 1], out)
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(3, int(sl[-1] / step) + 1); si = np.linspace(0, sl[-1], n)
    return np.stack([np.interp(si, sl, P[:, k]) for k in range(3)], 1)

def stage_export(fitname='fit.json'):
    straps, dc, meta = load_fit(os.path.join(WORK, fitname))
    widths = json.load(open(os.path.join(WORK, 'widths.json')))
    east = json.load(open(os.path.join(WORK, 'east_fit.json')))
    wall = widths['ALL']['median_m']
    res = []
    for s in straps:
        if s.get('kind') == 'free':
            _use_phys(); P = catmull_np(np.asarray(s['ctrl'], float), 10, s.get('closed', False))
            fc = phys_to_cad_floor((P[:, 2] - base_z) / FLOOR_H); _use_cad()
            P = np.c_[P[:, :2], base_z + fc * FLOOR_H]
            if not s.get('closed'):
                sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
                si = np.linspace(0, sl[-1], max(3, int(sl[-1] / 2.0) + 1)); P = np.stack([np.interp(si, sl, P[:, k]) for k in range(3)], 1)
            res.append(dict(name=s['name'], id=s['name'], points=np.round(P, 3).tolist(), width_m=round(float(np.clip(wall, 0.8, 1.8)), 2),
                            depth_m=STRAP_T, closed=bool(s.get('closed', False)), tier='video (free 3D)'))
            continue
        tz = catmull_np(s['ctrl'], 10)
        _use_phys(); fcad = phys_to_cad_floor(tz[:, 1] * PHYS['FLOORS'])
        _use_cad(); tzc = np.stack([tz[:, 0], fcad / CAD['FLOORS']], 1)
        P = dense3d(tzc, max(s['out'], OUT_MIN))
        w = widths.get(s['name'], {}).get('median_m', wall)
        res.append(dict(name=s['name'], id=s['name'], points=np.round(P, 3).tolist(), width_m=round(float(np.clip(w, 0.8, 1.8)), 2),
                        depth_m=STRAP_T, closed=False, tier='video', standoff_m=round(float(max(s['out'], OUT_MIN)), 2)))
    _use_cad()
    for name, ctrl in east['final'].items():
        c = np.array(ctrl)
        for _ in range(2): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4          # smooth the sheet-average
        uh = catmull_np(c, 10)
        t = east_u_to_t(uh[:, 0], uh[:, 1])
        P = dense3d(np.stack([t, uh[:, 1]], 1), 0.9)
        res.append(dict(name=name, id=name, points=np.round(P, 3).tolist(), width_m=round(float(np.clip(wall, 0.8, 1.8)), 2), depth_m=STRAP_T,
                        closed=False, tier='drawing (second-tier: AI strap sheets 6+7, normalised by height fraction)', standoff_m=0.9))
    _use_phys()
    meta_out = dict(source='blender/ribbon_fit.py', frame='metres, build_tower world frame (+Y north, Z up)',
                    video_cameras=cam_file(), phys_floors=PHYS, cad_floors=CAD, constants=SYNCED,
                    note='video straps fitted in the physical-model floor frame and mapped piecewise (base/terrace floor/terrace ceiling/roof) to build_tower floors; depth_m not measured (kept STRAP_T)')
    json.dump(dict(straps=res, meta=meta_out), open(os.path.join(HERE, 'ribbons_3d.json'), 'w'), indent=1)
    print('wrote', os.path.join(HERE, 'ribbons_3d.json'), len(res), 'straps')



# ---------------------------------------------------------------- evidence for the free straps (crown arch/loop, terrace arch)
def crown_region(p, pad=150):
    """Image box around the roof + cantilevered crown (projected roof ring raised by 0..14 m)."""
    t = np.linspace(0, 2 * np.pi, 120); x, y, _, _ = plan_pt(t, 1.0)
    pts = np.concatenate([np.stack([x, y, np.full_like(x, top_z + dz)], 1) for dz in (0, 8, 16)])
    pts = np.concatenate([pts, np.array([[-14 - 10, -26, top_z + 12], [-14 + 10, -26, top_z + 2], [-14, -34, top_z + 14]])])
    uv, _ = project(p, pts)
    m = np.zeros((FH, FW), bool)
    x0, x1 = int(max(0, uv[:, 0].min() - 40)), int(min(FW, uv[:, 0].max() + 40))
    y0, y1 = int(max(0, uv[:, 1].min() - pad)), int(min(FH, uv[:, 1].max() + 30))
    m[y0:y1, x0:x1] = True
    return m

def stage_evidence2(*idx):
    cams = load_cams(cam_file())
    for i in ([int(a) for a in idx] or range(41)):
        a = frame(i); r, g, b = a[..., 0], a[..., 1], a[..., 2]; L = a.mean(2)
        chroma = (r - b) / (L + 0.03)
        valley = np.clip((blur(L, 7) - blur(L, 1.2)) / 0.05, 0, 1)
        warm = np.clip((chroma - 0.30) / 0.10, 0, 1) * (L > 0.04)
        reg_t = terrace_mask(cams[i], 28); reg_c = crown_region(cams[i])
        P2 = valley * warm * (reg_t | reg_c)
        mk = P2 > 0.3
        mk &= box(box(mk.astype(np.float32), 7, 0), 7, 1) * 225 >= 30
        sk = thin(mk); D2 = edt(sk)
        np.savez_compressed(os.path.join(WORK, 'ev', f'f{i:02d}.npz'), P=P2.astype(np.float16), sk=sk, D=D2.astype(np.float16), region=(reg_t | reg_c))
        if i % 8 == 1:
            vis = a * 0.5; vis[sk] = (0, 1, 1); vis[(reg_t | reg_c) & ~dilate(reg_t | reg_c, 0)] = (1, 0, 1)
            write_img(os.path.join(DOCS, f'evid2_{i:02d}.jpg'), vis[100:900, 200:900])
        print('evidence2', i, int(sk.sum()), flush=True)



def stage_zoom(fitname='fit.json'):
    """Zoomed held-out overlays of the crown (arch + loop) and the terrace arch: docs/ribbons/crown_fit.jpg, terrace_fit.jpg."""
    cams = load_cams(cam_file()); straps, dc, _ = load_fit(os.path.join(WORK, fitname))
    straps = [s_ for s_ in straps if s_.get('tier', 'video') == 'video']
    for tag, names in (('crown', ('V_crown_loop', 'V_crown_arch')), ('terrace', ('V_terrace',))):
        tiles = []
        for i in ((3, 4, 5, 16, 32) if tag == 'crown' else (8, 16, 24, 32, 40)):
            cam = held_cam(cams, dc, i) if i in HELD else cam_delta(cams[i], dc.get(i, np.zeros(6))); img = frame(i)
            raw = img.copy()
            sel = [s_ for s_ in straps if s_['name'] in names]
            P = np.concatenate([strap_pts(s_)[0] for s_ in sel]); uv, _ = project(cam, P)
            cx, cy = np.median(uv, 0)
            x0 = int(np.clip(cx - 160, 0, FW - 320)); y0 = int(np.clip(cy - 120, 0, FH - 240))
            ov = img * 0.8
            for k, s_ in enumerate(straps):
                col = (0, 1, 1) if s_['name'] in names else (1, 0, 1)
                overlay_straps(ov, [s_], cam, col, 0)
            t = np.concatenate([raw[y0:y0 + 240, x0:x0 + 320], ov[y0:y0 + 240, x0:x0 + 320]], 0)
            tiles.append(np.kron(t, np.ones((2, 2, 1))))
        write_img(os.path.join(DOCS, f'{tag}_fit.jpg'), np.concatenate(tiles, 1))


# ---------------------------------------------------------------- round 3: shape fits (terrace strap, superellipse crown loop)
def terrace_evidence(a, cam):
    """Warm-ridge strap evidence in and around the sky-terrace band, WITHOUT the horizontal-line rejection
    (the terrace strap runs level along the ceiling edge). Returns P (float) inside the region, region mask."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = (r + g + b) / 3
    chroma = (r - b) / (lum + 0.03)
    warm = np.clip((chroma - 0.28) / 0.14, 0, 1) * np.clip((lum - 0.06) / 0.05, 0, 1)
    H = blur(warm, 2.0)
    gy, gx = np.gradient(H); hyy, hyx = np.gradient(gy); hxy, hxx = np.gradient(gx)
    tr, det = hxx + hyy, hxx * hyy - hxy * hyx
    l1 = tr / 2 - np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    ridge = np.clip(-l1 / 0.02, 0, 1)
    reg = terrace_mask(cam, 60)
    return (blur(warm, 1.2) * ridge * reg).astype(np.float32), reg

TER_T = (0.45 * np.pi, 1.35 * np.pi)
def ter_zrange(): return (TER - 5.0 / FLOORS, SKY + 6.0 / FLOORS)

def stage_terunwrap():
    """Fuse the terrace evidence of the training frames on the strap skin (t, z): parallax smears the recessed
    terrace interior (plants, columns, lights) while the strap, on the skin, stays sharp."""
    cams = load_cams(cam_file()); _, dc, _ = load_fit(os.path.join(WORK, 'fit.json'))
    z0, z1 = ter_zrange(); NT, NZ = 540, 200
    t = np.linspace(TER_T[0], TER_T[1], NT); z = np.linspace(z1, z0, NZ); T, Z = np.meshgrid(t, z)
    P, n = surf(T.ravel(), Z.ravel(), OUT0)
    S = np.zeros(len(P)); S2 = np.zeros(len(P)); N = np.zeros(len(P))
    os.makedirs(os.path.join(WORK, 'ter'), exist_ok=True)
    for i in range(41):
        cam = held_cam(cams, dc, i) if i in HELD else cam_delta(cams[i], dc.get(i, np.zeros(6)))
        a = frame(i); Pm, reg = terrace_evidence(a, cam)
        np.save(os.path.join(WORK, 'ter', f't{i:02d}.npy'), Pm.astype(np.float16))
        if i not in TRAIN: continue
        uv, zc = project(cam, P); val, ins = sample(blur(Pm, 1.0), uv)
        vis = visible(cam, P, n, 0.2) & ins & (zc > 0)
        S += val * vis; S2 += val * val * vis; N += vis
    F = np.where(N >= 3, S / np.maximum(N, 1), 0).reshape(NZ, NT)
    np.savez_compressed(os.path.join(WORK, 'ter_unwrap.npz'), F=F, N=N.reshape(NZ, NT), t=t, z=z)
    img = np.repeat(np.clip(F / max(np.percentile(F, 99.5), 1e-3), 0, 1)[..., None], 3, 2)
    for zz in (TER, SKY):
        img[int(round((z1 - zz) / (z1 - z0) * (NZ - 1)))] = (0.3, 0.3, 0.8)
    write_img(os.path.join(DOCS, 'terrace_unwrap.jpg'), np.kron(img, np.ones((2, 2, 1))))
    print('terrace unwrap', F.shape, float((N >= 3).mean()))


def _skel(P, thr=0.25):
    mk = P > thr
    mk &= box(box(mk.astype(np.float32), 5, 0), 5, 1) * 121 >= 14
    return thin(mk)

def _poly_dist(S, uv):
    """distance of each point S to the nearest polyline sample uv (dense samples)."""
    if not (len(S) and len(uv)): return np.zeros(len(S))
    d2 = ((S[:, None, :] - uv[None, :, :]) ** 2).sum(-1)
    return np.sqrt(d2.min(1))

def _hub(r, c=6.0):
    a = np.abs(r); return np.where(a <= c, r, np.sign(r) * np.sqrt(np.maximum(2 * c * a - c * c, 0)))

def superellipse(x, n=96):
    cx, cy, cz, la, lb, yaw, pit, rol, ne = x
    a, b = 4.0 + 5.5 / (1 + math.exp(-la)), 3.0 + 5.0 / (1 + math.exp(-lb)); ex = 2.0 / (2.0 + 4.0 / (1 + math.exp(-ne)))   # half-axes bounded 4..9.5 / 3..8 m
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s_ = np.cos(th), np.sin(th)
    L = np.stack([a * np.sign(c) * np.abs(c) ** ex, b * np.sign(s_) * np.abs(s_) ** ex, np.zeros(n)], 1)
    cyw, syw, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit), math.cos(rol), math.sin(rol)
    Rz = np.array([[cyw, -syw, 0], [syw, cyw, 0], [0, 0, 1]]); Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return L @ (Rz @ Ry @ Rx).T + np.array([cx, cy, cz])

class ShapeFit:
    """Two-sided (curve->mask and gated mask->curve) chamfer fit of one strap against per-frame skeletons."""
    def __init__(self, P3, x0, cams, frames, skel, others, gate=15.0, excl=5.0, prior=None):
        self.P3, self.cams, self.frames, self.gate, self.excl, self.prior = P3, cams, frames, gate, excl, prior
        self.D = {i: edt(skel[i]).astype(np.float32) for i in frames}
        self.S = {}
        for i in frames:
            ys, xs = np.nonzero(skel[i]); S = np.stack([xs, ys], 1).astype(float)
            if len(others.get(i, [])) and len(S): S = S[_poly_dist(S, others[i]) > excl]
            self.S[i] = S
        self.x = np.array(x0, float)

    def proj(self, x, i):
        P = self.P3(x); uv, z = project(self.cams[i], P)
        ok = (z > 0) & (uv[:, 0] > 1) & (uv[:, 0] < FW - 2) & (uv[:, 1] > 1) & (uv[:, 1] < FH - 2)
        return uv, ok

    def gated(self, x):
        self.G = {}
        for i in self.frames:
            uv, ok = self.proj(x, i); S = self.S[i]
            self.G[i] = S[_poly_dist(S, uv[ok]) < self.gate] if len(S) else S

    def parts(self, x, i):
        uv, ok = self.proj(x, i)
        c2m = np.minimum(bilinear(self.D[i], uv[ok]), 30.0)
        m2c = _poly_dist(self.G[i], uv[ok]) if ok.sum() else np.zeros(len(self.G[i]))
        return c2m, m2c

    def res(self, x):
        r = []
        for i in self.frames:
            c2m, m2c = self.parts(x, i)
            r.append(_hub(c2m) / math.sqrt(max(len(c2m), 1)) * 6); r.append(_hub(m2c) / math.sqrt(max(len(m2c), 1)) * 6)
        if self.prior: r.append(self.prior(x))
        return np.concatenate(r)

    def solve(self, outer=4, inner=8, steps=None):
        x = self.x.copy()
        for o in range(outer):
            self.gated(x); lam = 1e-2
            for it in range(inner):
                r0 = self.res(x); J = np.zeros((len(r0), len(x)))
                for k in range(len(x)):
                    h = (steps[k] if steps is not None else 1e-2); xx = x.copy(); xx[k] += h
                    J[:, k] = (self.res(xx) - r0) / h
                A = J.T @ J; g = J.T @ r0; c0 = r0 @ r0
                for _ in range(8):
                    dx = -np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), g)
                    c1 = self.res(x + dx) @ self.res(x + dx)
                    if c1 < c0: x = x + dx; lam = max(lam / 3, 1e-5); break
                    lam *= 4
                else: break
            print(f'  shape outer {o} cost {self.res(x) @ self.res(x):.1f}', flush=True)
        self.x = x; return x

def _other_uv(straps, skip, cam):
    pts = []
    for s_ in straps:
        if s_['name'] in skip: continue
        P, nr, _ = strap_pts(s_, 10); uv, z = project(cam, P)
        v = strap_vis(s_, cam, P, nr, 0.15) & (z > 0); pts.append(uv[v])
    return np.concatenate(pts) if pts else np.zeros((0, 2))

TER_TRACE_F17 = [(434, 612.3), (464, 600.7), (504, 599), (527.3, 600.7), (544, 605.7), (554, 614), (562.3, 630.7),
                 (570.7, 650.7), (580.7, 674), (594, 704), (607.3, 737.3), (617.3, 764)]   # frame 17, working px, traced

def backproject_skin(cam, uv_pts, out=1.0):
    t = np.linspace(0.5 * np.pi, 1.4 * np.pi, 500); z = np.linspace(TER - 10.0 / FLOORS, SKY + 4.0 / FLOORS, 160)
    T, Z = np.meshgrid(t, z); P, n = surf(T.ravel(), Z.ravel(), out)
    uv, zc = project(cam, P); v = visible(cam, P, n, 0.05) & (zc > 0)
    res = []
    for q in uv_pts:
        d = ((uv - np.array(q)) ** 2).sum(1); d[~v] = 1e18; k = int(d.argmin()); res.append((T.ravel()[k], Z.ravel()[k]))
    return np.array(res)

def stage_shapefit(which='both'):
    cams = load_cams(cam_file()); path = os.path.join(WORK, 'fit.json')
    straps, dc, meta = load_fit(path)
    cams2 = {i: cam_delta(cams[i], dc.get(i, np.zeros(6))) for i in TRAIN}
    by = {s_['name']: s_ for s_ in straps}
    if which in ('both', 'terrace'):
        init = backproject_skin(cams2[17], TER_TRACE_F17)
        print('terrace trace (t/pi, z*F):', np.round(np.c_[init[:, 0] / np.pi, init[:, 1] * FLOORS], 2).tolist())
        ctrl0 = resample_n(init, 11); OUTT = 1.0
        def P3(x): return strap_samples(x.reshape(-1, 2), OUTT, 8)[0]
        sk = {i: _skel(np.load(os.path.join(WORK, 'ter', f't{i:02d}.npy')).astype(np.float32)) for i in TRAIN}
        oth = {i: _other_uv(straps, ('V_terrace', 'V_crown_loop', 'V_crown_arch'), cams2[i]) for i in TRAIN}
        sc = np.array([22.0, FLOORS * FLOOR_H])
        def prior(x):
            q = x.reshape(-1, 2) * sc; q0 = ctrl0 * sc
            return np.r_[1.0 * (q - q0).ravel(), 2.0 * (q[2:] - 2 * q[1:-1] + q[:-2]).ravel()]
        F = ShapeFit(P3, ctrl0.ravel(), cams2, TRAIN, sk, oth, gate=12.0, prior=prior)
        x = F.solve(outer=3, inner=6, steps=np.tile([2e-3, 1e-3], 11))
        st = dict(by.get('V_terrace', {}), name='V_terrace', ctrl=x.reshape(-1, 2), out=OUTT, closed=False, tier='video', kind='skin')
        by['V_terrace'] = st
    if which in ('both', 'crown'):
        lp = np.asarray(by['V_crown_loop']['ctrl'], float); c0 = lp.mean(0)
        sk = {i: np.load(os.path.join(WORK, 'ev', f'f{i:02d}.npz'))['sk'] for i in TRAIN}
        oth = {i: _other_uv([s_ for s_ in straps if s_.get('kind', 'skin') == 'skin'], ('V_terrace',), cams2[i]) for i in TRAIN}
        # the roof-edge strap and the band below it (hand-built, not fitted) also show in the crown evidence: exclude them
        tt = np.linspace(0, 2 * np.pi, 400)
        roofP = np.concatenate([surf(tt, np.full(400, zz), 0.9)[0] for zz in (1.0, 1.0 - 1.6 / FLOORS)])
        for i in TRAIN: oth[i] = np.concatenate([oth[i], project(cams2[i], roofP)[0]])
        best = None
        for a in (7.5, 9.0):
            for b in (4.5, 6.5):
                for rol in (0.5, 1.1):
                    for yaw in (-0.3, 0.0, 0.3):
                        x0 = np.array([c0[0], c0[1], c0[2], -math.log(5.5 / (a - 4.0) - 1), -math.log(5.0 / (b - 3.0) - 1), yaw, 0.0, rol, 0.0])
                        F = ShapeFit(lambda x: superellipse(x), x0, cams2, TRAIN[::3], sk, oth, gate=20.0)
                        F.gated(x0); cst = F.res(x0) @ F.res(x0)
                        if best is None or cst < best[0]: best = (cst, x0)
        print('loop seed', np.round(best[1], 2))
        x0 = best[1]
        def prior(x): return 0.5 * (x[:3] - x0[:3])
        F = ShapeFit(lambda x: superellipse(x), x0, cams2, TRAIN, sk, oth, gate=20.0, prior=prior)
        x = F.solve(outer=4, inner=6, steps=np.array([0.05, 0.05, 0.05, 5e-3, 5e-3, 2e-3, 2e-3, 2e-3, 2e-2]))
        a, b = 4.0 + 5.5 / (1 + math.exp(-x[3])), 3.0 + 5.0 / (1 + math.exp(-x[4])); ex = 2.0 + 4.0 / (1 + math.exp(-x[8]))
        print('loop centre', np.round(x[:3], 2), 'half-axes', round(a, 2), round(b, 2), 'yaw/pitch/roll deg', np.round(np.degrees(x[5:8]), 1), 'exponent', round(ex, 2))
        ring = superellipse(x, 24)
        by['V_crown_loop'] = dict(name='V_crown_loop', ctrl=ring, out=0.9, closed=True, tier='video', kind='free', superellipse=x.tolist())
        # crown arch: two-sided refit, end held on the loop's INNER side (nearest ring point, pulled 1 m toward the centre)
        ar = np.asarray(by['V_crown_arch']['ctrl'], float); P_ring = superellipse(x, 192); cen = x[:3]
        a0 = ar[0].copy()
        def P3a(y):
            c = y.reshape(-1, 3); return catmull_np(c, 8)
        def prior_a(y):
            c = y.reshape(-1, 3); e = c[-1]; k = np.argmin(((P_ring - e) ** 2).sum(1)); tgt = P_ring[k] + (cen - P_ring[k]) / (np.linalg.norm(cen - P_ring[k]) + 1e-9) * 1.0
            return np.r_[3.0 * (c[0] - a0), 3.0 * (e - tgt), 1.0 * (c[2:] - 2 * c[1:-1] + c[:-2]).ravel()]
        Fa = ShapeFit(P3a, ar.ravel(), cams2, TRAIN, sk, oth, gate=15.0, prior=prior_a)
        y = Fa.solve(outer=3, inner=5, steps=np.full(ar.size, 0.05))
        by['V_crown_arch'] = dict(by['V_crown_arch'], ctrl=y.reshape(-1, 3))
    out = []
    for s_ in straps:
        q = by[s_['name']]; out.append(dict({k: v for k, v in q.items() if k not in ('ctrl', 'ctrl0', 'fixed')}, ctrl=np.asarray(q['ctrl']).tolist()))
    d = json.load(open(path)); d['straps'] = out; json.dump(d, open(path, 'w'), indent=1); print('saved', path)

def two_sided(straps, cam, i, gate=20.0):
    """Held-out two-sided chamfer per strap (full-res px): curve->mask mean and gated mask->curve mean,
    each skeleton pixel attributed to its nearest strap (same evidence source)."""
    srcs = {}
    e = load_obs(i); srcs['skin'] = e['sk']
    f2 = os.path.join(WORK, 'ev', f'f{i:02d}.npz'); srcs['crown'] = np.load(f2)['sk'] if os.path.exists(f2) else e['sk'] & False
    srcs['ter'] = _skel(np.load(os.path.join(WORK, 'ter', f't{i:02d}.npy')).astype(np.float32))
    def src(s_): return 'ter' if s_['name'] == 'V_terrace' else ('crown' if s_.get('kind') == 'free' else 'skin')
    uvs = {}
    for s_ in straps:
        P, nr, _ = strap_pts(s_, 10); uv, z = project(cam, P)
        v = strap_vis(s_, cam, P, nr, 0.25) & (z > 0) & (uv[:, 0] > 2) & (uv[:, 0] < FW - 3) & (uv[:, 1] > 2) & (uv[:, 1] < FH - 3)
        uvs[s_['name']] = uv[v]
    out = {}
    for key in ('skin', 'crown', 'ter'):
        mem = [s_['name'] for s_ in straps if src(s_) == key and len(uvs[s_['name']])]
        if not mem: continue
        D = edt(srcs[key]); ys, xs = np.nonzero(srcs[key]); S = np.stack([xs, ys], 1).astype(float)
        dd = np.stack([_poly_dist(S, uvs[m]) for m in mem], 1) if len(S) else np.zeros((0, len(mem)))
        own = dd.argmin(1) if len(S) else np.zeros(0, int); dmin = dd.min(1) if len(S) else np.zeros(0)
        for k, m in enumerate(mem):
            out[m] = (bilinear(D.astype(np.float32), uvs[m]) * 2.0, dmin[(own == k) & (dmin < gate)] * 2.0)
    return out

def stage_validate2(fitname='fit.json'):
    cams = load_cams(cam_file()); straps, dc, _ = load_fit(os.path.join(WORK, fitname))
    straps = [s_ for s_ in straps if s_.get('tier', 'video') == 'video']
    agg = {s_['name']: ([], []) for s_ in straps}
    for i in HELD:
        for k, (a, b) in two_sided(straps, held_cam(cams, dc, i), i).items(): agg[k][0].append(a); agg[k][1].append(b)
    rep = json.load(open(os.path.join(DOCS, 'validation.json')))
    for k, (a, b) in agg.items():
        a = np.concatenate(a) if a else np.zeros(0); b = np.concatenate(b) if b else np.zeros(0)
        rep.setdefault(k, {})
        rep[k]['two_sided'] = dict(curve_to_mask_mean_px=round(float(a.mean()), 2) if len(a) else None,
                                   mask_to_curve_mean_px=round(float(b.mean()), 2) if len(b) else None,
                                   symmetric_px=round(float((a.mean() + b.mean()) / 2), 2) if len(a) and len(b) else None,
                                   mask_px_attributed=int(len(b)))
    rep['two_sided_note'] = 'held-out frames; mask->curve gated at 40 full-res px, each skeleton pixel attributed to its nearest strap'
    json.dump(rep, open(os.path.join(DOCS, 'validation.json'), 'w'), indent=1)
    for k in agg: print(k, rep[k].get('mean_px'), rep[k]['two_sided'])

# ---------------------------------------------------------------- CLI
if __name__ == '__main__' and len(sys.argv) > 1:
    st, args = sys.argv[1], sys.argv[2:]
    if st == 'evidence': stage_evidence([int(a) for a in args] or None)
    elif 'stage_' + st in globals(): globals()['stage_' + st](*args)
    else: print('unknown stage', st)
