"""Local finish for the views that were not sent to the image model: ragged edges, lateral speckle, softer contrast. usage: soften.py <id>..."""
import sys,cv2,numpy as np
def fan(b):   # the scan sector: tissue plus the black chambers it encloses
    t=(np.abs(cv2.imread(b).astype(int)-(13,8,5)).max(2)>1).astype(np.uint8); t=cv2.morphologyEx(cv2.copyMakeBorder(t,20,20,20,20,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))[20:-20,20:-20]
    c,_=cv2.findContours(t,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); m=np.zeros_like(t); cv2.drawContours(m,[q for q in c if cv2.contourArea(q)>3000],-1,1,-1); return cv2.erode(m,np.ones((5,5),np.uint8)).astype(np.float32)
def fill(b,m):   # extend tissue past the sector so edge warping never exposes background
    o=(m<.5).astype(np.uint8); _,l=cv2.distanceTransformWithLabels(o,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); v=np.zeros(l.max()+1,np.float32); v[l[o==0]]=b[o==0]; return np.where(o==1,v[l],b)
rng=np.random.default_rng(7)
for k in sys.argv[1:]:
    b=cv2.imread(f'base/{k}.png',0).astype(np.float32); H,W=b.shape; mask=fan(f'base/{k}.png'); mm=k.startswith('s04')
    b0=b; b=b if mm else fill(b,mask)
    n=lambda s,a:(lambda q:q/q.std()*a)(cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),s))
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); d=0 if mm else 1
    g=cv2.remap(b,xx+d*(n(16,3.2)+n(5,1.3)),yy+d*(n(16,3.2)+n(5,1.3)),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    if not mm: g=.35*g+.65*cv2.blur(g,(7,2)); g=np.clip(g*(1+n(40,.16)),0,None)**1.12*.55
    else: g=.6*g+.4*cv2.blur(g,(5,1))
    mask=cv2.GaussianBlur(mask,(0,0),.8); g=np.clip(g,0,255)*mask+b0*(1-mask); g=g.astype(np.uint8); cv2.imwrite(f'refined/{k}.jpg',cv2.merge([g,g,g]))
