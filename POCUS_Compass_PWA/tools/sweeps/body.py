from engine import *
PR=Probe('curvi',depth=16,half=34,R=5)
def spine(a,X,Y,Z,w,vis,z=13.4):
    v=z+.35*np.abs(np.sin((X+.4)*math.pi/2.9))+.10*w; a=a+.8*np.exp(-((Z-v)/.13)**2)*np.clip(1.25-np.abs(Y+1.2)*.28,0,1)*vis; return a*(1-.86*st(v+.15-Z,.08)*vis)
def chest(a,fl,X,Y,Z,Rr,w,w2,dia,pos,lungc):
    """Above the diaphragm. Clear: aerated lung, so only a mirror of the organ below and no spine. Positive: blood, a floating lung tip, and the spine carrying on."""
    out=st(-dia,.06); a=a*(1-out)
    if pos: lung=ell(X,Y,Z,lungc,(4.0,6,2.6),'y',(24,))+.22*w2; pl=st(lung,.08); a=a+out*pl*(.13+.05*w2).clip(min=.08)+out*.4*rim(lung,Rr,.06,.4); a,fl=fluid(a,fl,out*(1-pl)); vis=1.
    else: a=a+out*(.075+.015*w)*np.exp(-np.clip(-dia,0,9)*.13); vis=1-out
    return a+.95*rim(dia,Rr,.09,.45),fl,out,vis
def ruq(X,Y,Z,Rr,T,c):
    X=X-c.get('br',0.); w=low(X,Y,Z); w2=low(X,Y,Z,.45); pos=c['pos']; fl=np.zeros_like(X); KC=(6.2,-1.9,9.9)
    dia=ell(np.minimum(X,3.4),Y,Z,(3.4,0.,8.5),(10.6,13.,14.5))+.05*w
    a=(.155+.04*w+.03*w2).clip(min=.10); liv=np.maximum(smin(ell(X,Y,Z,(-1.6,2.,7.2),(8.2,8.,7.6)),ell(X,Y,Z,(5.2,1.,3.6),(6.2,5.,3.1),'y',(-14,)),2.2)+.10*w,dia+.12+(.62*np.clip(1-((Z-6.2)/4.4)**2,0,1) if pos else 0))
    a=a+(.125+.010*w-a)*st(liv)
    a=vessels(a,X,Y,Z,w2,liv,[((-1,1.5,10.5),(3.2,1.8,6.6),.45,.25,.5),((3.2,1.8,6.6),(6.4,.6,4.6),.24,.10,.4),((3.2,1.8,6.6),(1.6,-1.5,4.),.2,.08,.35),((.9,1.7,8.7),(-2.6,.5,6.),.32,.14,.42),((-2.6,.5,6),(-4.6,-1.5,5.),.16,.08,.3),((-3.5,1,11.),(-1.2,3.,5.4),.38,.14,0),((-4.6,-1.2,10.5),(-3.2,-2.4,5.4),.32,.1,0),((-2.4,-1,11.5),(1.2,-2.6,7.),.34,.12,0),((1.5,-2.,8.),(3.8,-3.4,5.0),.2,.08,.3)])
    a,kid,(kx,ky,kz)=kidney(a,X,Y,Z,Rr,w,w2,KC,20); a=a+.35*rim(liv,Rr,.05,.3)*st(dia+.3); mor=tip=sub=np.zeros_like(X)
    if pos:
        th=.98*np.clip(1-((kx+.2)/5.4)**2,0,1)**.5+.10*w2; mor=st(np.maximum(np.maximum(-kid+.02,kid-th),kz-.2),.05)*st(-Z+4,.1)
        tip=st(np.maximum(np.maximum(np.maximum(liv-(1.0+.3*w),-liv),4.4-X),np.maximum(-kid,Z-9.6)),.05)*(kz<1.)
        sub=st(np.maximum(np.maximum(-liv+.02,dia+.03),np.maximum(X+3.2,np.abs(Z-6.2)-4.3)),.05); a,fl=fluid(a,fl,np.maximum(np.maximum(mor,tip),sub))
    a,fl,out,vis=chest(a,fl,X,Y,Z,Rr,w,w2,dia,pos,(-9.8,0,5.6)); a=spine(a,X,Y,Z,w,vis); a=wall(a,X,Y,Z,Rr,1.7); a,rib=bones(a,X,Y,Z,Rr,(-1.3,),w=.42,h=.3)
    g=ell(X,Y,Z,(12.6,2.,5.4),(2.6,3.4,2.),'y',(-20,))+.35*w2; a=a+.5*rim(g,Rr,.12,.4)
    L={'Liver':st(liv)*(1-out)*(Rr>2.2),'Right kidney':st(kid),'Diaphragm':np.exp(-(dia/.12)**2)*(Rr>2.5)*(X<2),'Spine':np.exp(-((Z-13.6)/.3)**2)*vis*(X>-1),'Bowel gas':st(g),'Rib shadow':np.clip(np.cumsum(rib,0),0,1)*(Rr>4)*(Rr<8)}
    L.update({'Fluid under the diaphragm':sub,"Fluid in Morison's pouch":mor*(X<6.5),'Fluid at the liver tip':tip*(X>7.4),'Blood above the diaphragm':fl*out,'Spine seen above the diaphragm':np.exp(-((Z-13.6)/.3)**2)*out} if pos else {'Lung (mirror image of liver)':out*(Rr>3),'Liver tip, no fluid':np.exp(-(liv/.15)**2)*(X>9.3)*(Z<7.5)*(Z>2.6)})
    return dict(a=np.clip(a,0,1.2),fl=fl*.9,sh=[(rib,.001,2.),(st(g,.1),.20,6.)],lab=L)
