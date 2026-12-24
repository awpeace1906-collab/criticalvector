from kit import *
CA=.035
def skin(p,y=.05,m=.16,g=.55,g2=.36):
    p.fill([(0,-.1),(1,-.1),(1,y),(0,y)],g,False); p.fill([(0,y),(1,y),(1,m),(0,m)],g2,False)
def fibers(p,y0,y1,n,g=.7,s=1,w=1.6):
    r=np.random.default_rng(s)
    for _ in range(n):
        x,y,l=r.uniform(0,1),r.uniform(y0,y1),r.uniform(.05,.18); p.line([(x,y),(x+l,y+r.uniform(-.006,.006))],g*r.uniform(.6,1),w,False)
def chestw(p,pl=.24,ribs=(.2,.8),lung=.13):
    skin(p,.05,pl,.55,.36); fibers(p,.05,pl-.02,40); p.fill([(0,pl),(1,pl),(1,1.1),(0,1.1)],lung,False)
    for x in ribs: p.ell(x,pl-.055,.085,.04,.30,rim=None); p.line([(x-.085,pl-.05),(x,pl-.10),(x+.085,pl-.05)],.95,5); p.shade(x-.075,x+.075,pl-.05,.16)
    a=ribs[0]+.075 if ribs else 0; b=ribs[1]-.075 if ribs else 1
    p.line([(a,pl),(b,pl)],1,6,False); return a,b
def alines(p,pl,a,b,k=3):
    for i in range(2,2+k):
        if pl*i<1: p.line([(a+.02,pl*i),(b-.02,pl*i)],.62/(i-1)**.6,4,False)
def beams(p,xs,pl,w=.02,g=2.9):
    for x in xs: p.shade(x-w/2,x+w/2,pl,g,6)
def s01_1():
    def ex(c,t):
        for i,(n,s,d) in enumerate((('Linear','5–15 MHz','High detail, shallow\nLung sliding, vessels,\nnerves, soft tissue'),('Curvilinear','2–5 MHz','Deep, wide view\nFAST, aorta, kidney,\ngallbladder, OB'),('Phased array','1–5 MHz','Small footprint\nHeart, between ribs'))):
            x=170+330*i; t(n,x,40,WHT,24); t(s,x,72,AMB,18)
            c.set_source_rgb(.80,.85,.90); hw=(62,88,34)[i]
            c.move_to(x-22,110); c.line_to(x+22,110); c.line_to(x+28,215); c.curve_to(x+30,240,x+hw,245,x+hw,275); c.line_to(x+hw,300)
            if i==1: c.curve_to(x+hw*.5,325,x-hw*.5,325,x-hw,300)
            else: c.line_to(x-hw,300)
            c.line_to(x-hw,275); c.curve_to(x-hw,245,x-30,240,x-28,215); c.close_path(); c.fill()
            c.set_line_width(10); c.set_source_rgb(.80,.85,.90); c.move_to(x,112); c.curve_to(x,95,x+5,95,x+4,92); c.stroke()
            c.set_source_rgb(.30,.38,.46); c.set_line_width(9); c.move_to(x-hw,300)
            if i==1: c.curve_to(x-hw*.5,325,x+hw*.5,325,x+hw,300)
            else: c.line_to(x+hw,300)
            c.stroke(); c.set_source_rgb(*AMB); c.arc(x-hw+4,262,5,0,7); c.fill()
            c.set_source_rgba(*TEAL,.30)
            if i==0: c.rectangle(x-hw,312,hw*2,200)
            else:
                f=(0,88,16)[i]; c.move_to(x-f,(0,318,312)[i]); c.line_to(x-145,520); c.curve_to(x-70,572,x+70,572,x+145,520); c.line_to(x+f,(0,318,312)[i])
                if i==1: c.curve_to(x+44,330,x-44,330,x-f,318)
            c.close_path(); c.fill_preserve(); c.set_source_rgb(*TEAL); c.set_line_width(2.5); c.stroke(); t(d,x,620,(.82,.87,.92),17)
    compose('s01-1',[],extra=ex,note=False)
def chestc(p,d=.20,rib=.62,lung=.13):   # curved probe between two ribs
    p.band(-.02,.05,.60); p.band(.05,d,.36); [p.arc(k,-1,1,g,2) for k,g in((.07,.7),(.10,.55),(.135,.65))]; p.band(d,1.1,lung)
    for t in(-rib,rib): p.arc(d-.05,t-.17,t+.17,.95,6); p.beam(t-.19,t+.19,d-.04,.14)
    p.arc(d,-(rib-.19),rib-.19,1,7)
