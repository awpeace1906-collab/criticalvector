"""Slices a simple 3D body model with a virtual probe. Everything is in centimetres.
World axes: x = across the image at the probe face, z = depth, y = out of the image plane.
A window module supplies scene(X,Y,Z,ctx) -> dict(a=echo strength, sh=list of shadow masks, fl=fluid mask)."""
import numpy as np, cv2, math
from scipy.ndimage import gaussian_filter, map_coordinates
rng=np.random.default_rng(11); N=96
VOL=[(lambda q:(q/q.std()).astype(np.float32))(gaussian_filter(rng.standard_normal((N,N,N)),.55,mode='wrap')) for _ in range(2)]
LOW=(lambda q:(q/q.std()).astype(np.float32))(gaussian_filter(rng.standard_normal((N,N,N)),4,mode='wrap'))
def samp(v,X,Y,Z,vox): return map_coordinates(v,[X/vox,Y/vox,Z/vox],order=1,mode='grid-wrap')
def low(X,Y,Z,s=1.): return samp(LOW,X+7.3,Y+3.1,Z+1.7,.28*s)          # smooth wobble, ~1 cm features
def rot(X,Y,Z,c,ax,deg):
    X,Y,Z=X-c[0],Y-c[1],Z-c[2]
    for a,d in zip(ax,deg):
        k,s=math.cos(math.radians(d)),math.sin(math.radians(d))
        if a=='y': X,Z=k*X-s*Z,s*X+k*Z      # turns within the image plane
        if a=='x': Y,Z=k*Y-s*Z,s*Y+k*Z
        if a=='z': X,Y=k*X-s*Y,s*X+k*Y
    return X,Y,Z
def ell(X,Y,Z,c,r,ax='',deg=()):
    x,y,z=rot(X,Y,Z,c,ax,deg); k0=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2)+1e-6; k1=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)+1e-6
    return k0*(k0-1)/k1
def tube(X,Y,Z,a,b,r0,r1=None):
    r1=r0 if r1 is None else r1; a=np.float32(a); d=np.float32(b)-a; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1)
    return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(r0+(r1-r0)*t)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def st(d,w=.05): return 1/(1+np.exp(np.clip(d/w,-40,40)))                # 1 inside, 0 outside
class Probe:
    def __init__(s,kind='curvi',depth=16,half=33,R=5.,width=4.,nt=260,nr=520):
        s.kind,s.depth,s.nt,s.nr=kind,depth,nt,nr; s.half=math.radians(half); s.R=0.05 if kind=='phased' else R; s.width=width
        s.t=np.linspace(-1,1,nt,dtype=np.float32); s.r=np.linspace(0,depth,nr,dtype=np.float32)
    def grid(s,x0=0,y0=0,tilt=0,rock=0,z0=0):
        T,Rr=np.meshgrid(s.t,s.r)
        if s.kind=='linear': U,V=T*s.width/2,Rr
        else: a=T*s.half; U,V=(s.R+Rr)*np.sin(a),(s.R+Rr)*np.cos(a)-s.R*math.cos(0)
        k=math.radians(rock); U,V=U*math.cos(k)+V*math.sin(k),V*math.cos(k)-U*math.sin(k); p=math.radians(tilt)
        return (x0+U).astype(np.float32),(y0+V*math.sin(p)).astype(np.float32),(z0+V*math.cos(p)).astype(np.float32),T,Rr
    def image(s,scene,ctx,W=640,H=480,seed=0,**pose):
        X,Y,Z,T,Rr=s.grid(**pose); o=scene(X,Y,Z,Rr,T,ctx); dr=s.r[1]
        n=[samp(v,X,Y,Z,.055 if s.kind!='linear' else .022) for v in VOL]
        n=[cv2.GaussianBlur(q,(0,0),sigmaX=1.5,sigmaY=.9) for q in n]; sp=np.hypot(*n); sp/=np.sqrt((sp**2).mean())
        amp=cv2.GaussianBlur(o['a'].astype(np.float32),(0,0),sigmaX=1.1,sigmaY=.7)
        at=np.ones_like(amp)
        if 'fl' in o: at*=np.exp(np.minimum(np.cumsum(o['fl'],0)*dr*.16,.75))
        for m,f,soft in o.get('sh',[]):                                      # everything deep to the mask is multiplied by f
            q=np.clip(np.cumsum(m,0)*dr/.12,0,1); q=cv2.GaussianBlur(q.astype(np.float32),(0,0),sigmaX=soft,sigmaY=.5); at*=1-(1-f)*q
        b=20*np.log10(amp*at*(.25+.75*sp if s.kind!='x' else sp)+.0016*(1+Rr/s.depth)*(.5+sp)+1e-5)
        g=np.clip((b+47)/47,0,1)**1.55*1.08; g*=(1-.18*Rr/s.depth)
        return s.scan(g.astype(np.float32),W,H)
    def frame(s,W,H):
        if s.kind=='linear': k=min((W-8)/s.width,(H-8)/s.depth); return k,W/2,4.
        top=s.R*(1-math.cos(s.half)); tall=s.depth+top; wide=2*(s.R+s.depth)*math.sin(s.half); k=min((W-6)/wide,(H-10)/tall); return k,W/2,5.+top*k*0
    def scan(s,g,W,H):
        k,cx,ty=s.frame(W,H); xx,yy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); u,v=(xx-cx)/k,(yy-ty)/k
        if s.kind=='linear': t,r=u/(s.width/2),v
        else: v=v+s.R*math.cos(s.half); t,r=np.arctan2(u,v)/s.half,np.hypot(u,v)-s.R
        im=cv2.remap(g,(t+1)/2*(s.nt-1),r/s.depth*(s.nr-1),cv2.INTER_LINEAR,borderValue=0)
        m=((np.abs(t)<=1)&(r>=0)&(r<=s.depth)).astype(np.float32); return np.clip(im*cv2.GaussianBlur(m,(0,0),.7)*m*255,0,255).astype(np.uint8)
    def px(s,u,v,W=640,H=480):   # image position (cm across, cm deep on the centre line) -> fraction of the picture
        k,cx,ty=s.frame(W,H); return ((cx+u*k)/W,(ty+(v+(0 if s.kind=='linear' else s.R*(1-math.cos(s.half))))*k)/H)