def luq(X,Y,Z,Rr,T,c):
    X=X-c.get('br',0.); w=low(X,Y+5,Z); w2=low(X,Y+5,Z,.45); pos=c['pos']; fl=np.zeros_like(X); KC=(6.6,-1.6,9.2)
    dia=ell(np.minimum(X,4.),Y,Z,(4.,0.,7.5),(9.4,12.,14.))+.05*w; push=.95 if pos else 0
    a=(.155+.04*w+.03*w2).clip(min=.10); sx=.45*push; spl=np.maximum(ell(X,Y,Z,(-.3+sx,.6,5.3+.7*push),(5.6,4.2,3.45),'y',(22,))+.05*w,dia+.10); a=a+(.150+.008*w-a)*st(spl)
    a=vessels(a,X,Y,Z,w2,spl,[((.4,.4,8.8),(-.8,.4,6.6),.22,.1,.35),((1.6,.2,8.8),(2.4,.6,6.8),.2,.08,.35)])
    a,kid,(kx,ky,kz)=kidney(a,X,Y,Z,Rr,w,w2,KC,24); a=a+.40*rim(spl,Rr,.05,.12); st_=ell(X,Y,Z,(-1.8,5.4,9.),(4.6,3.2,2.6))+.3*w2
    sub=ren=tip=np.zeros_like(X)
    if pos:
        n=np.clip(1-((X+1.6)/5.2)**2,0,1)**.5; sub=st(np.maximum(np.maximum(-spl,dia+.02),spl-(1.25*n+.12*w2)*np.clip((9.6-Z)/3.5,0,1)),.05)
        ren=st(np.maximum(np.maximum(-spl,-kid),np.maximum(spl+kid-1.05,np.maximum(np.abs(X-4.2)-2.6,kz+.2))),.05); tip=st(np.maximum(np.maximum(-spl,spl-(.75+.2*w)),np.maximum(3.6-X,np.maximum(-kid,Z-9.))),.05); a,fl=fluid(a,fl,np.maximum(np.maximum(sub,ren),tip))
    a,fl,out,vis=chest(a,fl,X,Y,Z,Rr,w,w2,dia,pos,(-8.8,0,5.0)); a=spine(a,X,Y,Z,w,vis,13.); a=wall(a,X,Y,Z,Rr,1.5); a,rib=bones(a,X,Y,Z,Rr,(-6.7,),z=1.1,w=.42,h=.3)
    g=ell(X,Y,Z,(12.4,1.5,6.),(2.6,3.4,2.),'y',(-20,))+.35*w2; a=a+.5*rim(g,Rr,.12,.4)+.6*rim(st_,Rr,.12,.4)*(1-out)
    L={'Spleen':st(spl)*(1-out)*(Rr>2),'Left kidney':st(kid),'Diaphragm':np.exp(-(dia/.12)**2)*(Rr>2.5)*(X<2),'Spine':np.exp(-((Z-13.2)/.3)**2)*vis*(X>-1),'Stomach gas':st(st_)*(1-out),'Bowel gas':st(g),'Rib shadow':np.clip(np.cumsum(rib,0),0,1)*(Rr>4)*(Rr<8)}
    L.update({'Fluid under the diaphragm':sub*(X<3),'Fluid between spleen and kidney':ren,'Fluid at the spleen tip':tip*(X>4.5),'Blood above the diaphragm':fl*out,'Spine seen above the diaphragm':np.exp(-((Z-13.2)/.3)**2)*out} if pos else {'Lung (mirror image of spleen)':out*(Rr>3)})
    return dict(a=np.clip(a,0,1.2),fl=fl*.9,sh=[(rib,.001,2.),(np.maximum(st(g,.1),st(st_,.1)*(1-out)),.18,6.)],lab=L)
