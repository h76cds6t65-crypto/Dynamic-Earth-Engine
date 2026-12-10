"""Independent time/space fixed-step wet/dry diagnostics using existing solver."""
import json
from math import fsum,hypot
from src.swe_2d_candidate import step
from src.swe_stage_retry import retry_pair
from tools.experiment_m0r57_ritter import reference as ritter
from tools.experiment_m0r59_shore import reference as thacker, PERIOD,A,OMEGA


def fixture(kind,n,t):
    if kind=='ritter':
        u=ritter(n,0,m=1,t=t)[:n]*2
        return (0.,)*(2*n),u
    if kind=='thacker':
        z,u,_=thacker(n,t);return z,u
    raise ValueError('fixture')


def metrics(u,ref,scale,qscale,dx,H):
    return dict(depth_l1=fsum(abs(a[0]-b[0]) for a,b in zip(u,ref))/scale,
        vector_l1=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,ref))/qscale,
        front_m=sum((a[0]>=.01*H)!=(b[0]>=.01*H) for a,b in zip(u,ref))*dx*.5/2,
        tails=sum(a[0]>0 and b[0]==0 for a,b in zip(u,ref)))


def trial(kind,n,count):
    if count<=0 or count%2: raise ValueError('even count')
    L,T,H=(10.,1.,.05) if kind=='ritter' else (4.,PERIOD/4,.1)
    dx=L/n;dy=.5;dt=T/count;z,u=fixture(kind,n,0.);initial=u;previous=u
    log=[];impulses=[];low=min(v[0] for v in u);cap=0;audits=[];rows=[]
    scale=fsum(v[0] for v in initial)
    def stage(s,d,a,cs):
        return step(n,2,z,s,dx,dy,d,9.81,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs)
    for k in range(1,count+1):
        try: new,b,d,a,m=retry_pair(u,dt,stage,log)
        except (ArithmeticError,ValueError) as e:
            return dict(kind=kind,n=n,steps=count,dt=dt,failed_step=k,error=str(e),log=log,rows=rows)
        if d!=dt or log[-1][0]!='accept' or any(v[0]=='reject' for v in log[-2:]):
            return dict(kind=kind,n=n,steps=count,dt=dt,failed_step=k,error='fixed dt rejected',log=log,rows=rows)
        u=new;impulses.append(b);low=min(low,m);cap+=sum(v[1] for v in a);audits.extend(a)
        if k in (count//2,count):
            t=T*k/count;_,ref=fixture(kind,n,t)
            qscale=fsum(hypot(v[1],v[2]) for v in ref) if kind=='ritter' else scale*A*OMEGA
            residual=tuple((fsum(v[j] for v in u)-fsum(v[j] for v in initial))*dx*dy-(fsum(v[j-1] for v in impulses) if j else 0.) for j in range(3))
            rows.append(dict(t=t,states=u,qscale=qscale,scale=scale,**metrics(u,ref,scale,qscale,dx,H),
                min_h=low,max_c=max(max(v[2]) for v in log),residual=residual,limited_faces=cap,
                max_energy=max(v[3] for v in audits),newly_wet=sum(a[0]<.01*H<=b[0] for a,b in zip(previous,u)),
                newly_dry=sum(b[0]<.01*H<=a[0] for a,b in zip(previous,u))))
            previous=u
    return dict(kind=kind,n=n,steps=count,dt=dt,log=log,rows=rows)


def valid(r):
    return 'error' not in r and len(r['rows'])==2 and len(r['log'])==r['steps'] and all(v[0]=='accept' and v[1]==r['dt'] and max(v[2])<=.5 for v in r['log']) and all(x['min_h']>=0 and max(map(abs,x['residual']))<=1e-10 for x in r['rows'])


def assess(kind):
    counts=(32,64,128) if kind=='ritter' else (64,128,256)
    ref=trial(kind,32,512); temporal=[trial(kind,32,c) for c in counts]
    spatial=[temporal[-1],trial(kind,64,counts[-1]),trial(kind,128,counts[-1])]
    complete=all(valid(x) for x in [ref]+temporal+spatial)
    if all(valid(x) for x in [ref]+temporal):
        for r in temporal:
            for a,b in zip(r['rows'],ref['rows']):
                d=metrics(a['states'],b['states'],b['scale'],b['qscale'],(10. if kind=='ritter' else 4.)/32,.05 if kind=='ritter' else .1)
                a['self_depth_l1']=d['depth_l1'];a['self_vector_l1']=d['vector_l1'];a['self_front_m']=d['front_m']
        tp=all(all(a['rows'][i][k]>b['rows'][i][k] for a,b in zip(temporal,temporal[1:])) and temporal[-1]['rows'][i][k]<=bound for i in (0,1) for k,bound in [('self_depth_l1',.01),('self_vector_l1',.02)])
    else: tp=False
    sp=all(valid(x) for x in spatial) and all(all(a['rows'][i][k]>b['rows'][i][k] for a,b in zip(spatial,spatial[1:])) and spatial[-1]['rows'][i][k]<=.15 for i in (0,1) for k in ('depth_l1','vector_l1')) and all(x['front_m']<=2*(10. if kind=='ritter' else 4.)/128 for x in spatial[-1]['rows'])
    return dict(kind=kind,temporal_reference=ref,temporal=temporal,spatial=spatial,ledger_pass=complete,temporal_pass=tp,spatial_pass=sp,screen='PASS_BOUNDED' if complete and tp and sp else 'FAIL_BOUNDED')

if __name__=='__main__':
    import sys
    print(json.dumps(assess(sys.argv[1]),sort_keys=True,separators=(',',':'),allow_nan=False))
