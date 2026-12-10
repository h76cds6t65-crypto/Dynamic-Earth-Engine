import gzip, hashlib, json, sys
from fractions import Fraction as Q
from src.mixed_exchange_candidate import run
from src.mixed_sediment_candidate import volumes,transport
from tools.experiment_m0r89_exchange import MASKS,initial


def oracle(mesh, old, transfers, stock):
    # Independent receiver accumulation: retained fraction plus incoming shares.
    v=volumes(mesh,old); n=len(v); outgoing=[Q(0)]*n; incoming=[[] for _ in v]
    for i,j,tr in transfers:
        if j is None or not tr[0]: continue
        d,r=(i,j) if tr[0]>0 else (j,i); f=abs(Q(tr[0]))/v[d]
        outgoing[d]+=f; incoming[r].append((d,f))
    return tuple(stock[i]*(1-outgoing[i])+sum((stock[d]*f for d,f in incoming[i]),Q(0)) for i in range(n))


def serial(q): return [str(q.numerator),str(q.denominator)]

def experiment(path=None):
    cases=[]; raw=[]
    for name,mask in MASKS.items():
      for scenario,kind in [('rest_uniform','rest'),('pulse_heterogeneous','pulse'),('dam_uniform','dam'),('pulse_clean','pulse'),('dry','dry')]:
        ini=initial(mask,kind); mesh,end,t,hist,_=run(6,6,500,mask,ini,.12)
        c=tuple(Q(i%7,2) if scenario=='pulse_heterogeneous' else Q(2) if scenario in ('rest_uniform','dam_uniform') else Q(0) for i in range(len(ini)))
        stock=tuple(v*x for v,x in zip(volumes(mesh,ini),c)); start=stock; lo=min((x for v,x in zip(ini,c) if v[0]),default=Q(0)); hi=max((x for v,x in zip(ini,c) if v[0]),default=Q(0))
        maxwater=Q(0); maxbound=Q(0); maxuniform=Q(0); minwet=None; tiny=0; div0=div1=positive=mixed=0; records=[]
        for time,dt,C,old,new,tr in hist:
            a,f,d,w=transport(mesh,old,new,tr,stock); b,fr,dr,wr=transport(mesh,old,new,tr,stock,shortcut=False)
            assert (a,f,w)==(b,fr,wr) and a==oracle(mesh,old,tr,stock)
            assert sum(a)==sum(start) and min(a)>=0
            div0+=dr;div1+=d;maxwater=max(maxwater,w)
            for s,v in zip(a,volumes(mesh,new)):
                if not v: assert not s; continue
                minwet=v if minwet is None else min(minwet,v)
                if v<Q(1,10**12): tiny+=1;continue
                z=s/v;maxbound=max(maxbound,lo-z,z-hi)
                if lo==hi:maxuniform=max(maxuniform,abs(z-lo))
            for (i,j,_),x in zip(tr,f):
                if x:
                    positive+=1
                    if ('/t' in mesh.keys[i])!=('/t' in mesh.keys[j]):mixed+=1
            records.append(dict(time=time,dt=dt,water_old=old,water_new=new,water_transfers=tr,stock_before=list(map(serial,stock)),stock_after=list(map(serial,a)),solid_face=list(map(serial,f))))
            stock=a
        newwet=sum(u[0]==0 and v[0]>0 and s>0 for u,v,s in zip(ini,end,stock))
        assert maxbound<=Q(1,10**10) and maxuniform<=Q(1,10**10) and t==.12
        if scenario=='dam_uniform':assert newwet>0
        if name in ('checker','strip') and scenario in ('dam_uniform','pulse_heterogeneous'):assert mixed>0
        if scenario in ('pulse_clean','dry'):assert not any(stock)
        rec=dict(mesh=name,scenario=scenario,keys=mesh.keys,areas=mesh.areas,history=records)
        data=json.dumps(rec,sort_keys=True,separators=(',',':'),allow_nan=False).encode(); raw.append(rec)
        cases.append(dict(mesh=name,scenario=scenario,cells=len(stock),steps=len(hist),face_evaluations=len(hist)*len(mesh.faces),nonzero_solid_faces=positive,mixed_solid_faces=mixed,newly_wet_with_sediment=newwet,initial_solid_kg=float(sum(start)),final_solid_kg=float(sum(stock)),solid_residual_kg=0,water_residual_m3=float(maxwater),concentration_bound_error_kg_m3=float(maxbound),uniform_error_kg_m3=float(maxuniform),min_wet_m3=float(minwet) if minwet is not None else None,tiny_wet_observations=tiny,divisions_reference=div0,divisions_cached=div1,ledger_sha256=hashlib.sha256(data).hexdigest()))
    if path:
        with open(path,'wb') as f:f.write(gzip.compress(json.dumps(raw,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),mtime=0))
    return dict(screen='PASS_BOUNDED_PASSIVE_TRANSPORT_NOT_ACTIVATED',cases=cases)
if __name__=='__main__':print(json.dumps(experiment(sys.argv[1] if len(sys.argv)>1 else None),sort_keys=True,indent=2,allow_nan=False))