def pelvis(H,R,Z,Rr,T,c):      # H toward the feet, R toward the patient's left
    w=low(H,R+9,Z); w2=low(H,R+9,Z,.45); pos,fem=c['pos'],c['fem']; fl=np.zeros_like(H)
    a=(.145+.035*w+.03*w2).clip(min=.095); bl=ell(H,R,Z,(2.4,0,5.0),(3.5,3.9,2.25),'y',(-12,))+.05*w; L={}
    loops=[(-4.6,-3.2,6.4,1.7),(-5.2,1.6,7.2,1.8),(-3.6,4.8,6.6,1.6),(-3.4,-5.6,6.8,1.6),(-6.6,-1,5.,1.7),(-2.6,1.2,11.2,1.5),(.4,-3.8,11.6,1.5),(.6,4.,11.4,1.6)]
    gut=np.full_like(H,9.)
    for i,(h,r,z,q) in enumerate(loops): d=ell(H,R,Z,(h,r,z+(.5 if pos else 0)),(q*1.35,q,q*.8))+.14*w2; gut=np.minimum(gut,d); a=a+((.17+.05*w2).clip(min=.11)-a)*st(d,.08); a=a+.16*rim(d,Rr,.06,.3)
    rec=ell(H,R,Z,(4.6,.3,12.7),(5.,1.7,.9),'y',(-8,))+.2*w2; a=a+.6*rim(rec,Rr,.10,.5)
    if fem:
        ut=smin(ell(H,R,Z,(-.6,0,8.6),(3.5,2.6,1.95),'y',(16,)),ell(H,R,Z,(3.3,0,9.6),(2.0,1.5,1.25),'y',(10,)),.9)+.06*w; e=ell(H,R,Z,(-.4,0,8.65),(2.5,1.5,.20),'y',(16,))+.05*w2
        a=a+(.115+.018*w2-a)*st(ut); a=a+.30*st(e,.08)+.38*rim(ut,Rr,.06,.15); org=ut; L['Uterus']=st(ut)*(e>.25); L['Endometrial stripe']=st(e,.1)
        F=np.minimum(ell(H,R,Z,(1.7,0,10.9),(4.0,4.2,1.6),'y',(4,)),np.minimum(ell(H,R,Z,(-.6,4.3,8.),(2.8,1.7,2.6)),ell(H,R,Z,(-.6,-4.3,8.),(2.8,1.7,2.6))))
    else:
        pr=ell(H,R,Z,(5.6,0,8.0),(1.7,2.1,1.5),'y',(-15,))+.05*w; sv=np.minimum(ell(H,np.abs(R)-1.7,Z,(3.1,0,8.2),(1.0,1.7,.55)),9.)+.05*w2; a=a+(.13+.02*w2-a)*st(pr); a=a+(.05-a)*st(sv)*.8+.35*rim(pr,Rr,.06,.2); org=np.minimum(pr,sv); L['Prostate']=st(pr); L['Seminal vesicles']=st(sv)
        F=np.minimum(ell(H,R,Z,(-.6,0,8.7),(3.3,4.0,1.5),'y',(8,)),np.minimum(ell(H,R,Z,(-1.4,4.4,7.2),(2.6,1.5,2.3)),ell(H,R,Z,(-1.4,-4.4,7.2),(2.6,1.5,2.3))))
    if pos: f=st(np.maximum(F+.42*w,-np.minimum(np.minimum(org,bl-.18),np.minimum(gut,rec-.2))),.06); a,fl=fluid(a,fl,f)
    a=a*(1-st(bl))+.0012*st(bl)+.012*st(bl)*np.exp(-((Rr-2.9)/.5)**2); a=a+.55*rim(bl-.08,Rr,.08,.3); fl=np.maximum(fl,st(bl))
    a=wall(a,H,R,Z,Rr,1.9); pub=ell(H,R,Z,(6.1,0,3.3),(1.3,3.0,.75),'y',(-25,)); a=a+.8*rim(pub,Rr,.07,.4)
    L['Bladder']=st(bl); L['Pubic bone shadow']=st(pub-.2); L['Bowel']=st(gut)*(Z<9)
    if pos: near=np.abs(R)<3.2 if not c.get('sag') else np.full_like(R,float((np.abs(R)*f).sum()/max(f.sum(),1e-3)<2.9)); beh=f*near; L['Fluid behind the uterus' if fem else 'Fluid behind the bladder']=beh; L['Fluid beside the bladder']=f*(1-near)
    gas=np.maximum(st(rec,.1),0); return dict(a=np.clip(a,0,1.2),fl=fl,sh=[(st(pub,.04),.001,2.),(gas,.25,6.)],lab=L)
