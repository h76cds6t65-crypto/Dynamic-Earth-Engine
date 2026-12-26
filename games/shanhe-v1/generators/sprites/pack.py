import cv2,numpy as np,json,os,glob
m={}
for f in glob.glob('meta*.json'):m.update(json.load(open(f)))
IT={}
def item(k,p,ax,ay,upp):
    a=cv2.imread(p,-1);n=a.shape[0];al=a[...,3]>9;ys=np.where(al.any(1))[0];xs=np.where(al.any(0))[0];x0,x1,y0,y1=xs[0],xs[-1]+1,ys[0],ys[-1]+1;b=a[y0:y1,x0:x1].copy();b[b[...,3]<4]=0;return (k,b,ax*n-x0,ay*n-y0,upp)
for k,(ax,ay,u) in m.items():
    s=k[1] if k[0] in 'tgwrpbhu' else 'base';IT.setdefault(s,[]).append(item(k,f'png/{k}.png',ax,ay,u))
J={};T=0
for s,it in sorted(IT.items()):
    W=1536 if s!='base' else 1024;it.sort(key=lambda t:-t[1].shape[0]);x=y=8;rh=0;P=[]
    for k,b,ax,ay,u in it:
        h,w=b.shape[:2]
        if x+w+8>W:x=8;y+=(rh+15)//8*8;rh=0
        P.append((b,x,y));J[k]=[x,y,w,h,round(ax,1),round(ay,1),round(u,2),s];x+=(w+15)//8*8;rh=max(rh,h)
    H=(y+rh+15)//8*8;S=np.zeros((H,W,4),'u1')
    for b,x,y in P:S[y:y+b.shape[0],x:x+b.shape[1]]=b
    f=f'../../page/sp-{s}.webp';cv2.imwrite(f,S,[cv2.IMWRITE_WEBP_QUALITY,82]);T+=os.path.getsize(f);print(s,W,H,len(it),os.path.getsize(f)//1024)
json.dump(J,open('../../page/sprites.json','w'),separators=(',',':'));print(len(J),'sprites',T//1024,'KB')
