"""python3 build.py -> content/sweeps/<id>-<state>.jpg (frame sheets) and content/sweeps.json (labels, checkpoints).
Runs in about two minutes. The body models are in body.py; engine.py is the virtual probe.
Then run tools/build_native_content.py, which copies both into the iPhone app."""
import json,os,sys
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from body import *
W,H,COLS=480,360,6; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','content')
INLINE={'Liver','Spleen','Right kidney','Left kidney','Bladder','Uterus','Prostate','RV','LV','RA','LA','Rib'}
HOT=('Fluid','Blood','effusion','Lung point','No shimmer','Spine seen')
S=lambda f,name,clear,pos:dict(u=f,name=name,clear=clear,pos=pos)
def path(K): return lambda u:dict(zip(('x0','tilt'),interp(K,u)))
CLIPS=[
 dict(id='ruq',tab='RUQ',title='Right upper quadrant',how='Start high at the chest base, slide toward the feet, and fan front to back at each stop.',ends=('Chest base','Liver tip'),fn=ruq,pr=PR,n=36,path=path([[0,-4.2,3],[.16,-3.6,-2],[.36,.6,9],[.52,1.4,-4],[.66,2.6,-13],[.84,6.4,-7],[1,8.4,-5]]),
  states=(('clear','Clear',dict(pos=0)),('fluid','Fluid',dict(pos=1))),stops=[
   S(0,'Above the diaphragm','Gray mirror image of the liver above the diaphragm. The spine line stops at the diaphragm.','Black above the diaphragm, a floating lung tip, and the spine line carries on past it.'),
   S(.18,'Liver to diaphragm','Liver sits flush against the bright diaphragm.','A black strip between liver and diaphragm. This was the least common site in the study.'),
   S(.56,"Morison's pouch",'Liver touches kidney with no black between them. Fan front to back through the whole kidney.','A black stripe between liver and kidney. It can show in one part of the fan and not another.'),
   S(1,'Lower pole and liver tip','The liver edge tapers off beside the lower pole, with bowel beyond it.','Black around the liver tip. This is where fluid showed most often, so the view is not done without it.')]),
 dict(id='luq',tab='LUQ',title='Left upper quadrant',how='Go more posterior and higher than on the right. Slide from the chest base to the lower pole, fanning at each stop.',ends=('Chest base','Lower pole'),fn=luq,pr=PR,n=36,path=path([[0,-3.4,2],[.22,-1.6,11],[.42,.2,2],[.60,2.4,-9],[.78,4.6,-9],[1,7.4,-6]]),
  states=(('clear','Clear',dict(pos=0)),('fluid','Fluid',dict(pos=1))),stops=[
   S(0,'Above the diaphragm','Gray mirror image above the diaphragm. The spine line stops at the diaphragm.','Black above the diaphragm, a floating lung tip, and the spine line carries on past it.'),
   S(.30,'Spleen to diaphragm','Spleen sits flush against the diaphragm and chest wall.','A black crescent under the diaphragm. In the study this was the most common site on the left, by one case.'),
   S(.62,'Spleen to kidney','Spleen and kidney meet with no black between them.','Black between spleen and kidney. Nearly as common as fluid under the diaphragm.'),
   S(1,'Spleen tip and lower pole','Spleen tapers off beside the lower pole of the kidney.','Black around the spleen tip or beside the lower pole.')]),
 dict(id='heart',tab='Heart',title='Subxiphoid heart',how='Probe nearly flat under the xiphoid with the liver as the window. Fan from back to front through the whole heart.',ends=('Back','Front'),fn=heart,pr=PH,n=40,path=lambda u:dict(tilt=-15+28*u),beat=10,
  states=(('clear','Clear',dict(pos=0)),('fluid','Effusion',dict(pos=1))),stops=[
   S(.05,'Back of the heart','Bright pericardium hugs the heart where the IVC enters. No black rim.','A black rim at the back, where fluid settles first in a supine patient.'),
   S(.54,'Four chambers','Pericardium touches the heart muscle all the way round. The walls squeeze.','A black rim all the way round. Watch the RV and RA walls for inward collapse.'),
   S(1,'Front of the heart','RV outflow meets the liver edge with no black gap. A speckled gray strip here alone is often fat.','Black in front of the RV as well as behind makes fluid more likely than fat.')]),
]
for sex,f in(('f',1),('m',0)):
    who='uterus' if f else 'bladder'; nm='female' if f else 'male'
    CLIPS+= [dict(id='pelvis-long-'+sex,tab='Pelvis long, '+('F' if f else 'M'),title=f'Pelvis, long axis ({nm})',how='Just above the pubic bone, marker to the head. Fan side to side, past both edges of the bladder.',ends=('Right side','Left side'),fn=psag,pr=P2,n=36,path=lambda u:dict(x0=0.,tilt=-25+50*u),states=(('clear','Clear',dict(pos=0,fem=f)),('fluid','Fluid',dict(pos=1,fem=f))),stops=[
       S(.04,'Beside the bladder, right','Bowel and fat beside the bladder, no black shapes.','Black with corners beside the bladder, between bowel loops.'),
       S(.5,f'Behind the {who}',('Bladder, uterus, then rectum, with no black between them.' if f else 'Bladder with seminal vesicles and prostate behind it, no black above them.'),(f'Black behind the uterus in the pouch of Douglas. A small amount can be normal in a menstruating patient.' if f else 'Black behind the bladder with pointed corners.')),
       S(.96,'Beside the bladder, left','Bowel and fat beside the bladder, no black shapes.','Black with corners beside the bladder, between bowel loops.')]),
     dict(id='pelvis-short-'+sex,tab='Pelvis short, '+('F' if f else 'M'),title=f'Pelvis, short axis ({nm})',how="Turn the marker to the patient's right. Fan from the feet toward the head, all the way over the bladder dome.",ends=('Toward the feet','Toward the head'),fn=ptra,pr=P2,n=36,path=lambda u:dict(y0=1.,tilt=24-46*u),states=(('clear','Clear',dict(pos=0,fem=f)),('fluid','Fluid',dict(pos=1,fem=f))),stops=[
       S(.12,'Low, near the bladder neck','Bladder wall is smooth and even, tissue behind it is gray.','Often still clear this low. Keep going.'),
       S(.5,f'Behind the {who}','No black behind the bladder'+(' or uterus.' if f else '. Seminal vesicles are dark gray, even and paired: do not call them fluid.'),f'Black behind the {who}, wider than it is deep.'),
       S(.76,'Beside the bladder','Bowel and fat on both sides, no black shapes.','Black on one or both sides. This was the most common pelvic site in the study.'),
       S(1,'Over the dome','Past the top of the bladder: only bowel.','Black between bowel loops above the bladder.')])]