psag=lambda X,Y,Z,Rr,T,c:pelvis(X,Y,Z,Rr,T,{**c,'sag':1})
ptra=lambda X,Y,Z,Rr,T,c:pelvis(Y,X,Z,Rr,T,c)
def heart(X,Y,Z,Rr,T,c):       # image left = patient's right; Y toward the front of the chest
    q=c.get('ph',0.); s=.5-.5*math.cos(2*math.pi*min(q/.4,1.)) if q<.4 else .5+.5*math.cos(math.pi*min((q-.4)/.35,1.)); s=s if q>=.4 else math.sin(math.pi*q/.8); pos=c['pos']; sw=.35*math.sin(2*math.pi*q) if pos else 0
    X=X-.12*s; Z=Z-sw*.4; w=low(X,Y+14,Z); w2=low(X,Y+14,Z,.45); fl=np.zeros_like(X); a=(.11+.03*w+.03*w2).clip(min=.07)
    ep=ell(X,Y,Z,(.4,-.2,9.3),(6.3,4.6,3.75),'y',(-7,))+.06*w; gap=1.15 if pos else .05; pc=ep-gap*(1+.12*w+.035*(Z-9.3 if pos else 0)); liv=np.maximum(ell(X,Y,Z,(-3.5,0,1.5),(11.5,9.,5.0),'y',(4,)),-pc+.15)+.05*w
    a=a+(.125+.010*w-a)*st(liv); a=vessels(a,X,Y,Z,w2,liv,[((-5.5,-1.,5.),(-2.,.5,3.),.28,.12,.4),((-1.,1.5,4.2),(2.,.5,2.9),.18,.08,.35)])
    ivc=np.maximum(tube(X,Y,Z,(-4.2,-3.9,4.0),(-3.7,-2.2,7.4),.85,.95),-9.)
    if pos: a,fl=fluid(a,fl,st(pc,.05)*(1-st(ep,.05)))
    a=a+((.085+.015*w2).clip(min=.05)-a)*st(ep); k=1-.30*s; ka=1+.14*s
    V=dict(RV=ell(X,Y,Z,(2.0,.8,7.15),(3.6*(1-.12*s),2.7,1.15*k),'y',(-9,)),LV=ell(X,Y,Z,(2.2,-.5,10.2),(3.45*(1-.10*s),2.35*k,1.65*k),'y',(-5,)),RA=ell(X,Y,Z,(-3.35,-.4,7.75),(2.05*ka,2.4,1.65*ka)),LA=ell(X,Y,Z,(-3.0,-1.1,10.7),(2.0*ka,1.8,1.35*ka)))
    ao=tube(X,Y,Z,(-.6,.9,9.0),(-1.6,3.6,8.2),1.0,1.1); V['Aortic root']=np.maximum(ao,-Y+.6); W1=.11*w2+.05*low(X,Y,Z,.25); op=1-s
    ch=np.minimum(smin(V['RV'],V['RA'],1.5),smin(V['LV'],V['LA'],1.5))+W1; ch=np.minimum(ch,V['Aortic root']+W1); ch=np.maximum(ch,ep+.22); ch=np.where((ivc<ch)&(Y<-1.4),ivc,ch)
    cv=st(ch,.06); a=a*(1-cv)+.0035*cv; a=a+.14*rim(ch,Rr,.05,.1)
    for z0,h in((7.45,.75),(10.45,.8)):
        for sg in(-1,1): t=tube(X,np.where(np.abs(Y+.2)<1.5,0,9)*1.,Z,(-1.3,0,z0+sg*h),(-1.3+.95*op+.1,0,z0+sg*h*(.62*op+.05)),.035); a=a+.42*np.exp(-(np.maximum(t,0)/.05)**2)
    a=a+.85*rim(pc,Rr,.08,.12); a=wall(a,X,Y,Z,Rr,1.4); lung=st(ell(X,Y,Z,(9.6,1.,6.),(3.1,6,5.))+.3*w2,.1)*(1-st(pc-.1)); a=a+.4*rim(ell(X,Y,Z,(9.6,1.,6.),(3.1,6,5.))+.3*w2,Rr,.12,.3)*(1-st(pc-.1))
    L={'Liver':st(liv)*(Rr>1.8),'Pericardium':np.exp(-(pc/.12)**2)*(Z>11)}; L.update({n:st(d)*(Z>0) for n,d in V.items()}); L['IVC entering RA']=st(ivc)*(Y<-1.4)
    if pos: L['Pericardial effusion']=st(pc)*(1-st(ep))
    return dict(a=np.clip(a,0,1.2),fl=fl*.6,sh=[(lung,.25,6.)],lab=L)
