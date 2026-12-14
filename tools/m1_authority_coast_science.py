"""Native short coastal histories and deliberately constructed negative/positive controls."""
import json, math
from src import m1_authority_coast as c, m1_authority_bridge as b
from src.m0 import digest, Rejected

DT=1_000_000


def raised(f):
    s=c.genesis(f); old=b.copy(s); s,a=c.change(s,5000); s,z=c.change(s,0)
    assert len(a['connected'])==22*f*f and len(z['disconnected'])==22*f*f
    assert s['tick']==old['tick']==0
    return s,a,z


def run():
    rows=[]; counts=[0,0]
    for f in (1,2,4):
        s,a,z=raised(f); y=b.copy(s); trace=[]; wet=dry=faces=solids=0; projection=momentum=0.; gross={k:0 for k in ('E','D','B','T','dry')}; opening={k:s[k] for k in ('sea_in','sea_out','rain','solid_out')}
        for i in range(5):
            s,r,p=c.step(s,DT); wet+=r['wet'];dry+=r['dry'];faces+=len(r['water']);solids+=len(r['solid']);projection=max(projection,r['max_projection_ng']);momentum=max(momentum,*r['external_momentum_residual'])
            for v in r['solid']:gross[v['kind']]+=v['amount_ng']
            if f==1:
                y,q,d=c.step(y,DT,cached=False);assert s==y and r==q;counts[0]+=d;counts[1]+=p
            trace.append([digest(s),digest(r)])
        rows.append(dict(factor=f,steps=5,dt_ns=DT,initial=s['initial'],final=list(b.totals(s['cells'])),raise_connected=len(a['connected']),drop_disconnected=len(z['disconnected']),initial_boundary=opening,external={k:s[k]-opening[k] for k in opening},wet=wet,dry=dry,face_rows=faces,solid_rows=solids,gross_ng=gross,max_projection_ng=projection,max_momentum_residual=momentum,trace=trace))
    s,_,_=raised(1);x=next(v for v in s['cells'] if v['id']=='r0c2');x['susp_ng']=10**9;x['q']=[-.3*x['water_ng']/(c.RHO*c.KG),0];s['initial'][1]+=10**9;c.verify(s);z,r,_=c.step(s,DT);assert z['solid_out']>0
    export=dict(solid_out_ng=z['solid_out'],sea_out_ng=z['sea_out']-s['sea_out'],sea_in_ng=z['sea_in']-s['sea_in'],receipt=digest(r))
    s=c.genesis(1);x=next(v for v in s['cells'] if v['id']=='r4c4');x['water_ng']=10**12;x['susp_ng']=10**9;s['initial'][0]+=10**12;s['initial'][1]+=10**9;c.verify(s);z,r,_=c.step(s,DT);d=[v for v in r['solid'] if v['kind']=='dry'];assert r['dry']>0 and sum(v['amount_ng'] for v in d)>0
    dry=dict(wet_to_dry=r['dry'],dry_deposit_ng=sum(v['amount_ng'] for v in d),rows=d,receipt=digest(r))
    s=c.genesis(4);s,r,_=c.step(s,123457);total=sum(v[1] for v in r['rain']);rem=sum(v[2] for v in r['rain']);assert total*10**6+rem==len(r['rain'])*10*123457*250**2
    s,r2,_=c.step(s,123457);assert sum(v[1] for v in r2['rain'])*10**6+sum(v[2] for v in r2['rain'])==len(r2['rain'])*10*123457*250**2+rem
    rain=dict(first_ng=total,first_remainder=rem,second_ng=sum(v[1] for v in r2['rain']),second_remainder=sum(v[2] for v in r2['rain']))
    s,_,_=raised(1);before=digest(s);rejections=[]
    for name,fn in [('duplicate face',lambda:c.step(s,DT,inject=True)),('excess duration',lambda:c.step(s,DT+1)),('invalid level',lambda:c.change(s,10**9)),('missing receipt',lambda:missing(s)),('CFL',lambda:c.worker(s,10**9))]:
        try:fn()
        except Rejected:rejections.append(name)
        else:raise AssertionError(name)
    assert digest(s)==before
    return dict(status='LOCAL_COAST_ADAPTER_PASS_NOT_ACTIVATED',scope='five 1ms steps per factor; constructed export/dry/rain controls separate; original 1s gate NOT_RUN',rows=rows,export_control=export,dry_control=dry,rain_control=rain,rejections=rejections,cache=dict(property_calls=counts,trace_exact=True),formal_changes=0)


def missing(s):
    r=c.worker(s,DT)['result'];r['rows'].pop();c.project(s,r)


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