def one(name,f,kind='curvi',ex=None,w=1000,h=690,**k):
    p=P(w,h,kind,**k); f(p); compose(name,[(p,(1000-w)//2,0)],extra=ex)
def s01_2():
    def f(p):
        chestc(p,.20); [p.arc(.20*k,-.40,.40,g,5) for k,g in((2,.62),(3,.48),(4,.38))]
        p.t('Pleural line',.90,.20,*p.pt(.40,.20),AMB); p.t('A-lines: evenly\nspaced repeats',.89,.42,*p.pt(.38,.40),AMB); p.t('Rib shadow',.10,.45,*p.pt(-.62,.50),AMB)
    one('s01-2',f)
def s01_3():
    def f(p):
        chestc(p,.20); [p.beam(t-.035,t+.035,.20,4.6,7) for t in(-.27,-.05,.12,.31)]
        p.t('Pleural line',.90,.20,*p.pt(.40,.20),AMB); p.t('B-lines: start at the\npleura, reach the bottom,\nerase A-lines',.83,.50,*p.pt(.31,.66),AMB)
    one('s01-3',f)
def mlung(name,sea):
    top=P(420,250,'linear',.3); chestw(top,.34,(.18,.82)); alines(top,.34,.26,.74,1)
    m=P(1000,450,'m',.16); r=np.random.default_rng(5)
    m.fill([(0,0),(1,0),(1,.40),(0,.40)],.12,False)
    for y in list(np.linspace(.02,.38,15)): m.line([(0,y),(1,y)],r.uniform(.25,.75),r.uniform(1.5,4.5),False)
    m.line([(0,.40),(1,.40)],1,7,False)
    if sea: m.fill([(0,.42),(1,.42),(1,1),(0,1)],.42,False)
    else:
        for y in np.linspace(.44,.99,22): m.line([(0,y),(1,y)],r.uniform(.2,.6),r.uniform(1.5,4),False)
        m.sp=.45
    m.t('Pleural line',.90,.47 if sea else .33,.80,.402,AMB)
    m.t('Chest wall: straight lines',.17,.17,size=18); m.t('Moving lung: grainy "sand"' if sea else 'No movement: lines continue',.17,.72,size=18)
    def ex(c,t):
        c.set_source_rgb(*WHT); c.set_dash([7,5]); c.set_line_width(2); c.move_to(220,14); c.line_to(220,255); c.stroke(); c.set_dash([])
        t('Seashore sign' if sea else 'Barcode (stratosphere) sign',700,90,WHT,24); t('Lung sliding present' if sea else 'No lung sliding at this spot',700,135,(.7,.76,.82),18)
    compose(name,[(top,10,8),(m,0,270)],extra=ex)
def s04_14(): mlung('s04-14',True)
def s04_16(): mlung('s04-16',False)
def s04_15():
    def f(p):
        chestc(p,.24); [p.arc(.24*k,-.40,.40,g,5) for k,g in((2,.6),(3,.45))]
        p.t('Rib',.13,.14,*p.pt(-.62,.18),AMB); p.t('Rib',.87,.14,*p.pt(.62,.18),AMB); p.t('Pleural line',.50,.46,*p.pt(0,.25),AMB); p.t('Rib\nshadow',*p.pt(-.62,.62),size=18); p.t('Rib\nshadow',*p.pt(.62,.62),size=18); p.t('A-line',.50,.74,*p.pt(0,.49),AMB)
    def ex(c,t):
        q=P(1000,690,'curvi'); g=[q.pt(a,d) for a,d in((-.95,.24),(-.62,.10),(-.38,.20),(0,.21),(.38,.20),(.62,.10),(.95,.24))]
        c.set_source_rgb(*TEAL); c.set_line_width(3); c.set_dash([10,7]); smooth(c,[(x*1000,y*690) for x,y in g],False); c.stroke(); c.set_dash([]); t('"Bat wings"',500,100,TEAL,19)
    one('s04-15',f,ex=ex)
def s04_17():
    def f(p):
        chestw(p,.24,(-.2,1.2)); alines(p,.24,.52,1.0,2); beams(p,(.12,.27,.40),.24,.022,4.2)
        p.t('Lung point',.50,.10,.48,.235,RED,22); p.t('Lung touching the wall:\nsliding, B-lines',.24,.90,size=18); p.t('Pneumothorax:\nA-lines, no sliding',.76,.86,size=18); p.t('A-line',.90,.56,.80,.485,AMB); p.t('Pleural line',.86,.15,.76,.235,AMB); p.t('B-line',.06,.55,.115,.62,AMB)
    def ex(c,t): c.set_source_rgb(*RED); c.set_dash([10,8]); c.set_line_width(2.5); c.move_to(480,172); c.line_to(480,670); c.stroke(); c.set_dash([])
    one('s04-17',f,'linear',ex)
def s04_18():
    def f(p): chestc(p,.20); p.beam(-.43,.43,.205,4.0,14); p.t('Pleural line',.90,.20,*p.pt(.40,.20),AMB); p.t('B-lines merge:\n"white lung"',.88,.50,*p.pt(.36,.60),AMB)
    one('s04-18',f)
def liver_tex(p,g=.42,s=4,box=(.1,.9,.1,.8),n=16):
    r=np.random.default_rng(s)
    for _ in range(n): p.ell(r.uniform(*box[:2]),r.uniform(*box[2:]),.018,.009,.10,rot=r.uniform(-50,50),rim=.6,rw=1.3)
def bron(p,pts):
    for a in pts: p.line(a,.97,5)
def s04_19():
    a=P(500,640,'curvi',.40,24); a.fill([(0,0),(1,0),(1,.12),(0,.12)],.55,False)
    a.fill([(0,.12),(.56,.12),(.60,.45),(.50,.80),(.30,1),(0,1)],.40,False); bron(a,[[(.16,.40),(.27,.46),(.36,.44)],[(.20,.56),(.30,.58),(.41,.55)],[(.27,.46),(.33,.52)],[(.28,.70),(.38,.68)]])
    a.fill([(.63,.36),(.84,.33),(1.0,.46),(.98,.66),(.78,.72),(.60,.60)],.50); a.line([(.52,.14),(.57,.34),(.55,.56),(.44,.80),(.30,.97)],.95,6)
    a.t('Consolidated lung\n(looks like liver)',.28,.26,size=16); a.t('Air\nbronchograms',.14,.86,.33,.60,AMB,16); a.t('Diaphragm',.80,.22,.575,.34,AMB,16); a.t('Spleen',.78,.52,size=17)
    b=P(500,640,'linear',.36); chestw(b,.20,(.12,.88)); z=[(.20,.205),(.80,.205),(.80,.42),(.73,.52),(.66,.46),(.60,.60),(.52,.52),(.45,.64),(.37,.50),(.29,.56),(.20,.44)]
    b.fill([(.2,.21),(.8,.21),(.8,1),(.2,1)],.60,False); b.fill(z,.33,False); b.line(z[2:],.98,6,False)
    b.t('Consolidated\nlung',.50,.33,size=16); b.t('Shred sign:\nragged edge',.50,.90,.56,.60,AMB,17); b.t('Aerated lung',.42,.72,size=16)
    def ex(c,t): t('Hepatization',250,28,WHT,19); t('Shred sign',750,28,WHT,19)
    compose('s04-19',[(a,0,30),(b,500,30)],extra=ex)
def s04_20():
    def f(p):
        p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(.0,.10),(.60,.10),(.66,.42),(.58,.72),(.44,1),(0,1)],CA,False)
        p.fill([(-.05,.30),(.18,.33),(.36,.42),(.52,.565),(.36,.60),(.18,.66),(-.05,.72)],.46); bron(p,[[(.27,.46),(.35,.49)],[(.30,.55),(.39,.545)]])
        p.fill([(.66,.10),(1,.10),(1,1),(.46,1),(.60,.72),(.68,.42)],.44,False); liver_tex(p,box=(.74,.95,.2,.85)); p.line([(.62,.10),(.67,.30),(.665,.45),(.60,.70),(.45,1)],.96,7)
        p.fill([(.0,.86),(.30,.84),(.48,.86),(.46,1),(0,1)],.20,False)
        p.t('Pleural effusion',.13,.18,.42,.24,AMB); p.t('Collapsed lung tip\nin the fluid',.11,.52,.33,.52,AMB); p.t('Diaphragm',.90,.12,.665,.33,AMB); p.t('Liver',.74,.55,size=20); p.t('head',.20,.965,size=15); p.t('feet',.80,.965,size=15)
    one('s04-20',f)
def kidney(p,x,y,s=1,rot=20,cal=0):
    c=lambda pts:[(x+s*(a*math.cos(math.radians(rot))*1-b*math.sin(math.radians(rot))*.7),y+s*(a*math.sin(math.radians(rot))*1.35+b*math.cos(math.radians(rot)))) for a,b in pts]
    p.fill(c([(-.20,0),(-.14,-.11),(0,-.135),(.14,-.11),(.20,0),(.14,.11),(0,.13),(-.14,.11)]),.26); p.line(c([(-.20,0),(-.14,-.11),(0,-.135),(.14,-.11),(.20,0),(.14,.11),(0,.13),(-.14,.11)]),.85,3,closed=True)
    if cal<3: p.fill(c([(-.13,0),(-.08,-.055),(0,-.065),(.08,-.055),(.13,0),(.08,.05),(0,.06),(-.08,.05)]),.74)
    if cal==1:
        p.fill(c([(-.06,0),(0,-.022),(.07,0),(0,.02)]),CA)
    if cal==2:
        p.fill(c([(-.05,.0),(0,-.03),(.06,0),(.04,.05),(-.03,.05)]),CA)
        for a,b in((-.085,-.03),(-.02,-.062),(.055,-.055),(.10,-.01)): p.line(c([(0,.005),(a,b)]),CA,9*s); q=c([(a,b)])[0]; p.ell(*q,.022*s,.026*s,CA)
    if cal==3:
        p.fill(c([(-.10,.02),(0,-.03),(.10,.02),(.06,.09),(-.05,.09)]),CA)
        for a,b in((-.12,-.03),(-.055,-.075),(.03,-.08),(.105,-.045)): p.line(c([(0,.02),(a,b)]),CA,22*s); q=c([(a,b)])[0]; p.ell(*q,.043*s,.046*s,CA)
def s05_21():
    def f(p):
        p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(0,.10),(1,.10),(1,1),(0,1)],.44,False); liver_tex(p,box=(.15,.65,.15,.45))
        p.fill([(.30,.99),(.40,.66),(.62,.55),(.82,.60),(1,.75),(1,1)],.30); kidney(p,.62,.74,1.05,14); 
        p.fill([(.36,.70),(.45,.575),(.62,.52),(.80,.57),(.88,.66),(.80,.615),(.62,.565),(.47,.625),(.40,.72)],CA)
        p.t('Liver',.42,.33,size=24); p.t('Right kidney',.62,.745,size=19); p.t("Free fluid in\nMorison's pouch",.87,.33,.68,.545,AMB,20); p.t('head',.16,.955,size=15); p.t('feet',.84,.955,size=15)
    one('s05-21',f)
