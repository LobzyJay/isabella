# Build a tower-free background plate from the site background, then composite the transparent render over it.
import bpy, numpy as np, sys, os
args = sys.argv[sys.argv.index('--')+1:]; REF, RENDER, OUT = args[:3]
def load(p):
    im = bpy.data.images.load(os.path.abspath(p)); w, h = im.size
    return np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
ref = load(REF); H, W = ref.shape[:2]
# columns clear of the tower in the reference (tower spans ~ x 0.43..0.58; palms ~0.32..0.68 near the ground)
cols = np.r_[0:int(W*0.28), int(W*0.72):W]
plate_row = np.median(ref[:, cols, :3], axis=1)                     # exact per-row colour (sky, horizon haze, misty ground)
plate = np.repeat(plate_row[:, None, :], W, axis=1)
SKYLINE = False   # removed at the user's request
if SKYLINE:
  pass
# tiny distant skyline along the horizon: flat, hazy, deliberately unimportant (rows are bottom-up in Blender)
rng = np.random.default_rng(11)
lum = plate_row.mean(1); hz = int(np.argmax(np.diff(lum[:int(H*0.3)]) ) )    # strongest step up out of the dark ground band
hz = max(hz, int(H*0.06))
haze = plate_row[min(hz + int(H*0.02), H-1)]
x = 0
cx0, cx1 = int(W*0.36), int(W*0.64)          # keep the strip clear behind the tower's base
while SKYLINE and x < W:
    bw = int(rng.integers(int(W*0.003), int(W*0.011))); bh = int(rng.integers(int(H*0.002), int(H*0.010)))
    if rng.random() < 0.06: bh = int(H*rng.uniform(0.012, 0.018))           # a few slightly taller towers
    if not (cx0 < x < cx1):
        col = haze*0.9 + np.array([0.01, 0.01, 0.02])                       # just darker than the haze it sits in
        plate[hz:hz+bh, x:x+bw] = col
        nwin = int(bw*bh/420)
        for _ in range(nwin):                                                 # a few tiny warm windows
            wy = hz + int(rng.integers(1, max(2, bh-1))); wx = x + int(rng.integers(1, max(2, bw-1)))
            plate[wy:wy+2, wx:wx+2] = plate[wy:wy+2, wx:wx+2]*0.4 + np.array([0.75, 0.55, 0.3])*0.6
    x += bw + int(rng.integers(0, int(W*0.006)))
# soften the strip slightly with distance haze (vertical 3-row blend only, no blur on anything else)
band = slice(max(hz-2, 0), hz + int(H*0.045))
if SKYLINE: plate[band] = plate[band]*0.6 + np.repeat(plate_row[band][:, None, :], W, axis=1)*0.4
ren = load(RENDER)
if ren.shape[:2] != (H, W):
    im = bpy.data.images.load(os.path.abspath(RENDER)); im.scale(W, H); ren = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)
a = ren[..., 3:4].copy()
# soft base: fade the render out across the lowest band of the building into the plate's misty ground
ys = np.nonzero(a[..., 0].max(axis=1) > 0.5)[0]
if len(ys):
    lo = ys.min()                                                    # bottom row of the build (blender rows are bottom-up)
    pass   # no 2D fade: grounding is done in 3D (ground fade + mist)
out = plate*(1 - a) + ren[..., :3]*np.where(ren[..., 3:4] > 0, 1, 0)*a/np.maximum(ren[..., 3:4], 1e-4)*np.minimum(ren[..., 3:4], 1)
out = plate*(1 - a) + (ren[..., :3]/np.maximum(ren[..., 3:4], 1e-4))*a
img = bpy.data.images.new('o', W, H); img.pixels = np.dstack([np.clip(out, 0, 1), np.ones((H, W, 1))]).ravel()
img.filepath_raw = os.path.abspath(OUT); img.file_format = 'PNG'; img.save()
