# 檢查：每個聚落的實體（不含投影）有沒有超出自己的格子。算法和畫面上的 fit() 相同
import json,numpy as np,cv2,sys,re
from collections import defaultdict
P='../page/';D=json.load(open(P+'world.json'));H=json.load(open(P+'history.json'));S=json.load(open(P+'sprites.json'));SH={s:cv2.imread(P+f'sp-{s}.webp',-1)[...,3] for s in ['base']+list('01234567')}
src=open('history.py').read();exec(src[src.index('def rings'):src.index('RG=[')]);C=D['C'];n=len(D['P'])
app=open(P+'app.js').read();LF=[.62,.72,.84,.93] # 城池已不畫在地圖上；要放回去時用這組比例
own=lambda t,c,y:y>=H['U'][t][c] and not any(l for l in H['loss'] if t in l['t'] and any(l['c'][i]==c and l['c'][i+1]<=y<l['c'][i+2] for i in range(0,len(l['c']),3)))
def look(c,y):
    u=lambda t:own(t,c,y);return 7 if u(15) else 6 if u(12) and u(11) else 5 if u(9) else 4 if u(7) and u(8) else 3 if u(6) and u(5) else 2 if u(3) and (u(5) or u(4)) else 1 if u(1) else 0
SK=[[0,0,2,3,3,5,0],[0,0,2,3,5,5,0]];Z=14;KX=np.cos(np.radians(22));bad=[];tot=0;worst=0
def body(k):
    x,y,w,h,ax,ay,u,s=S[k];return (SH[s][y:y+h,x:x+w]>215).astype('u1'),w,h
memo={}
for i in range(n):
    A=[r/16*np.array([KX,1]) for r in rings(C,lambda k:k==i+1)];mn=np.min([a.min(0) for a in A],0)-3;mx=np.max([a.max(0) for a in A],0)+3;W,Hh=((mx-mn)*Z).astype(int)+1;m=np.zeros((Hh,W),'u1');cv2.fillPoly(m,[np.round((a-mn)*Z*16).astype('i4') for a in A],1,cv2.LINE_8,4);s=H['site'][i];done=set()
    for y in H['Y'][::4]:
        k=look(i,y)
        for v in range(4):
            if (k,v) in done:continue
            done.add((k,v));key=f"t{k}{SK[k][D['P'][i]['y']] if k<2 else D['P'][i]['y']}{min(v,1) if k==0 else v}";J=[(key,s[0],s[1],s[2]*LF[v])]
            if v==0:
                for j in range(1,len(s)//3):J.append(({1:'g',2:'g',3:'w',4:'r'}[j]+str(k),s[j*3],s[j*3+1],s[j*3+2]*.84))
            for q,X,Y,R in J:
                b,w,h=body(q);f=R/16*Z/(np.hypot(w,h)*.47);bw,bh=max(1,int(w*f)),max(1,int(h*f));t=cv2.resize(b,(bw,bh),interpolation=cv2.INTER_AREA);x0=int((X/16*KX-mn[0])*Z-bw/2);y0=int((Y/16-mn[1])*Z-bh/2);a=t.sum();
                if not a:continue
                c=np.zeros_like(m);x1,y1=max(x0,0),max(y0,0);x2,y2=min(x0+bw,W),min(y0+bh,Hh);c[y1:y2,x1:x2]=t[y1-y0:y2-y0,x1-x0:x2-x0];out=1-(c*m).sum()/a;tot+=1;worst=max(worst,out)
                if out>.01:bad.append((round(float(out),3),D['P'][i]['n'],q))
print('checked',tot,'over 1% outside:',len(bad),'worst',round(float(worst),3));print(sorted(bad)[-8:])

# 田塊：每塊田的每個房屋位置，配每個時代的三種房屋。尺寸讀自 app.js
V=D['valley'];NP=len(V['plots']);r0=float(re.search(r"`h\$\{k\}\$\{.*?\}`,\s*([\d.]+)\)",app).group(1));Z=.5;tot=over=0;worst=0
for i in range(NP):
    s=H['slot'][i]
    if not s:continue
    A=[np.array(r,'f8').reshape(-1,2)*[KX,1] for r in rings(V['C'],lambda k:k==i+1)];mn=np.min([a.min(0) for a in A],0)-90;mx=np.max([a.max(0) for a in A],0)+90;W,Hh=((mx-mn)*Z).astype(int)+1;m=np.zeros((Hh,W),'u1');cv2.fillPoly(m,[np.round((a-mn)*Z*16).astype('i4').reshape(-1,1,2) for a in A],1,shift=4)
    for u in range(0,len(s),2):
        for k in range(8):
            for v in range(3):
                b,w,h=body(f'h{k}{v}');f=r0*Z/(np.hypot(w,h)*.47);bw,bh=max(1,int(w*f)),max(1,int(h*f));t=cv2.resize(b,(bw,bh),interpolation=cv2.INTER_AREA);a=t.sum()
                if not a:continue
                x0=int((s[u]*KX-mn[0])*Z-bw/2);y0=int((s[u+1]-mn[1])*Z-bh/2);X0,Y0=max(x0,0),max(y0,0);X1,Y1=min(x0+bw,W),min(y0+bh,Hh);out=1-(m[Y0:Y1,X0:X1]*t[Y0-y0:Y1-y0,X0-x0:X1-x0]).sum()/a;tot+=1;over+=out>.02;worst=max(worst,out)
print('valley houses size',r0,'checked',tot,'over 2% outside:',int(over),'worst',round(float(worst),3))