def s05_22():
    def f(p):
        p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(0,.10),(.27,.10),(.34,.40),(.26,.75),(.1,1),(0,1)],.14,False)
        p.fill([(.315,.42),(.345,.24),(.46,.135),(.62,.13),(.74,.19),(.70,.27),(.52,.30),(.44,.42),(.42,.58),(.40,.70),(.33,.60)],CA)
        p.fill([(.405,.42),(.47,.27),(.60,.215),(.74,.27),(.80,.42),(.75,.59),(.58,.675),(.44,.61)],.50); p.line([(.29,.12),(.32,.30),(.30,.55),(.20,.85)],.95,6); kidney(p,.74,.79,.75,18)
        p.t('Spleen',.61,.45,size=22); p.t('Free fluid under\nthe diaphragm',.12,.20,.37,.33,AMB); p.t('Diaphragm',.11,.50,.305,.50,AMB); p.t('Left kidney',.90,.62,.77,.75,AMB); p.t('head',.16,.955,size=15); p.t('feet',.84,.955,size=15)
    one('s05-22',f)
def s05_23():
    def f(p):
        p.fill([(0,0),(1,0),(1,.12),(0,.12)],.55,False); p.fill([(.33,.17),(.50,.14),(.68,.17),(.72,.27),(.60,.36),(.42,.36),(.30,.28)],CA); p.line([(.33,.17),(.50,.14),(.68,.17),(.72,.27),(.60,.36),(.42,.36),(.30,.28)],.85,3,closed=True); p.shade(.36,.66,.36,1.35,20)
        p.fill([(.30,.64),(.38,.52),(.50,.60),(.63,.52),(.72,.63),(.66,.80),(.50,.86),(.36,.80)],CA)
        p.fill([(.40,.42),(.50,.385),(.61,.42),(.63,.53),(.57,.64),(.50,.665),(.43,.64),(.375,.53)],.50); p.line([(.44,.53),(.50,.515),(.56,.53)],.92,7)
        p.t('Bladder',.51,.25,col=TEAL,size=21); p.t('Uterus',.50,.455,size=20); p.t('Free fluid in the\npouch of Douglas',.12,.62,.38,.72,AMB); p.t('Endometrial\nstripe',.89,.40,.565,.525,AMB)
    one('s05-23',f)
