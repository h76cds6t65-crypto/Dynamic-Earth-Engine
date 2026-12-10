"""Offline confirmation; existing solver and film closure are unchanged."""
import json
from math import fsum, sqrt
from decimal import Decimal as D, localcontext
from unittest.mock import patch
from src import swe_2d_candidate as swe
from src.swe_stage_retry import retry_pair
from src.swe_film_candidate import advance, regime
from src.swe_wetdry_limits import drain

G=9.81

def energy(u,z):
    return fsum((x*x+y*y)/(2*h)+G*h*h/2+G*h*b if h else 0. for (h,x,y),b in zip(u,z))

def residual(u,v,imp):
    return [fsum(w[k] for w in v)-fsum(w[k] for w in u)-(imp[k-1] if k else 0.) for k in range(3)]

def cap_case(h,U):
    u=((2*h,-2*h*U,0.),(2*h,-2*h*U,0.),(h,0.,0.),(2*h,2*h*U,0.),(2*h,2*h*U,0.))*2
    z=(-2*h,-2*h,0.,-2*h,-2*h)*2
    dt=.499/(U+2*sqrt(2*G*h)); traces=[]
    def capture(states,faces,neighbors,ratios,pressures):
        out,count=drain(states,faces,neighbors,ratios,pressures)
        def amounts(blocks):
            sums=[0.]*len(states)
            for block,plus,r in zip(blocks,neighbors,ratios):
                for i,(a,b) in enumerate(block): sums[i if a[0]>=0 else plus[i]]+=r*abs(a[0])
            return sums
        raw,limited=amounts(faces),amounts(out)
        assert all(o<=.99*s[0]+1e-12*s[0] for o,s in zip(limited,states))
        assert all(a[0]==b[0] and a[2-axis]==b[2-axis] for axis,block in enumerate(out) for a,b in block)
        traces.append(dict(raw=raw,limited=limited,count=count,faces=faces,output=out,pressures=pressures))
        return out,count
    def stage(s,t,a,c,skip=False):
        return swe.step(5,2,z,s,1.,1.,t,G,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=c,skip_dry=skip)
    a=[];c=[]
    with patch.object(swe,'drain',capture): v,imp=stage(u,dt,a,c)
    assert len(traces)==1 and traces[0]['count']==a[0][1]
    aa=[];cc=[]; assert (v,imp)==stage(u,dt,aa,cc,True) and (a,c)==(aa,cc)
    log=[]; result=retry_pair(u,dt,stage,log); log2=[]
    assert result==retry_pair(u,dt,lambda s,t,a,c:stage(s,t,a,c,True),log2) and log==log2
    r=residual(u,v,imp); rr=residual(u,result[0],result[1]); assert min(w[0] for w in v)>=0 and result[4]>=0
    assert max(map(abs,r+rr))<=1e-12*(1+max(abs(k) for w in u for k in w)*len(u))
    return dict(h=h,U=U,dt=dt,initial=u,bed=z,stage=v,audit=a,courant=c,trace=traces[0],residual=r,energy_change=energy(v,z)-energy(u,z),retry=log,accepted_audit=result[3],accepted_residual=rr,accepted_energy_change=energy(result[0],z)-energy(u,z))

def entropy_cases():
    from math import sin,pi
    rows=[]
    for name in ('uniform','dam','wave'):
        z=(0.,)*64
        u=tuple((.001,.00001,0.) if name=='uniform' else ((.001,0.,0.) if i%16<8 else (0.,0.,0.)) if name=='dam' else (.001+.0002*sin(2*pi*(i%16)/16),0.,0.) for i in range(64))
        es=[energy(u,z)]; audits=[]; logs=[]; residuals=[]
        def stage(s,t,a,c): return swe.step(16,4,z,s,1.,1.,t,G,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=c)
        for _ in range(20):
            speeds=[swe.speeds(v,G) for v in u]; dt=.2/(max(a for a,b in speeds)+max(b for a,b in speeds)); log=[]
            v,imp,_,a,_=retry_pair(u,dt,stage,log); residuals.append(residual(u,v,imp)); u=v; es.append(energy(u,z)); audits.extend(a); logs.extend(log)
        increases=[i for i,(a,b) in enumerate(zip(es,es[1:])) if b-a>1e-20+abs(a)*1e-12]
        rows.append(dict(name=name,energies=es,increase_indices=increases,audits=audits,retry=logs,residuals=residuals))
    return rows

def film_cases():
    rows=[]
    for h in (.0001,.0005,.001):
        for slope in (0.,.0001,-.0001):
            for tau in (1.000001e-6,.001,1.,1000.,999999.):
                nu=1e-6; k=3*nu/h**2; eq=h*G*slope/k; q=-eq if slope else h*1e-6; dt=tau/k
                out,r=advance((h,q,0.),(slope,0.),nu,1.,dt,smooth=True,front=False)
                with localcontext() as ctx:
                    ctx.prec=60; hd,qd,sd,nd,td,gd=map(D.from_float,(h,q,slope,nu,dt,G)); kd=3*nd/(hd*hd); ed=hd*gd*sd/kd; dd=qd-ed; f=1-(-kd*td).exp(); f2=1-(-2*kd*td).exp(); final=ed+dd*(1-f)
                    loss=kd/hd*(ed*ed*td+2*ed*dd*f/kd+dd*dd*f2/(2*kd))
                loss=float(loss); err=abs(r['loss']-loss); qerr=abs(out[1]-float(final))
                rows.append(dict(h=h,slope=slope,tau=tau,initial=q,final=out[1],reference=float(final),q_error=qerr,loss=r['loss'],reference_loss=loss,loss_error=err,loss_pass=err<=1e-24+1e-9*abs(loss),momentum_residual=r['momentum_residual'],energy_residual=r['energy_residual']))
    return rows

def experiment():
    caps=[cap_case(h,U) for h in (1e-4,1e-6,1e-8,1e-10) for U in (.1,1.,10.)]
    films=film_cases(); ent=entropy_cases()
    excluded=[regime((h,0.,0.),(0.,0.),1e-6,1.,smooth=True,front=False) for h in (1e-6,1e-10)]
    return dict(caps=caps,film=films,entropy=ent,excluded=excluded,summary=dict(stage_active=sum(bool(r['audit'][0][1]) for r in caps),active_faces=sum(r['audit'][0][1] for r in caps),accepted_active=sum(sum(a[1] for a in r['accepted_audit']) for r in caps),rejected_pairs=sum(any(l[0]=='reject' for l in r['retry']) for r in caps),film_fail=sum(not r['loss_pass'] for r in films),entropy_increases=sum(len(r['increase_indices']) for r in ent),skip_dry_exact=True))

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,allow_nan=False,separators=(',',':')))