br=lambda u:dict(_ph=u)
CLIPS.append(dict(id='lung',tab='Lung',title='Front of the chest, each side',how='Hold still over one rib space and watch the pleural line through full breaths. Then repeat lower and on the other side.',ends=('Breath in','Breath out'),fn=lung,pr=PL,n=30,path=br,loop=True,
  states=(('clear','Sliding',dict(pos=0)),('ptx','No sliding',dict(pos=1)),('point','Lung point',dict(pos=2))),stops=[
   dict(u=0,name='Watch the pleural line',clear='The bright line shimmers and its grains march back and forth with each breath, like ants on a log. Watch the line itself: the gray haze below hardly moves. This rules out pneumothorax at this spot only.',ptx='The line is bright but frozen: nothing marches along it. Suspect pneumothorax. Apnea, a mainstem tube or old scarring can look the same.',point='The shimmer comes in from one side with each breath and stops partway along the line, where lung pulls away from the wall. This confirms the edge of a pneumothorax.')]))
def raster(pr,m): return pr.scan(np.clip(m,0,1).astype(np.float32),W,H)
def job(a):
    ci,si=a; c=CLIPS[ci]; key,_,ctx=c['states'][si]; n=c['n']; fr=[]; raw=[]
    for i in range(n):
        u=i/n if c.get('loop') else i/(n-1); p=c['path'](u); k=dict(ctx)
        if '_ph' in p: k['ph']=p.pop('_ph')
        if 'beat' in c: k['ph']=(i%c['beat'])/c['beat']
        fr.append(c['pr'].image(c['fn'],k,W=W,H=H,**p)); X,Y,Z,T,Rr=c['pr'].grid(**p); L=c['fn'](X,Y,Z,Rr,T,k)['lab']; row={}
        for nme,m in L.items():
            q=raster(c['pr'],m)>130; area=int(q.sum()); thin=nme in('Diaphragm','Pericardium','Spine','Pleural line','A-line','Liver tip, no fluid','Lung point','Endometrial stripe','Spine seen above the diaphragm')
            if 'himmer' in nme: thin=True
            if area<(80 if thin else 420) or (nme in ("Blood above the diaphragm","Lung (mirror image of liver)","Lung (mirror image of spleen)") and area<3500): continue
            if thin: yy,xx=np.nonzero(q); j=np.argmin((xx-np.median(xx))**2+(yy-np.median(yy))**2); y,x=yy[j],xx[j]
            else:
                D=distance_transform_edt(np.pad(q,1))[1:-1,1:-1]
                if D.max()<4.5: continue
                yy,xx=np.nonzero(D>D.max()*.82); my,mx=yy.mean(),xx.mean(); j=np.argmin((xx-mx)**2+(yy-my)**2); y,x=yy[j],xx[j]
            row[nme]=(x/W,y/H)
        if 'Blood above the diaphragm' not in row: row.pop('Spine seen above the diaphragm',None)
        raw.append(row)
    labs=[]
    for nme in dict.fromkeys(k for r in raw for k in r):
        on=[nme in r for r in raw]; i=0
        while i<n:                                                      # smooth each unbroken run of frames; drop flickers
            if not on[i]: i+=1; continue
            j=i
            while j<n and on[j]: j+=1
            if j-i>=3:
                P=np.array([raw[k][nme] for k in range(i,j)]); P=gaussian_filter1d(P,1.3,axis=0,mode='wrap' if c.get('loop') and j-i==n else 'nearest')
                labs.append(dict(t=nme,k='in' if nme in INLINE else ('hot' if any(h in nme for h in HOT) else 'out'),f=i,p=[[round(float(a),3),round(float(b),3)] for a,b in P]))
            i=j
    rows=-(-n//COLS); sheet=np.zeros((rows*H,COLS*W),np.uint8)
    for i,f in enumerate(fr): sheet[i//COLS*H:(i//COLS+1)*H,i%COLS*W:(i%COLS+1)*W]=f
    os.makedirs(OUT+'/sweeps',exist_ok=True); fn=f"{c['id']}-{key}.jpg"; cv2.imwrite(f'{OUT}/sweeps/{fn}',sheet,[cv2.IMWRITE_JPEG_QUALITY,48,cv2.IMWRITE_JPEG_OPTIMIZE,1]); return ci,si,fn,labs
if __name__=='__main__':
    J=[(i,j) for i,c in enumerate(CLIPS) for j in range(len(c['states']))]; R={}
    with ProcessPoolExecutor(2) as ex:
        for ci,si,fn,labs in ex.map(job,J): R[ci,si]=(fn,labs)
    order=['ruq','luq','heart','pelvis-long-f','pelvis-short-f','pelvis-long-m','pelvis-short-m','lung']; d={}
    for i,c in enumerate(CLIPS):
        ss=[]
        for s in c['stops']:
            q={k:v for k,v in s.items() if k not in('u','pos')}; q['frame']=round(s['u']*(c['n']-1)); q['text']={k:(s.get(k) or s.get('pos')) for k,_,_ in c['states']}; q.pop('clear'); [q.pop(k,None) for k in('ptx','point')]; ss.append(q)
        d[c['id']]=dict(tab=c['tab'],title=c['title'],how=c['how'],ends=c['ends'],frames=c['n'],cols=COLS,w=W,h=H,loop=bool(c.get('loop')),stops=ss,states=[dict(id=k,name=nm,sheet=R[i,j][0],labels=R[i,j][1]) for j,(k,nm,_) in enumerate(c['states'])])
    json.dump({k:d[k] for k in order},open(OUT+'/sweeps.json','w'),separators=(',',':'),ensure_ascii=False)
    print(sorted((os.path.getsize(f'{OUT}/sweeps/{f}')//1024,f) for f in os.listdir(OUT+'/sweeps')),os.path.getsize(OUT+'/sweeps.json')//1024)