def s06_24():
    def f(p):
        p.fill([(0,0),(1,0),(1,.12),(0,.12)],.55,False); p.fill([(0,.12),(1,.12),(1,.24),(0,.24)],.44,False)
        p.fill([(.30,.99),(.36,.83),(.50,.78),(.64,.83),(.70,.99)],.12); p.line([(.32,.92),(.38,.82),(.50,.775),(.62,.82),(.68,.92)],1,8); p.shade(.36,.64,.80,.15)
        p.ell(.50,.52,.185,.245,.27,rim=.92,rw=6); p.ell(.515,.50,.095,.125,CA,rim=.55,rw=2); p.ell(.29,.62,.055,.05,CA)
        p.t('Lumen',.515,.50,col=TEAL,size=20); p.t('Thrombus',.12,.32,.375,.42,AMB); p.t('IVC',.11,.66,.275,.62,AMB); p.t('Vertebral body\nand shadow',.88,.90,.60,.815,AMB)
    def ex(c,t):
        c.set_source_rgb(*RED); c.set_line_width(3); x=718; c.move_to(x,190); c.line_to(x,528); c.stroke()
        for y in(190,528): c.move_to(x-12,y); c.line_to(x+12,y); c.stroke()
        t('Measure outer wall\nto outer wall: 6 cm',868,340,RED,19)
    one('s06-24',f,'curvi',ex)
