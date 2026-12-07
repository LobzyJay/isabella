# IoU of our silhouette vs the transparent hero cutout, over a set of azimuths
import bpy, numpy as np, sys, os, json
args = sys.argv[sys.argv.index('--')+1:]; D, REF, N = args[0], args[1], int(args[2])
def load(p, alpha):
    im = bpy.data.images.load(p); w, h = im.size
    px = np.array(im.pixels[:]).reshape(h, w, 4)[::-1]
    m = px[..., 3] > 0.5 if alpha else px[..., :3].mean(-1) > 0.5
    ys, xs = np.nonzero(m); m = m[ys.min():ys.max()+1, xs.min():xs.max()+1]
    H = 400; W = int(round(m.shape[1]*H/m.shape[0]))
    yi = (np.arange(H)*m.shape[0]/H).astype(int); xi = (np.arange(W)*m.shape[1]/W).astype(int)
    return m[yi][:, xi]
ref = load(REF, True)
def iou(a, b):
    W = max(a.shape[1], b.shape[1]); pa = np.zeros((400, W), bool); pb = np.zeros((400, W), bool)
    oa = (W-a.shape[1])//2; ob = (W-b.shape[1])//2
    pa[:, oa:oa+a.shape[1]] = a; pb[:, ob:ob+b.shape[1]] = b
    return (pa & pb).sum()/(pa | pb).sum(), pa, pb
res = []
for i in range(N):
    m = load(f'{D}/fit_v{i}.png', False); v, pa, pb = iou(ref, m)
    # region scores: crown = top 18%, body, podium = bottom 15%
    reg = {}
    for name, sl in (('crown', slice(0, 72)), ('body', slice(72, 340)), ('podium', slice(340, 400))):
        a, b = pa[sl], pb[sl]; reg[name] = round(float((a & b).sum()/max((a | b).sum(), 1)), 3)
    res.append((i, round(float(v), 4), reg, ref.shape[1]/400, m.shape[1]/400))
for r in res: print('FIT', r)
