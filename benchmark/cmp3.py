import numpy as np, glob, re
from PIL import Image
import hom
src=open("cmp.py").read()
exec(src[src.index("def srgb2lab"):src.index("def med")])   # srgb2lab + P
ref=Image.open("../ref/ref-ol.jpg").convert("RGB"); RA=np.asarray(ref)
W,H,S=1280,720,5120
c=hom.Hr2c.flatten()[:8]
def to_ref(f):
    a=np.frombuffer(open(f,"rb").read(),np.uint8).reshape(H,S)[:, :W*4].reshape(H,W,4)[:,:,[2,1,0]]
    return np.asarray(Image.fromarray(a.copy()).transform((497,500),Image.PERSPECTIVE,tuple(c),Image.BICUBIC))
def meds(img): return np.array([np.median(img[b[1]:b[3],b[0]:b[2]].reshape(-1,3),0) for b in P.values()])
Rm=meds(RA); rl=srgb2lab(Rm)
rows={}
for f in sorted(glob.glob("caps2/cap_*.raw")):
    n,v=re.search(r"cap_(\d+)_(\w+)",f).groups(); w=to_ref(f); Image.fromarray(w).save(f.replace(".raw","_ref.png"))
    cl=srgb2lab(meds(w)); cl2=cl.copy(); cl2[:,0]*=rl[:,0].mean()/cl[:,0].mean()
    dE=np.linalg.norm(cl2-rl,axis=1); ch=np.hypot(cl[:,1],cl[:,2]).sum()/np.hypot(rl[:,1],rl[:,2]).sum()
    hue=np.degrees(np.arctan2(cl[:,2],cl[:,1])-np.arctan2(rl[:,2],rl[:,1])); hue=(hue+180)%360-180
    rows[f"{n}_{v}"]=dE
    print(f"{n} {v:8s} dE={dE.mean():5.1f}  median={np.median(dE):5.1f} chroma/ref={ch:.2f} hueErr={np.abs(hue).mean():4.1f}deg meanL={cl[:,0].mean():.0f} (ref {rl[:,0].mean():.0f})")
print("\nper patch dE:")
print(f"{'patch':18s}"+"".join(f"{k[:9]:>10s}" for k in rows))
for i,n in enumerate(P): print(f"{n:18s}"+"".join(f"{rows[k][i]:10.1f}" for k in rows))