def s06_25():
    def f(p):
        p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(0,.10),(1,.10),(1,1),(0,1)],.42,False); liver_tex(p,box=(.12,.88,.14,.36))
        g=[(.24,.52),(.34,.41),(.52,.40),(.70,.47),(.77,.56),(.68,.645),(.48,.665),(.30,.62)]; p.fill(g,CA); p.line(g,.90,4,closed=True); p.shade(.28,.45,.655,1.5,16)
        p.ell(.60,.625,.045,.032,.98); p.shade(.557,.643,.635,.10,6)
        p.t('Liver',.36,.26,size=22); p.t('Gallbladder',.42,.53,col=TEAL,size=20); p.t('Stone',.90,.42,.64,.615,AMB); p.t('Clean shadow',.90,.80,.625,.80,AMB)
    one('s06-25',f)
def s06_26():
    ps=[]
    for i,n in enumerate(('Mild','Moderate','Severe')):
        p=P(333,430,'curvi',.40,21); p.fill([(0,0),(1,0),(1,.12),(0,.12)],.55,False); kidney(p,.5,.55,1.75,8,i+1); ps.append((p,i*333,45))
    def ex(c,t):
        for i,(n,d) in enumerate((('Mild','Renal pelvis open,\ncalyces just visible'),('Moderate','Pelvis and calyces dilated,\n"bear claw"'),('Severe','Calyces balloon together,\ncortex thinned'))): t(n,166+333*i,26,WHT,21); t(d,166+333*i,540,(.82,.87,.92),17)
        t('Bright = renal sinus fat.   Black = urine backing up.',500,630,AMB,18)
    compose('s06-26',ps,extra=ex)
