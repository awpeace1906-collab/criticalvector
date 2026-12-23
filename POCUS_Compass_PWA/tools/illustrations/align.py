"""Fit an AI-refined 1024x576 render onto the 1000x720 label-free drawing it came from, so the label layer lands on the anatomy.
usage: align.py <id> <render.jpg>   (reads base/<id>.png, writes refined/<id>.jpg)"""
import sys,os,cv2,numpy as np
def prep(i): g=cv2.GaussianBlur(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY),(0,0),7).astype(np.float32); return cv2.resize(g,(250,180),interpolation=cv2.INTER_AREA)
def corr(a,b): a=a-a.mean(); b=b-b.mean(); return float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()+1e-6))
def fit(name,path):
    base=cv2.imread(f'base/{name}.png'); r=cv2.resize(cv2.imread(path),(1280,720),interpolation=cv2.INTER_CUBIC)
    if name=='s15-34': r[:,:144]=r[:,144:145]; r[:,1136:]=r[:,1135:1136]   # grey side bars in this render
    full=r; B=prep(base); best=(-1,)
    def view(sx,sy,tx,ty): # sample render: x_r = 640+(x-500)*sx+tx
        M=np.float32([[sx,0,640-500*sx+tx],[0,sy,360-360*sy+ty]]); return cv2.warpAffine(full,M,(1000,720),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT,borderValue=(13,8,5))
    p=[1.0,1.0,0.0,0.0]; cand=[(corr(prep(view(sx,sy,0,0)),B),sx,sy,0.,0.) for sx in(.97,1,1.04,1.1,1.16,1.22,1.28) for sy in(.92,.96,1,1.04)]
    for c in sorted(cand)[::-1][:3]:
        s,p=c[0],list(c[1:]); st=[.03,.03,10,10]
        while st[0]>.0015:
            imp=False
            for i in range(4):
                for d in(-1,1):
                    q=p[:]; q[i]+=d*st[i]; v=corr(prep(view(*q)),B)
                    if v>s: s,p,imp=v,q,True
            if not imp: st=[x/2 for x in st]
        if s>best[0]: best=(s,p)
    os.makedirs('refined',exist_ok=True); g=cv2.cvtColor(view(*best[1]),cv2.COLOR_BGR2GRAY); cv2.imwrite(f'refined/{name}.jpg',cv2.merge([g,g,g]))
    print(name,'match %.3f'%best[0],'stretch %.2f x %.2f shift %.0f,%.0f'%tuple(best[1]))
if __name__=='__main__': fit(*sys.argv[1:3])
