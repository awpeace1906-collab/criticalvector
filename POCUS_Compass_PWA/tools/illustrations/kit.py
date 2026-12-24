"""Draws the POCUS app illustrations. Run `python3 cardiac.py` and `python3 rest.py` here; JPEGs go to out/."""
import os; [os.makedirs(d,exist_ok=True) for d in('out','base','labels')]
import cairocffi as cairo, numpy as np, cv2, math
R=np.random.default_rng(7)
TEAL=(0.24,0.80,0.76); AMB=(0.96,0.72,0.26); RED=(0.95,0.36,0.34); WHT=(0.96,0.97,0.98); BLU=(0.42,0.68,0.98)
def smooth(c,p,closed=True):
    n=len(p); c.move_to(*p[0])
    rng=range(n) if closed else range(n-1)
    for i in rng:
        g=(lambda k:p[k%n]) if closed else (lambda k:p[min(max(k,0),n-1)])
        a,b,d,e=g(i-1),g(i),g(i+1),g(i+2)
        c.curve_to(b[0]+(d[0]-a[0])/6,b[1]+(d[1]-a[1])/6,d[0]-(e[0]-b[0])/6,d[1]-(e[1]-b[1])/6,*d)
    if closed: c.close_path()
class P:
    """One simulated B-mode or M-mode panel. Coordinates are fractions of the panel."""
    def __init__(s,w,h,kind='curvi',base=.34,half=None):
        s.w,s.h,s.kind=w,h,kind; s.S=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h); s.c=cairo.Context(s.S)
        s.c.set_source_rgb(base,base,base); s.c.paint(); s.lab=[]; s.fx=[]; s.sp=1.0
        k=h
        if kind=='phased': s.ax,s.ay,s.r0,s.r1,s.half=.5*w,.03*h,.0*k,.94*k,math.radians(half or 40)
        elif kind=='curvi': s.ax,s.ay,s.r0,s.r1,s.half=.5*w,-.30*h,.36*k,1.27*k,math.radians(half or 31)
        elif kind=='tv': s.ax,s.ay,s.r0,s.r1,s.half=.5*w,-.02*h,.12*k,.99*k,math.radians(half or 55)
    def q(s,p): return [(x*s.w,y*s.h) for x,y in p]
    def fill(s,p,g,sm=True):
        p=s.q(p)
        if sm: smooth(s.c,p)
        else:
            s.c.move_to(*p[0]); [s.c.line_to(*k) for k in p[1:]]; s.c.close_path()
        s.c.set_source_rgb(g,g,g); s.c.fill()
    def line(s,p,g,w=3,sm=True,closed=False):
        p=s.q(p)
        if sm and len(p)>2: smooth(s.c,p,closed)
        else: s.c.move_to(*p[0]); [s.c.line_to(*k) for k in p[1:]]
        s.c.set_line_width(w); s.c.set_line_cap(cairo.LINE_CAP_ROUND); s.c.set_source_rgb(g,g,g); s.c.stroke()
    def ell(s,x,y,rx,ry,g,rot=0,rim=None,rw=3):
        c=s.c; c.save(); c.translate(x*s.w,y*s.h); c.rotate(math.radians(rot)); c.scale(rx*s.w,ry*s.h); c.arc(0,0,1,0,2*math.pi); c.restore()
        c.set_source_rgb(g,g,g); c.fill_preserve() if rim else c.fill()
        if rim: c.set_line_width(rw); c.set_source_rgb(rim,rim,rim); c.stroke()
    def shade(s,x0,x1,y,f,soft=9): s.fx.append((x0,x1,y,f,soft))     # shadow (f<1) or enhancement (f>1) deep to a reflector, along the beam
    # curved-probe helpers: t = -1..1 across the fan, d = 0..1 depth from the probe face
    def pt(s,t,d):
        r=s.r0+d*(s.r1-s.r0); a=t*s.half; return ((s.ax+r*math.sin(a))/s.w,(s.ay+r*math.cos(a))/s.h)
    def arc(s,d,t0,t1,g,w=3): s.line([s.pt(t0+(t1-t0)*i/24,d) for i in range(25)],g,w,False)
    def band(s,d0,d1,g,t0=-1.05,t1=1.05): s.fill([s.pt(t0+(t1-t0)*i/24,d0) for i in range(25)]+[s.pt(t1-(t1-t0)*i/24,d1) for i in range(25)],g,False)
    def beam(s,t0,t1,d,f,soft=9): s.fx.append(('ang',t0*s.half,t1*s.half,s.r0+d*(s.r1-s.r0),f,soft))
    def polar(s):
        yy,xx=np.mgrid[0:s.h,0:s.w].astype(np.float32)
        if s.kind in('linear','m'): return xx,yy,None
        dx,dy=xx-s.ax,yy-s.ay; return np.arctan2(dx,dy),np.hypot(dx,dy),(xx,yy)
    def render(s):
        E=np.frombuffer(s.S.get_data(),np.uint8).reshape(s.h,s.S.get_stride()//4,4)[:,:s.w,0].astype(np.float32)/255
        E=cv2.GaussianBlur(E,(0,0),1.1)
        a,b,_=s.polar(); nr,nt=s.h,s.w
        def n(): return cv2.GaussianBlur(R.normal(size=(nr,nt)).astype(np.float32),(0,0),sigmaX=2.0,sigmaY=.95)
        N=np.hypot(n(),n()); N/=N.mean()
        if s.kind=='m':
            Z=np.hypot(cv2.GaussianBlur(R.normal(size=(nr,nt)).astype(np.float32),(0,0),sigmaX=2.6,sigmaY=.7),cv2.GaussianBlur(R.normal(size=(nr,nt)).astype(np.float32),(0,0),sigmaX=2.6,sigmaY=.7)); N=Z/Z.mean()
        elif s.kind!='linear':
            mx=((a/s.half+1)/2*(nt-1)).astype(np.float32); my=(b/ s.r1*(nr-1)).astype(np.float32); N=cv2.remap(N,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        O=E*(1-.62*s.sp+.62*s.sp*N)
        for q in s.fx:
            if q[0]=='ang':
                _,t0,t1,r,f,soft=q; k=soft/r; m=np.clip(np.minimum(a-t0,t1-a)/k+.5,0,1)*np.clip((b-r)/soft+.5,0,1); O*=1+(f-1)*m; continue
            x0,x1,y,f,soft=q
            if s.kind in('linear','m'):
                m=np.clip(np.minimum(a-x0*s.w,x1*s.w-a)/soft+.5,0,1)*np.clip((b-y*s.h)/soft+.5,0,1)
            else:
                t0=math.atan2(x0*s.w-s.ax,y*s.h-s.ay); t1=math.atan2(x1*s.w-s.ax,y*s.h-s.ay); r=math.hypot((x0+x1)/2*s.w-s.ax,y*s.h-s.ay); k=soft/r
                m=np.clip(np.minimum(a-t0,t1-a)/k+.5,0,1)*np.clip((b-r)/soft+.5,0,1)
            O*=1+(f-1)*m
        if s.kind not in('linear','m'):
            M=np.clip((s.half-np.abs(a))*b/1.5,0,1)*np.clip((s.r1-b)/1.5,0,1)*np.clip((b-s.r0)/1.5,0,1)
            O*=M*(1.08-.30*np.clip((b-s.r0)/(s.r1-s.r0),0,1))
        g=(np.clip(O,0,1)**.95*255).astype(np.uint8); return g
    # labels: text at (tx,ty), pointing to (x,y)
    def t(s,txt,tx,ty,x=None,y=None,col=WHT,size=19,al='c'): s.lab.append((txt,tx,ty,x,y,col,size,al))
LOCAL={'s01-1','s02-7','s02-13','s04-14','s04-16'}   # drawn and finished here, never sent to the image model
def compose(name,panels,W=1000,H=720,extra=None,note=True):
    im=np.zeros((H,W,4),np.uint8); im[:,:,0],im[:,:,1],im[:,:,2]=13,8,5
    for p,x,y in panels:
        g=p.render(); r=im[y:y+p.h,x:x+p.w,:3]; np.maximum(r,g[:,:,None],out=r)
    cv2.imwrite(f'base/{name}.png',im[:,:,:3])               # label-free drawing
    rf=f'refined/{name}.jpg'                                   # optional refined raster, same framing
    if os.path.exists(rf): im[:,:,:3]=cv2.resize(cv2.imread(rf),(W,H),interpolation=cv2.INTER_AREA)
    S=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(S)     # labels only, transparent
    c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD)
    def text(tx,x,y,col,size,al='c'):
        c.set_font_size(size); ls=tx.split('\n')
        for i,l in enumerate(ls):
            e=c.text_extents(l); X=x-e[2]/2 if al=='c' else (x-e[2] if al=='r' else x); Y=y+size*.36+(i-(len(ls)-1)/2)*size*1.2
            c.move_to(X,Y); c.text_path(l); c.set_source_rgba(0,0,0,.8); c.set_line_width(5); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
            c.move_to(X,Y); c.set_source_rgb(*col); c.show_text(l)
    for p,ox,oy in panels:
        for txt,tx,ty,x,y,col,size,al in p.lab:
            A=(ox+tx*p.w,oy+ty*p.h)
            if x is not None:
                B=(ox+x*p.w,oy+y*p.h); c.set_font_size(size); w=max(c.text_extents(l)[2] for l in txt.split('\n')); h=size*1.2*len(txt.split('\n'))
                cx=A[0] if al=='c' else (A[0]-w/2 if al=='r' else A[0]+w/2); d=(B[0]-cx,B[1]-A[1]); L=math.hypot(*d) or 1
                k=min((w/2+7)/abs(d[0]) if d[0] else 9,(h/2+5)/abs(d[1]) if d[1] else 9)
                if k<1:
                    st=(cx+d[0]*k,A[1]+d[1]*k)
                    for lw,cc in((5,(0,0,0)),(2.2,col)):
                        c.set_line_width(lw); c.set_source_rgba(*cc,.9); c.move_to(*st); c.line_to(*B); c.stroke()
                        an=math.atan2(B[1]-st[1],B[0]-st[0])
                    c.move_to(*B); c.line_to(B[0]-13*math.cos(an-.4),B[1]-13*math.sin(an-.4)); c.line_to(B[0]-13*math.cos(an+.4),B[1]-13*math.sin(an+.4)); c.close_path(); c.set_source_rgb(*col); c.fill()
            text(txt,*A,col,size,al)
    if extra: extra(c,text)
    S.write_to_png(f'labels/{name}.png')
    ov=np.frombuffer(S.get_data(),np.uint8).reshape(H,W,4).astype(np.float32); S.finish()
    T=cairo.ImageSurface.create_for_data(bytearray(im.tobytes()),cairo.FORMAT_RGB24,W,H,W*4); c=cairo.Context(T)
    c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD)
    if note: text('Teaching illustration, not a patient scan' if name in LOCAL else 'AI-refined teaching illustration, not a patient scan',W-12,H-14,(.55,.62,.70),13,'r')
    buf=np.frombuffer(T.get_data(),np.uint8).reshape(H,W,4)[:,:,:3]
    os.makedirs('both',exist_ok=True); cv2.imwrite(f'both/{name}.jpg',(buf*(1-ov[:,:,3:]/255)+ov[:,:,:3]).clip(0,255).astype(np.uint8))
    cv2.imwrite(f'out/{name}.jpg',buf,[cv2.IMWRITE_JPEG_QUALITY,86])