def s08_27():
    def f(p):
        p.fill([(.40,.25),(.62,.22),(.80,.36),(.82,.62),(.68,.80),(.48,.76),(.36,.52)],.48); p.line([(.50,.36),(.59,.48),(.65,.63)],.92,9)
        p.ell(.22,.47,.075,.10,.86); p.ell(.22,.47,.042,.056,CA); p.ell(.232,.485,.012,.016,.75); p.fill([(.10,.63),(.19,.60),(.27,.65),(.26,.74),(.15,.75)],.30)
        for x,y in((.15,.67),(.20,.70),(.23,.655)): p.ell(x,y,.016,.020,CA)
        p.t('Uterus',.73,.52,size=21); p.t('Empty cavity,\nstripe only',.90,.20,.60,.47,AMB); p.t('Tubal ring',.10,.24,.18,.40,RED,21); p.t('Yolk sac',.38,.90,.236,.49,AMB); p.t('Ovary',.075,.83,.165,.72,AMB)
    one('s08-27',f,'tv')
def neck(p,thr=False):
    skin(p,.05,.12); p.fill([(0,.10),(1,.10),(1,.25),(0,.22)],.30); fibers(p,.10,.23,30)
    p.fill([(.16,.40),(.28,.28),(.50,.27),(.62,.36),(.58,.48),(.40,.54),(.22,.50)],.44 if thr else CA)
    p.line([(.16,.40),(.28,.28),(.50,.27),(.62,.36),(.58,.48),(.40,.54),(.22,.50)],.8,3,closed=True)
    if thr: p.fill([(.19,.41),(.29,.31),(.48,.30),(.57,.37),(.40,.35),(.27,.40)],.18); 
    p.ell(.66,.62,.115,.092,CA,rim=.92,rw=5); p.shade(.57,.75,.71,1.35,14)
def s09_28():
    a=P(490,640,'linear',.36); b=P(490,640,'linear',.36); neck(a); neck(b,True)
    a.t('IJV',.38,.40,col=TEAL,size=22); a.t('Carotid',.66,.62,col=RED,size=17); a.t('Large, black,\ncompresses flat',.27,.72,.33,.51,AMB,17); b.t('Clot',.41,.44,size=20); b.t('Carotid',.66,.62,col=RED,size=17); b.t('Echoes inside,\ndoes not compress',.28,.74,.33,.50,AMB,17)
    def ex(c,t): t('Normal',245,28,WHT,20); t('Thrombosed IJV',755,28,WHT,20)
    compose('s09-28',[(a,0,45),(b,510,45)],extra=ex)
def s09_29():
    a=P(490,560,'linear',.36); b=P(490,560,'linear',.36); skin(a,.06,.15); fibers(a,.06,.3,50); a.ell(.5,.55,.24,.16,CA,rim=.8); a.ell(.5,.50,.022,.018,1); a.line([(.5,.53),(.5,.60)],.45,6); a.fill([(.47,.08),(.53,.08),(.52,.38),(.48,.38)],.42)
    a.t('Vein',.35,.58,col=TEAL,size=20); a.t('Needle tip:\nbright dot',.82,.28,.525,.495,AMB,18)
    skin(b,.06,.15); fibers(b,.06,.34,50); b.fill([(0,.42),(1,.40),(1,.70),(0,.72)],CA,False); b.line([(0,.42),(1,.40)],.85,4,False); b.line([(0,.72),(1,.70)],.85,4,False); b.line([(.02,.06),(.60,.56)],1,7,False)
    for k in(1,2,3): b.line([(.02,.06+.035*k),(.57,.56+.02*k)],.42/k,3,False)
    b.t('Vein',.82,.56,col=TEAL,size=20); b.t('Tip',.78,.47,.62,.565,AMB,18); b.t('Whole shaft\nin view',.66,.20,.36,.345,AMB,18)
    def ex(c,t): t('Short axis, out of plane',245,28,WHT,20); t('Long axis, in plane',755,28,WHT,20); t('You see only a cross-section:\nfan or slide to keep finding the tip',245,650,(.82,.87,.92),16); t('Keep the shaft and tip in the beam\nbefore advancing',755,650,(.82,.87,.92),16)
    compose('s09-29',[(a,0,48),(b,510,48)],extra=ex)
