import numpy as np
from PIL import Image
ref=Image.open("../ref/ref-ol.jpg").convert("RGB")
W,H,S=1280,720,5120
def load(f):
    return np.frombuffer(open(f,"rb").read(),np.uint8).reshape(H,S)[:, :W*4].reshape(H,W,4)[:,:,[2,1,0]]
def grad(g):
    gy,gx=np.gradient(g.astype(float)); return np.hypot(gx,gy)
def xcorr(a,t):
    sh=(a.shape[0]+t.shape[0],a.shape[1]+t.shape[1])
    A=np.fft.rfft2(a-a.mean(),sh); T=np.fft.rfft2(t-t.mean(),sh)
    return np.fft.irfft2(A*np.conj(T),sh)
def align(cam):
    g=grad(np.asarray(Image.fromarray(cam).convert("L").resize((640,360))))
    best=None
    for s in np.arange(0.58,0.68,0.005):   # ref->half-res cam scale
        n=int(500*s*0.88)                  # top 88% of the ref (cover is cut off at the bottom)
        t=ref.crop((0,0,497,int(500*0.88))).resize((int(497*s),n))
        tg=grad(np.asarray(t.convert("L")))
        c=xcorr(g,tg); th,tw=tg.shape
        ii=np.pad(np.cumsum(np.cumsum(g**2,0),1),((1,0),(1,0)))
        e=ii[th:,tw:]-ii[:-th,tw:]-ii[th:,:-tw]+ii[:-th,:-tw]
        c=c[:g.shape[0]-th+1,:g.shape[1]-tw+1]/np.sqrt(e+1e-6)/np.linalg.norm(tg-tg.mean())
        y,x=np.unravel_index(np.argmax(c),c.shape); sc=c[y,x]
        if best is None or sc>best[0]: best=(sc,s,x,y)
    return best
def srgb2lab(rgb):
    c=rgb/255.0; c=np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
    M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]); xyz=c@M.T/np.array([.9505,1,1.089])
    f=np.where(xyz>0.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
# patches in reference coords (x0,y0,x1,y1); chosen as flat areas
P={"red banner":(10,8,110,38),"teal sky L":(15,110,85,170),"teal sky R":(400,110,485,170),
   "green grass":(262,440,305,485),"yellow cowboy hat":(385,200,440,225),"red fire hat":(45,212,115,240),
   "left face skin":(50,275,105,300),"blue shirt":(130,370,230,400),"lilac body":(325,400,445,430),
   "police blue":(235,255,320,268),"dark body":(40,325,110,355)}
def med(img,box,sc,ox,oy,full):  # box in ref coords -> median RGB in image
    x0,y0,x1,y1=[int(v) for v in box]
    if full: return np.median(np.asarray(img)[y0:y1,x0:x1].reshape(-1,3),0)
    # cam image is 1280x720; alignment found on 640x360 -> *2
    k=2*sc
    X0,X1,Y0,Y1=int(ox*2+x0*k),int(ox*2+x1*k),int(oy*2+y0*k),int(oy*2+y1*k)
    return np.median(img[Y0:Y1,X0:X1].reshape(-1,3),0)
R={n:med(ref,b,1,0,0,True) for n,b in P.items()}
files={"none":"caps/cap_none.raw","current":"caps/cap_current1.raw","full":"caps/cap_full2.raw","half":"caps/cap_half3.raw","none2":"caps/cap_none4.raw","current2":"caps/cap_current5.raw"}
res={}
for k,f in files.items():
    cam=load(f); sc,s,x,y=align(cam)
    C={n:med(cam,b,s,x,y,False) for n,b in P.items()}
    names=list(P); rl=srgb2lab(np.array([R[n] for n in names])); cl=srgb2lab(np.array([C[n] for n in names]))
    # exposure normalise: scale L so mean L matches (lighting differs); keep a,b
    cl2=cl.copy(); cl2[:,0]=cl[:,0]*(rl[:,0].mean()/cl[:,0].mean())
    dE=np.linalg.norm(cl2-rl,axis=1); dC=np.linalg.norm(cl2[:,1:]-rl[:,1:],axis=1)
    chroma_ref=np.hypot(rl[:,1],rl[:,2]); chroma_cam=np.hypot(cl[:,1],cl[:,2])
    res[k]=(dE,dC,chroma_cam/np.maximum(chroma_ref,1),cl[:,0].mean(),(s,x,y,round(float(sc),2)))
    print(f"{k:9s} align s={s:.2f} at ({x},{y})  dE={dE.mean():5.1f}  chromaOnly={dC.mean():5.1f}  chroma/ref={ (chroma_cam.sum()/chroma_ref.sum()):.2f}  meanL={cl[:,0].mean():.0f} (ref {rl[:,0].mean():.0f})")
print("\nper patch dE (exposure-normalised)")
print(f"{'patch':18s}"+"".join(f"{k:>9s}" for k in res))
for i,n in enumerate(P): print(f"{n:18s}"+"".join(f"{res[k][0][i]:9.1f}" for k in res))
