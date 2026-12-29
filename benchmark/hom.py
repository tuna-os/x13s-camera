import numpy as np
from PIL import Image
pairs=[((272,243),(706,382)),((403,263),(905,408)),((8,262),(312,398)),((95,118),(428,175)),
       ((100,288),(447,432)),((360,350),(825,527)),((415,185),(935,292))]
def dlt(src,dst):
    A=[]
    for (x,y),(u,v) in zip(src,dst):
        A+= [[x,y,1,0,0,0,-u*x,-u*y,-u],[0,0,0,x,y,1,-v*x,-v*y,-v]]
    h=np.linalg.svd(np.array(A,float))[2][-1]; return (h/h[-1]).reshape(3,3)
Hr2c=dlt([p[0] for p in pairs],[p[1] for p in pairs]); Hc2r=np.linalg.inv(Hr2c); Hc2r/=Hc2r[2,2]
def warp_ref_to_cam(ref,size=(1280,720)):
    c=Hc2r.flatten()[:8]; return ref.transform(size,Image.PERSPECTIVE,tuple(c),Image.BICUBIC)
def pt(H,x,y): p=H@np.array([x,y,1.]); return p[:2]/p[2]
if __name__=="__main__":
    ref=Image.open("../ref/ref-ol.jpg").convert("RGB")
    res=[np.linalg.norm(pt(Hr2c,*s)-np.array(d)) for s,d in pairs]; print("landmark fit residual px:",np.round(res,1))
    w=warp_ref_to_cam(ref); cam=Image.open("caps2/cap_2_current.png") if False else None
    W,H,S=1280,720,5120
    a=np.frombuffer(open("caps2/cap_2_current.raw","rb").read(),np.uint8).reshape(H,S)[:, :W*4].reshape(H,W,4)[:,:,[2,1,0]]
    cam=Image.fromarray(a.copy()); m=np.asarray(w.convert("L"))>0
    ov=np.asarray(cam).astype(float); wv=np.asarray(w).astype(float)
    # edge overlay: show the reference at 50% on the camera image
    mix=ov.copy(); inside=(np.asarray(w).sum(2)>0)
    mix[inside]=0.5*ov[inside]+0.5*wv[inside]
    Image.fromarray(mix.astype(np.uint8)).save("overlay.png")
