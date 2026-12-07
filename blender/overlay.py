import bpy, numpy as np, os, sys
D = sys.argv[sys.argv.index('--')+1]; ref = os.path.abspath('ref')
tiles = []; ious = []
for i in range(8):
    a = bpy.data.images.load(f'{ref}/turn_{i}.png'); b = bpy.data.images.load(f'{D}/sil_v{i}.png')
    h, w = 350, 220
    A = np.array(a.pixels[:]).reshape(h, w, 4)[..., :3] @ [.3, .59, .11] > 0.2
    B = np.array(b.pixels[:]).reshape(h, w, 4)[..., :3].mean(-1) > 0.5
    A[:20] = False; A[:, :0] = False
    body = slice(0, 350 - 330 + 0)  # rows bottom-up in blender pixels: crop podium rows (<20 from bottom)
    A[:20] = B[:20] = False
    inter = (A & B).sum(); uni = (A | B).sum(); ious.append(inter/uni)
    t = np.zeros((h, w, 4)); t[..., 3] = 1
    t[A & ~B] = [1, 0.25, 0.2, 1]; t[B & ~A] = [0.2, 0.8, 1, 1]; t[A & B] = [0.85, 0.85, 0.85, 1]
    tiles.append(t)
out = bpy.data.images.new('o', 220*8, 350); out.pixels = np.concatenate(tiles, 1).ravel()
out.filepath_raw = f'{D}/overlay.png'; out.file_format = 'PNG'; out.save()
print('IOU', [round(x, 3) for x in ious], 'mean', round(float(np.mean(ious)), 3))