def rim(d,Rr,w=.07,floor=.3):       # bright skin of a surface, strongest where the beam meets it square on
    c=np.abs(np.gradient(d,axis=0)/(Rr[1,0]-Rr[0,0])); return np.exp(-(d/w)**2)*(floor+(1-floor)*np.clip(c,0,1)**2)
def wall(a,X,Y,Z,Rr,t=1.8):         # skin, fat and muscle layers
    h=Rr+.16*low(X,Y,Z,1.5); q=low(X,Y,Z,.5); lay=.17+.05*q+.09*np.clip(np.sin(h*8.5+low(X,Y,Z)*2.2),0,1)*(.6+.5*q)+.35*np.exp(-((h-.22)/.08)**2)+.38*np.exp(-((h-t*.60)/.05)**2)*np.clip(.8+.5*q,0,1.4)+.42*np.exp(-((h-t)/.06)**2)
    k=st(Rr-t-.05*low(X,Y,Z),.06); return a*(1-k)+np.clip(lay,.02,1)*k
def fluid(a,fl,f): f=np.clip(f,0,1); return a*(1-f)+.0012*f,np.maximum(fl,f)
def bones(a,X,Y,Z,Rr,xs,z=1.25,w=.62,h=.38):
    m=np.zeros_like(a)
    for rx in xs: d=ell(X,Y*.12,Z,(rx,0,z),(w,1,h)); a=a+.7*rim(d,Rr,.06,.3)*(Z<z+.05); m=np.maximum(m,st(d,.04))
    return a,m
def vessels(a,X,Y,Z,w2,inside,V):
    for p,q,r0,r1,b in V: t=tube(X,Y,Z,p,q,r0,r1)+.03*w2; a=a*(1-st(t,.03)*st(inside)*.97)+b*np.exp(-((t-.05)/.05)**2)*st(inside+.2)
    return a
def kidney(a,X,Y,Z,Rr,w,w2,c,deg,k=1.):
    r=(5.2*k,2.6*k,2.45*k); x,y,z=rot(X,Y,Z,c,'y',(deg,)); d=ell(X,Y,Z,c,r,'y',(deg,))+.05*w; s=ell(X,Y,Z,c,(3.2*k,1.25*k,1.0*k),'y',(deg,))+.32*w2
    m=st(d); a=a+(.090+.012*w-a)*m; g=np.arctan2(z/r[2],x/r[0]); rr=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2); a=a*(1-.6*np.clip(np.cos(g*8)*1.6-.3,0,1)*np.exp(-((rr-.66)/.13)**2)*m)
    a=a+(.34+.12*w2-a)*st(s,.14)*m; return a+.50*rim(d,Rr,.05,.2),d,(x,y,z)
def interp(K,u): K=np.array(K,float); return [float(np.interp(u,K[:,0],K[:,i])) for i in range(1,K.shape[1])]
