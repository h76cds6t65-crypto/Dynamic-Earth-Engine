# 真實地球貼圖：Natural Earth（公有領域）、NASA Blue Marble（公有領域）、ETOPO1（NOAA，公有領域；fatiando 10' 版 CC BY 4.0）
import numpy as np,cv2,json,netCDF4
from scipy import ndimage as nd
R='bm/mpl_toolkits/basemap_data/'
LON0,LON1,LAT0,LAT1=66.,152.,-12.,57.
def geo(f):
    d=json.load(open(f));o=[]
    for t in d['features']:
        g=t['geometry']
        if g and g['coordinates']:o.append((t['properties'],g))
    return o
def raster(feats,W,H,l0,l1,a0,a1,sel=lambda p:True):
    m=np.zeros((H,W),'u1');S=1<<6
    for p,g in feats:
        if not sel(p):continue
        for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            rs=[]
            for r in poly:
                q=np.asarray(r,'f8')[:,:2];x=(q[:,0]-l0)/(l1-l0)*W-.5;y=(a1-q[:,1])/(a1-a0)*H-.5
                if x.max()<-9 or x.min()>W+9 or y.max()<-9 or y.min()>H+9:continue
                rs.append(np.round(np.stack([x,y],1)*S).astype('i4'))
            if rs:
                b=np.vstack(rs)/S;X0,Y0=np.floor(b.min(0)).astype(int)-2;X1,Y1=np.ceil(b.max(0)).astype(int)+3;X0,Y0=max(X0,0),max(Y0,0);X1,Y1=min(X1,W),min(Y1,H)
                if X1<=X0 or Y1<=Y0:continue
                t=np.zeros((Y1-Y0,X1-X0),'u1');cv2.fillPoly(t,[r-np.array([X0,Y0])*S for r in rs],255,cv2.LINE_AA,6);m[Y0:Y1,X0:X1]=np.maximum(m[Y0:Y1,X0:X1],t)
    return m
LAND=geo('ne_10m_land.geojson')+geo('ne_10m_minor_islands.geojson');LAKE=geo('ne_10m_lakes.geojson')
def mask(W,H,l0,l1,a0,a1,rk):
    a=raster(LAND,W,H,l0,l1,a0,a1).astype('f4')/255;b=raster(LAKE,W,H,l0,l1,a0,a1,lambda p:(p.get('scalerank') or 0)<=rk).astype('f4')/255;return a*(1-b)
n=netCDF4.Dataset('topo10.nc');Z=np.asarray(n.variables['topography'][:],'f4')[::-1]  # north first
def elev(W,H,l0,l1,a0,a1):
    X,Y=np.meshgrid(((np.arange(W)+.5)/W*(l1-l0)+l0+180)*6,(90-((1-(np.arange(H)+.5)/H)*(a1-a0)+a0))*6);return cv2.remap(Z,X.astype('f4'),Y.astype('f4'),cv2.INTER_CUBIC)