ANTS=(lambda r:[(-3.4+.135*i+r.uniform(-.045,.045),r.uniform(.25,1.),r.uniform(.028,.055),r.uniform(-.015,.03),int(r.integers(1,4)),r.uniform()) for i in range(51)])(np.random.default_rng(5))
def lung(X,Y,Z,Rr,T,c):        # one rib space held still while the patient breathes; bone is opaque, so nothing shows under a rib
    # Sliding lives in the pleural line: bright grains march along it and shimmer. The haze below is reverberation, so it barely moves.
    q=c['ph']; mode=c['pos']; pz=2.15+.03*low(X,Y,Z); dx=.42*math.sin(2*math.pi*q); edge=.15+.85*math.sin(2*math.pi*q); w=low(X,Y,Z)
    on=1. if mode==0 else (0. if mode==1 else st(X-edge,.04)); deep=Z>pz; dep=np.clip(Z-pz,0,9)
    a=np.where(deep,(.024+.006*samp(LOW,X,Y,Z,.02)).clip(min=.014)*np.exp(-dep*.28)*(1+.10*on*np.sin(2*math.pi*q+9*samp(LOW,X,Y,Z,.015))),0.)
    a=a+np.exp(-((Z-pz*2)/.05)**2)*.09
    a=a+np.exp(-((Z-pz)/.045)**2)*(.30+.06*samp(LOW,X,Y,Z*0+1,.02))              # wall side of the pleura: never moves
    def ants(shift,tw):
        o=np.zeros_like(a)
        for bx,g,wd,oz,k,f in ANTS:
            v=g*((1-tw)+tw*(.55+.45*math.sin(2*math.pi*(k*q+f)))); h=np.exp(-((X-shift-bx)/wd)**2); o=o+1.5*h*v*np.exp(-((Z-pz-.03-oz)/.04)**2)
            if g>.8: o=o+h*deep*.10*v*np.exp(-dep*3.2)                             # short comet tail, gone within half a centimetre
        return o
    a=a+ants(dx,1.)*on+ants(0.,0.)*(1-on)*.45
    tis=.055+.018*w+.07*np.clip(np.sin(Rr*17+w*2),0,1)*np.clip(.6+.4*low(X,Y,Z,.4),0,1)+.4*np.exp(-((Rr-.18)/.05)**2)+.35*np.exp(-((Rr-.95-.04*w)/.03)**2); a=np.where(deep,a,a+tis)
    r,rib=bones(np.zeros_like(a),X,Y,Z,Rr,(-2.2,2.2),z=1.62,w=.62,h=.36); m=st(ell(X,Y*.12,Z,(-2.2,0,1.62),(.62,1,.36)),.03)+st(ell(X,Y*.12,Z,(2.2,0,1.62),(.62,1,.36)),.03); a=a*(1-.6*m)+r
    L={'Rib':m,'Pleural line':np.exp(-((Z-pz)/.08)**2)*(np.abs(X)<1.2),'A-line':np.exp(-((Z-pz*2)/.08)**2)*(np.abs(X)<1.2)}
    if mode==0: L['Shimmer: "ants on a log"']=(np.abs(Z-pz)<.16)*(np.abs(X+.75)<.45)*1.; L['Lung haze stays still']=deep*(np.abs(X+.2)<.8)*(Z<3.7)*(Z>2.8)*1.
    if mode==1: L['No shimmer in the line']=(np.abs(Z-pz)<.16)*(np.abs(X+.75)<.45)*1.
    if mode==2: L['Lung point']=np.exp(-((X-edge)/.08)**2-((Z-pz)/.1)**2); L['Shimmer']=(np.abs(Z-pz)<.16)*(X<edge-.1)*(X>-1.35)*1.; L['No shimmer']=(np.abs(Z-pz)<.16)*(X>edge+.1)*(X<1.35)*1.
    return dict(a=np.clip(a,0,1.2),sh=[(rib,.001,1.)],lab=L)
P2=Probe('curvi',depth=15,half=35,R=4.5); PH=Probe('curvi',depth=15.5,half=38,R=3.2); PL=Probe('linear',depth=4.7,width=5.6)