def s12_30():
    def tr(p,x):
        p.ell(x,.40,.13,.15,.30); p.line([(x-.13,.44),(x-.10,.30),(x,.245),(x+.10,.30),(x+.13,.44)],.80,8); p.line([(x-.09,.38),(x,.315),(x+.09,.38)],1,7); p.shade(x-.115,x+.115,.36,.22,14)
        for k in(1,2,3): p.line([(x-.08,.38+.10*k),(x,.32+.10*k),(x+.08,.38+.10*k)],.7/k,4)
    a=P(490,560,'linear',.38); b=P(490,560,'linear',.38)
    for p in(a,b):
        skin(p,.05,.13); fibers(p,.05,.22,40); p.fill([(.06,.24),(.32,.20),(.62,.20),(.92,.26),(.88,.46),(.62,.40),(.38,.40),(.10,.46)],.50); tr(p,.40)
    a.ell(.73,.50,.075,.075,.30,rim=.75); a.line([(.665,.49),(.73,.44),(.795,.49)],1,7); a.shade(.665,.795,.47,.22,10)
    b.ell(.72,.52,.06,.055,.30,rim=.6,rw=5); b.ell(.72,.52,.022,.02,.7)
    a.t('Trachea',.36,.88,size=18); a.t('Tube in\nesophagus',.76,.86,.735,.53,RED,18); b.t('Trachea',.40,.88,size=18); b.t('Esophagus,\ncollapsed',.78,.84,.745,.535,AMB,18)
    def ex(c,t): t('Double tract: esophageal tube',245,28,RED,20); t('Normal: one air shadow',755,28,WHT,20)
    compose('s12-30',[(a,0,48),(b,510,48)],extra=ex)
def s12_31():
    ps=[]
    for i in range(3):
        p=P(333,470,'curvi',.38,21); p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(0,.10),(.62,.10),(.50,.36),(.2,.46),(0,.5)],.46)
        p.ell(.60,.80,.13,.055,CA,rim=.85); 
        if i==0: p.ell(.56,.50,.24,.17,.62,rim=.30,rw=9); r=np.random.default_rng(2); [p.ell(.56+r.uniform(-.17,.17),.50+r.uniform(-.11,.11),.022,.016,g) for g in(.95,.3,.9,.35,.95,.3,.85,.4)]
        if i==1: p.ell(.56,.50,.23,.16,CA,rim=.42,rw=10)
        if i==2: p.ell(.56,.48,.095,.062,.30,rim=.12,rw=11); p.ell(.56,.48,.035,.018,.85)
        p.t('Liver',.30,.22,size=16); p.t('Aorta',.60,.80,col=RED,size=15); ps.append((p,i*333,45))
    def ex(c,t):
        for i,(n,d) in enumerate((('Solid (full)','Large, mixed bright\ncontents'),('Clear fluid','Round, black,\nthin wall'),('Empty','Small and flat:\n"bull\'s eye"'))): t(n,166+333*i,26,WHT,21); t(d,166+333*i,575,(.82,.87,.92),17)
        t('Gastric antrum, sagittal, right lateral decubitus',500,655,AMB,17)
    compose('s12-31',ps,extra=ex)
def s14_33():
    ps=[]
    for i in range(3):
        p=P(327,500,'linear',.36); s=(0,.03,.06)[i]; skin(p,.05,.10); fibers(p,.05,.85,60); p.ell(.36,.42-s,.15,.10,CA,rim=.92,rw=5)
        if i==0: p.ell(.50,.625,.21,.095,CA,rim=.7)
        if i==1: p.ell(.50,.545,.21,.045,CA,rim=.7)
        if i==2: p.line([(.30,.485),(.50,.495),(.70,.485)],.85,5)
        p.t('FA',.36,.42-s,col=RED,size=20); 
        if i<2: p.t('FV',.50,(.625,.545)[i],col=BLU,size=20)
        else: p.t('FV closed',.50,.60,.50,.50,BLU,18)
        ps.append((p,3+i*334,45))
    def ex(c,t):
        for i,(n,d) in enumerate((('No pressure','Vein open'),('Too little pressure','Partly flat: press harder\nbefore calling it a clot'),('Full compression','Walls touch, artery stays\nround: no DVT here'))): t(n,166+334*i,26,WHT,19); t(d,166+334*i,600,(.82,.87,.92),16)
    compose('s14-33',ps,extra=ex)
