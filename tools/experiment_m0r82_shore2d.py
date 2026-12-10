"""Independent circular moving shoreline and unchanged solver diagnostic."""
import json, math as m, pathlib, sys
from scipy.integrate import quad
from src.swe_2d_candidate import step
from src.swe_stage_retry import retry_pair
G,H,A,B=9.81,.1,.25,.1
W=m.sqrt(2*G*B); T=m.pi/(2*W); R=m.sqrt(H/B); V=m.pi*H*H/(2*B)
def reference(n,t,phase):
    d=4/n; theta=W*t+phase; X,Y=A*m.cos(theta),A*m.sin(theta); vx,vy=-A*W*m.sin(theta),A*W*m.cos(theta)
    z=[];u=[];wet=[]
    for j in range(n):
        yl=-2+j*d;yr=yl+d;p,q=yl-Y,yr-Y
        for i in range(n):
            xl=-2+i*d;xr=xl+d;l,r=xl-X,xr-X
            z.append(B*(xl*xl+xl*xr+xr*xr+yl*yl+yl*yr+yr*yr)/3)
            lo,hi=max(-R,l),min(R,r)
            if hi<=lo or max(p,0,-q)**2+max(l,0,-r)**2>=R*R:h=a=0.
            else:
                def f(x,depth):
                    s=m.sqrt(max(0.,R*R-x*x));y0,y1=max(p,-s),min(q,s)
                    if y1<=y0:return 0.
                    return ((H-B*x*x)*(y1-y0)-B*(y1**3-y0**3)/3) if depth else y1-y0
                pts=sorted({x for yy in (p,q) if abs(yy)<R for x in (-m.sqrt(R*R-yy*yy),m.sqrt(R*R-yy*yy)) if lo<x<hi})
                h=quad(f,lo,hi,args=(True,),points=pts,epsabs=1e-12,epsrel=1e-12)[0]/d**2
                a=quad(f,lo,hi,args=(False,),points=pts,epsabs=1e-12,epsrel=1e-12)[0]/d**2
            u.append((h,h*vx,h*vy));wet.append(a)
    actual=(m.fsum(x[0] for x in u)*d*d,m.fsum(wet)*d*d,m.fsum(x[1] for x in u)*d*d,m.fsum(x[2] for x in u)*d*d)
    err=max(abs(a-b) for a,b in zip(actual,(V,m.pi*R*R,V*vx,V*vy)))
    if err>1e-10 or min(x[0] for x in u)<0:raise ArithmeticError('reference integral')
    return tuple(z),tuple(u),tuple(wet),err

def trial(n,count,phase):
    d=4/n;dt=T/count;z,u,_,re=reference(n,0,phase);initial=previous=u
    log=[];audits=[];imp=[];rows=[];minh=min(x[0] for x in u)
    def stage(s,dt,a,cs):return step(n,n,z,s,d,d,dt,G,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs)
    for k in range(1,count+1):
        try:new,b,used,a,low=retry_pair(u,dt,stage,log)
        except (ArithmeticError,ValueError) as e:return dict(n=n,count=count,phase=phase,error=str(e),failed_step=k,rows=rows,log=log)
        if used!=dt or len(log)!=k:return dict(n=n,count=count,phase=phase,error='fixed dt rejected',failed_step=k,rows=rows,log=log)
        u=new;imp.append(b);audits.extend(a);minh=min(minh,low)
        if k in (count//2,count):
            t=T*k/count;_,ref,wet,e=reference(n,t,phase);re=max(re,e)
            residual=[(m.fsum(x[j] for x in u)-m.fsum(x[j] for x in initial))*d*d-(m.fsum(x[j-1] for x in imp) if j else 0.) for j in range(3)]
            rows.append(dict(t=t,states=u,reference=ref,depth_l1=m.fsum(abs(a[0]-b[0]) for a,b in zip(u,ref))*d*d/V,vector_l1=m.fsum(m.hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,ref))*d*d/(V*A*W),front_m=sum((a[0]>=.01*H)!=(b[0]>=.01*H) for a,b in zip(u,ref))*d*d/(2*m.pi*R),exact_wet_area=m.fsum(wet)*d*d,threshold_wet_area=sum(a[0]>=.01*H for a in u)*d*d,newly_wet=sum(a[0]<.01*H<=b[0] for a,b in zip(previous,u)),newly_dry=sum(b[0]<.01*H<=a[0] for a,b in zip(previous,u)),tails=sum(a[0]>0 and b[0]==0 for a,b in zip(u,ref)),residual=residual,min_h=minh,max_c=max(max(v[2]) for v in log),caps=sum(a[1] for a in audits),fallbacks=sum(a[0] for a in audits),max_energy=max(a[3] for a in audits)))
            previous=u
    return dict(n=n,count=count,phase=phase,reference_error=re,rows=rows,log=log,audits=audits)

def valid(r):return 'error' not in r and len(r['rows'])==2 and len(r['log'])==r['count'] and all(x['min_h']>=0 and x['max_c']<=.5 and max(map(abs,x['residual']))<=1e-10 for x in r['rows'])
def screen(rs):
    if not all(valid(r) for r in rs):return False
    return all(all(a>b for a,b in zip(vals,vals[1:])) and vals[-1]<=.15 for key in ('depth_l1','vector_l1') for vals in [[max(x[key] for x in r['rows']) for r in rs]]) and all(x['front_m']<=8/rs[-1]['n'] for x in rs[-1]['rows'])
def rotate(u,n):
    out=[None]*(n*n)
    for j in range(n):
        for i in range(n):
            h,x,y=u[j*n+i];out[i*n+n-1-j]=(h,-y,x)
    return out

def write(dest,name,value): (dest/name).write_text(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
def experiment(dest,which):
    dest=pathlib.Path(dest);dest.mkdir(parents=True,exist_ok=True)
    if which in ('0','1'):
        idx=int(which);phase=idx*m.pi/4
        for n,count in ((16,32),(24,48),(32,64)):write(dest,f'phase{idx}_{n}.json',trial(n,count,phase))
    elif which=='rotation':write(dest,'rotation16.json',trial(16,32,m.pi/2))
    elif which=='summary':
        groups=[[json.loads((dest/f'phase{i}_{n}.json').read_text()) for n in (16,24,32)] for i in (0,1)];rot=json.loads((dest/'rotation16.json').read_text());runs=groups[0]+groups[1]+[rot]
        covariance=None
        if valid(rot) and valid(groups[0][0]):covariance=max(abs(a-b) for x,y in zip(groups[0][0]['rows'],rot['rows']) for v,w in zip(rotate(x['states'],16),y['states']) for a,b in zip(v,w))
        s=dict(groups=[[dict(n=r['n'],count=r['count'],valid=valid(r),rows=[{k:v for k,v in x.items() if k not in ('states','reference')} for x in r['rows']],error=r.get('error')) for r in rs] for rs in groups],phase_pass=[screen(rs) for rs in groups],rotation_error=covariance,rotation_pass=covariance is not None and covariance<=1e-12,steps=sum(sum(x[0]=='accept' for x in r['log']) for r in runs),all_valid=all(valid(r) for r in runs),max_reference_error=max(r.get('reference_error',0.) for r in runs));s['screen']='PASS_BOUNDED' if all(s['phase_pass']) and s['rotation_pass'] and s['all_valid'] else 'FAIL_BOUNDED';write(dest,'summary.json',s);print(s)
    else:raise ValueError(which)
if __name__=='__main__':experiment(sys.argv[1],sys.argv[2])
