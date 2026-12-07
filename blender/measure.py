# Silhouette measurement of the 8 turnaround views -> per-view edge profiles
import bpy, numpy as np, json, os, sys
d = os.path.abspath('ref')
views = []
for i in range(8):
    im = bpy.data.images.load(f'{d}/turn_{i}.png'); w, h = im.size
    px = np.array(im.pixels[:]).reshape(h, w, 4)[::-1, :, :3]   # top row first
    lum = px @ np.array([.3, .59, .11])
    mask = lum > 0.2
    blue = (px[..., 2] > px[..., 0] + 0.12) & mask
    views.append((mask, blue))
h, w = views[0][0].shape
# axis column: median of mask columns over all views
allx = np.concatenate([np.nonzero(m)[1] for m, _ in views]); cx0 = np.median(allx)
out = []
for i, (m, b) in enumerate(views):
    rows = []
    for y in range(h):
        xs = np.nonzero(m[y])[0]
        if len(xs) == 0: rows.append(None); continue
        # contiguous run around the axis (ignores UI text off to the side)
        c = int(round(cx0)); 
        if not m[y, c]:
            near = xs[np.argmin(abs(xs - c))]
            if abs(near - c) > 25: rows.append(None); continue
            c = near
        L = c
        while L > 0 and (m[y, L-1] or m[y, max(L-3,0):L].any()): L -= 1
        R = c
        while R < w-1 and (m[y, R+1] or m[y, R+1:min(R+4,w)].any()): R += 1
        bx = np.nonzero(b[y, L:R+1])[0]
        rows.append([int(L), int(R), (float(bx.mean()+L) if len(bx) > 3 else None)])
    ys = [y for y, r in enumerate(rows) if r]
    out.append({'rows': rows, 'top': ys[0], 'bot': ys[-1]})
json.dump({'w': w, 'h': h, 'cx0': float(cx0), 'views': out}, open('ref/silhouettes.json', 'w'))
for i, v in enumerate(out):
    r = [x for x in v['rows'] if x]
    widths = [x[1]-x[0] for x in r]
    print('VIEW', i, 'top', v['top'], 'bot', v['bot'], 'height', v['bot']-v['top'], 'maxW', max(widths), 'medW', int(np.median(widths)))