def s15_34():
    def f(p):
        p.fill([(0,0),(1,0),(1,.10),(0,.10)],.55,False); p.fill([(0,.10),(1,.10),(1,1),(0,1)],.40,False); p.ell(.5,.40,.205,.295,CA,rim=.85,rw=5)
        p.line([(.40,.165),(.5,.135),(.60,.165)],.8,3); p.ell(.5,.225,.080,.040,.05,rim=.9,rw=4); p.shade(.38,.62,.695,1.35,20)
        p.fill([(.455,.69),(.545,.69),(.550,.77),(.548,1),(.452,1),(.450,.77)],.13,False); p.fill([(.474,.69),(.526,.69),(.524,1),(.476,1)],.30,False)
        for x in(.4505,.5495): p.line([(x,.70),(x,.99)],.9,3,False)
        p.t('Lens',.82,.20,.58,.225,AMB); p.t('Vitreous',.50,.44,col=TEAL,size=21); p.t('Retina',.84,.44,.695,.50,AMB); p.t('Optic nerve\nin its sheath',.80,.90,.53,.90,AMB)
    def ex(c,t):
        c.set_source_rgb(*RED); c.set_line_width(3)
        c.move_to(500,480); c.line_to(500,531); c.stroke()
        c.move_to(490,480); c.line_to(510,480); c.stroke()
        c.move_to(451,531); c.line_to(549,531); c.stroke()
        for x in(451,549): c.move_to(x,521); c.line_to(x,541); c.stroke()
        t('3 mm behind the globe',300,495,RED,18); t('ONSD: sheath to sheath',300,535,RED,18)
    one('s15-34',f,'linear',ex)
def s16_35():
    a=P(490,580,'linear',.52); b=P(490,580,'linear',.44); skin(a,.07,.10,.66,.5); r=np.random.default_rng(8)
    pts=[(x+r.uniform(-.03,.03)+(.07 if j%2 else 0),.17+.105*j+r.uniform(-.015,.015)) for j in range(5) for x in np.linspace(.0,1.0,7)]
    a.fill([(0,.10),(1,.10),(1,.75),(0,.75)],.09,False)
    sd=cv2.Subdiv2D((-200,-200,900,1100)); q=[(float(x*490+r.uniform(-14,14)),float(y*580+r.uniform(-9,9))) for x,y in pts]+[(float(x),float(y)) for x in range(-150,680,75) for y in(5,480)]
    for z in q: sd.insert(z)
    for v,cen in zip(*sd.getVoronoiFacetList([])):
        if 60<cen[1]<440: a.fill([((cen[0]+(X-cen[0])*r.uniform(.84,.90))/490,(cen[1]+(Y-cen[1])*.86)/580) for X,Y in v],.60)
    a.fill([(0,0),(1,0),(1,.07),(0,.07)],.66,False); a.fill([(0,.07),(1,.07),(1,.115),(0,.115)],.5,False)
    a.fill([(0,.74),(1,.72),(1,1),(0,1)],.30,False); a.line([(0,.74),(1,.72)],.9,5,False); fibers(a,.78,.98,30)
    skin(b,.07,.10,.62,.5); b.fill([(.20,.40),(.30,.24),(.52,.20),(.74,.27),(.80,.42),(.72,.58),(.50,.63),(.28,.57)],.13); b.line([(.20,.40),(.30,.24),(.52,.20),(.74,.27),(.80,.42),(.72,.58),(.50,.63),(.28,.57)],.7,4,closed=True)
    for _ in range(12): b.ell(r.uniform(.32,.70),r.uniform(.30,.54),.02,.011,.34)
    b.shade(.26,.74,.62,1.75,16)
    a.t('Fluid between\nfat lobules',.72,.88,.583,.537,AMB,18); b.t('Pus: dark,\nswirls when pressed',.50,.41,size=17); b.t('Brighter behind\n(enhancement)',.50,.86,size=17)
    def ex(c,t): t('Cellulitis: cobblestones',245,28,WHT,20); t('Abscess: a pocket',755,28,WHT,20); t('No pocket to drain',245,665,(.82,.87,.92),17); t('Check for vessels with color before I&D',755,650,(.82,.87,.92),17)
    compose('s16-35',[(a,0,48),(b,510,48)],extra=ex)
if __name__=='__main__':
    L=[f for n,f in list(globals().items()) if n[0]=='s' and n[1:3].isdigit()]
    for f in L: f()
    names=[f.__name__.replace('_','-') for f in L]; print(len(L))
    for k in range(2):
        S=np.zeros((1080,2000,3),np.uint8)
        for i,n in enumerate(names[k*12:k*12+12]): S[(i//4)*360:(i//4)*360+360,(i%4)*500:(i%4)*500+500]=cv2.resize(cv2.imread(f'out/{n}.jpg'),(500,360),interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'r{k}.png',S)