SR=cv2.imread(R+'shadedrelief.jpg');BM=cv2.imread(R+'bmng.jpg')
def crop(im,W,H,l0,l1,a0,a1):
    h,w=im.shape[:2];x0,x1=(l0+180)/360*w,(l1+180)/360*w;y0,y1=(90-a1)/180*h,(90-a0)/180*h
    X,Y=np.meshgrid(x0+(np.arange(W)+.5)/W*(x1-x0)-.5,y0+(np.arange(H)+.5)/H*(y1-y0)-.5);k=(x1-x0)/W
    s=cv2.GaussianBlur(im,(0,0),max(.01,.45*k)) if k>1.2 else im
    return cv2.remap(s,X.astype('f4'),Y.astype('f4'),cv2.INTER_CUBIC if k<1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('f4')/255
def nblur(x,m,s):
    q=cv2.GaussianBlur(x*(m[...,None] if x.ndim==3 else m),(0,0),s);d=cv2.GaussianBlur(m,(0,0),s);return q/np.maximum(d[...,None] if x.ndim==3 else d,1e-3)
def build(tag,W,H,l0,l1,a0,a1,rk,qb,qs):
    k=W/(l1-l0);lm=mask(W,H,l0,l1,a0,a1,rk);land=(lm>.5);z=elev(W,H,l0,l1,a0,a1)
    b=crop(BM,W,H,l0,l1,a0,a1);safe=nd.binary_erosion(land,iterations=max(1,int(k*.10))).astype('f4')*(b[...,0]<b[...,1]*1.18+.02)
    fill=nblur(b,safe,max(2,k*.22));fill2=nblur(b,safe,k*1.2);w=np.clip(cv2.GaussianBlur(safe,(0,0),max(1,k*.12))*4,0,1)[...,None];dn=np.clip(cv2.GaussianBlur(safe,(0,0),k*1.2)*60,0,1)[...,None];fill2=fill2*dn+np.array([.12,.27,.17],'f4')*(1-dn);g=np.where(safe[...,None]>.5,b,fill*w+fill2*(1-w))
    g=np.clip(g,0,1)**.66*1.12                                   # 夜色般的原圖提亮
    lu=g@np.array([.114,.587,.299],'f4');g=lu[...,None]+(g-lu[...,None])*1.18
    green=np.clip((g[...,1]-g[...,2])*5+.35,0,1);t=np.clip(z/4200,0,1);snow=np.clip((lu-.74)*5,0,1)*(1-green)
    lat=np.abs(np.linspace(a1,a0,H))[:,None]
    jade=np.stack([np.full_like(t,.50),np.full_like(t,.68),np.full_like(t,.42)],2);azu=np.stack([np.full_like(t,.60),np.full_like(t,.55),np.full_like(t,.36)],2)
    mix=(.30*green*(1-np.clip(t*2.2,0,1)))[...,None];g=g*(1-mix)+jade*mix
    hi=np.clip((z-1300)/2600,0,1)*np.clip(1.15-lat/62,0,1);mix=(.26*hi*(1-snow))[...,None];g=g*(1-mix)+azu*mix
    g=g*(1-.5*snow[...,None])+np.array([.95,.96,.95])*.5*snow[...,None]
    d=np.clip(-z,0,8000);sh=lambda x:x*x*(3-2*x)
    c0,c1,c2,c3=[np.array(c[::-1],'f4') for c in((.47,.70,.70),(.255,.505,.585),(.135,.345,.455),(.075,.225,.335))]
    q=sh(np.clip(d/220,0,1))[...,None];o=c0*(1-q)+c1*q;q=sh(np.clip((d-150)/2600,0,1))[...,None];o=o*(1-q)+c2*q;q=sh(np.clip((d-2600)/3400,0,1))[...,None];o=o*(1-q)+c3*q
    ol=cv2.cvtColor(crop(BM,W,H,l0,l1,a0,a1),cv2.COLOR_BGR2GRAY);rip=ol-cv2.GaussianBlur(ol,(0,0),k*.7);o=o*(1+np.clip(rip*3.2,-.22,.3)[...,None]*np.clip(d/300,0,1)[...,None])
    a=lm[...,None];img=o*(1-a)+g*a
    cv2.imwrite(f'out/{tag}base.webp',np.clip(img*255,0,255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,qb])
    s=cv2.cvtColor(crop(SR,W,H,l0,l1,a0,a1),cv2.COLOR_BGR2GRAY);lf=land.astype('f4');s1=nblur(s,lf,k*.42);r=(s/np.maximum(s1,.05)-1)*lf
    zz=np.log1p(np.maximum(z,0)/350);gx,gy=np.gradient(cv2.GaussianBlur(zz,(0,0),max(1,k*.12)));lo=(gx*-1+gy*-1)*-k*.55
    rr=np.clip(r*2.35,-1,1)*.86+np.clip(lo,-.35,.35)*lf
    cv2.imwrite(f'out/{tag}shade.webp',np.clip(128+rr*112,0,255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,qs])
    sd=nd.distance_transform_edt(land)-nd.distance_transform_edt(~land);sub=(lm-.5);sd=np.where(np.abs(sd)<=1.01,sub*2*.7,sd-np.sign(sd)*.5)*(2048/360/k)
    sd=cv2.GaussianBlur(sd.astype('f4'),(0,0),.7);cv2.imwrite(f'out/{tag}coast.webp',np.clip(128+sd*5,0,255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,92]);return lm,z
if __name__=='__main__':
    import os
    build('w',4096,2048,-180,180,-90,90,2,80,72);build('f',2580,2070,LON0,LON1,LAT0,LAT1,4,82,76)
    z=elev(2048,1024,-180,180,-90,90)/1000;hh=np.where(z>0,128+127*np.sqrt(np.clip(z/6.5,0,1)),127-127*np.sqrt(np.clip(-z/8,0,1)));cv2.imwrite('out/height.webp',np.clip(cv2.GaussianBlur(hh.astype('f4'),(0,0),.8),0,255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,94])
    for f in sorted(os.listdir('out')):print(f,os.path.getsize('out/'+f)//1024)
    a=cv2.imread('out/fbase.webp');s=cv2.imread('out/fshade.webp',0).astype('f4')/128-1;v=np.clip(a*(1+np.where(s<0,s*.95,s*.42))[...,None],0,255).astype('u1');cv2.imwrite('v.jpg',v);cv2.imwrite('v2.jpg',v[600:1400,1100:2100]);w=cv2.imread('out/wbase.webp');cv2.imwrite('v3.jpg',cv2.resize(w,(1600,800),interpolation=cv2.INTER_AREA))
