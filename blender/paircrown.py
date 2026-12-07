import bpy, numpy as np, os, sys
ME, OUT = sys.argv[sys.argv.index('--')+1:][:2]
src=bpy.data.images.load(os.path.abspath('ref/SOURCE_OF_TRUTH_cutout.webp')); w,h=src.size
px=np.array(src.pixels[:]).reshape(h,w,4); crop=px[int(h*0.77):].copy(); crop[...,3]=1
H=600; a=bpy.data.images.new('a',crop.shape[1],crop.shape[0]); a.pixels=crop.ravel(); a.scale(int(crop.shape[1]*H/crop.shape[0]),H)
c=bpy.data.images.load(ME); cw,ch=c.size; c.scale(int(cw*H/ch),H)
aw,cw=a.size[0],c.size[0]; o=bpy.data.images.new('p',aw+cw,H); bf=np.zeros((H,aw+cw,4),dtype=np.float32)
bf[:,:aw]=np.array(a.pixels[:]).reshape(H,aw,4); bf[:,aw:]=np.array(c.pixels[:]).reshape(H,cw,4); bf[...,3]=1
o.pixels=bf.ravel(); o.filepath_raw=os.path.abspath(OUT); o.file_format='PNG'; o.save()
