import bpy, numpy as np, os, sys
D, OUT = sys.argv[sys.argv.index('--')+1:][:2]
def mask(p, alpha):
    im=bpy.data.images.load(p); w,h=im.size; px=np.array(im.pixels[:]).reshape(h,w,4)
    m = px[...,3]>0.5 if alpha else px[...,:3].mean(-1)>0.5
    ys,xs=np.nonzero(m); m=m[ys.min():ys.max()+1, xs.min():xs.max()+1]
    H=500; W=int(m.shape[1]*H/m.shape[0]); yi=(np.arange(H)*m.shape[0]/H).astype(int); xi=(np.arange(W)*m.shape[1]/W).astype(int)
    return m[yi][:,xi]
a=mask(os.path.abspath('ref/SOURCE_OF_TRUTH_cutout.webp'),True); b=mask(D+'/fit_v0.png',False)
W=max(a.shape[1],b.shape[1]); out=np.zeros((500,W*2+20,4)); out[...,3]=1
for i,m in enumerate((a,b)):
    o=i*(W+20)+(W-m.shape[1])//2; out[:,o:o+m.shape[1],:3]=m[...,None]*0.9
img=bpy.data.images.new('s',out.shape[1],500); img.pixels=out.ravel(); img.filepath_raw=os.path.abspath(OUT); img.file_format='PNG'; img.save()
