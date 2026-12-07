import bpy, numpy as np, sys
D, REF, I = sys.argv[sys.argv.index('--')+1:][:3]
def mask(p, alpha):
    im = bpy.data.images.load(p); w, h = im.size
    px = np.array(im.pixels[:]).reshape(h, w, 4)[::-1]
    m = px[..., 3] > 0.5 if alpha else px[..., :3].mean(-1) > 0.5
    ys, xs = np.nonzero(m); return m[ys.min():ys.max()+1]
for name, m in (('REF', mask(REF, True)), ('OUR', mask(f'{D}/fit_v{I}.png', False))):
    H = m.shape[0]; row = []
    for f in (0.0, 0.03, 0.06, 0.1, 0.15, 0.3, 0.5, 0.7, 0.8, 0.85, 0.88, 0.92, 0.96, 0.99):
        xs = np.nonzero(m[int(f*(H-1))])[0]; row.append((f, round((xs.max()-xs.min())/H, 3) if len(xs) else 0, round((xs.min()+xs.max())/2/H, 3) if len(xs) else 0))
    print(name, 'H', H, row)
