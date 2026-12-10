import gzip,hashlib,json,sys
from dataclasses import asdict
from fractions import Fraction as F
from decimal import Decimal as D,localcontext
from src.mixed_bed_candidate import Column,area,exchange
from src.mixed_mesh_candidate import cells
from src.mixed_exchange_candidate import run
from src.mixed_morph_candidate import step,local_source
from src.mixed_sediment_candidate import volumes
from tools.experiment_m0r89_exchange import MASKS,initial
from tools.experiment_m0r94_sediment import oracle
from tools.experiment_m0r95_bed import analytical,dec

def dump(v):return json.dumps(v,default=str,sort_keys=True,separators=(',',':'),allow_nan=False)

def experiment(path=None):
    cases=[];raw=[];unsafe_witness=None
    for name,mask in MASKS.items():
      for kind in ('rest','pulse','dam','dry'):
        ini=initial(mask,kind); mesh,end,t,hist,_=run(6,6,500,mask,ini,.08)
        polys=cells(6,6,500,mask)
        cs={k:Column(area(polys[k][1]),F(u[0]),F(1,200) if i%5==0 else F(1,10),2*volumes(mesh,ini)[i],F(-2),F(1600),F(1,5) if i%3==0 else F(0)) for i,(k,u) in enumerate(zip(mesh.keys,ini))}
        start=sum(c.bed+c.suspended for c in cs.values()); initial_cs=cs.copy(); rows=[]; counts0=[0]*3;counts1=[0]*3
        ero=dep=F(0); nz=mix=eroded=deposited=dry=unsafe_count=0; maxwater=maxheight=F(0); exhausted=0
        for time,dt,C,old,new,tr in hist:
            dtq=F(dt)
            a,f,r,c,w,unsafe=step(mesh,old,new,tr,cs,dtq)
            b,fr,rr,cr,wr,ur=step(mesh,old,new,tr,cs,dtq,cached=False)
            assert (a,f,r,w,unsafe)==(b,fr,rr,wr,ur)
            counts0=[x+y for x,y in zip(counts0,cr)];counts1=[x+y for x,y in zip(counts1,c)]
            s=oracle(mesh,old,tr,tuple(cs[k].suspended for k in mesh.keys))
            for i,k in enumerate(mesh.keys):
                orig=cs[k]; h=F(new[i][0]); rr=r[k]; x=s[i]
                E=min(orig.bed,orig.erosion*orig.area*dtq) if h else F(0)
                dep_expected=x*orig.settling*dtq/(h+orig.settling*dtq) if h else x
                assert rr.before.suspended==x and rr.eroded==E and rr.deposited==dep_expected
                assert a[k].bed==orig.bed-E+dep_expected and a[k].suspended==x+E-dep_expected
                assert rr.height_after-rr.height_before==(dep_expected-E)/(orig.density*orig.area)
                assert a[k].depth==h and a[k].settling==orig.settling and a[k].datum==orig.datum
                assert min(a[k].bed,a[k].suspended)>=0 and (h or not a[k].suspended)
                maxheight=max(maxheight,abs((a[k].bed-initial_cs[k].bed)/(orig.density*orig.area)))
                ero+=E;dep+=dep_expected;eroded+=E>0;deposited+=dep_expected>0;dry+=not h;exhausted+=E>0 and E==orig.bed
                if k in unsafe:
                    assert h and orig.settling*dtq/h>1
                    if unsafe_witness is None:
                        try:exchange({k:rr.before},dtq)
                        except ValueError as e:assert str(e)=='unsafe settling step'
                        else:raise AssertionError('explicit must reject')
                        unsafe_witness=dict(mesh=name,kind=kind,key=k,dt=str(dtq),depth=str(h),ratio=str(orig.settling*dtq/h),explicit='REJECTED',imex='ACCEPTED')
            unsafe_count+=len(unsafe);maxwater=max(maxwater,w)
            assert sum(v.bed+v.suspended for v in a.values())==start
            for (i,j,_),x in zip(tr,f):
                if x:
                    nz+=1;mix+=('/t' in mesh.keys[i])!=('/t' in mesh.keys[j])
            rows.append(dict(time=time,dt=dt,C=C,water_old=old,water_new=new,water_transfers=tr,solid_face=f,source={k:asdict(v) for k,v in r.items()},unsafe=unsafe))
            cs=a
        assert t==.08 and maxwater<=F(1,10**12)
        if kind in ('pulse','dam'):assert ero>0 and dep>0 and nz>0
        if kind in ('pulse','dam') and name in ('checker','strip'):assert mix>0
        if kind=='dry':assert cs==initial_cs and not (ero or dep or nz)
        record=dict(mesh=name,kind=kind,keys=mesh.keys,history=rows);raw.append(record)
        cases.append(dict(mesh=name,kind=kind,cells=len(cs),steps=len(hist),face_evaluations=len(hist)*len(mesh.faces),solid_faces=nz,mixed_solid_faces=mix,erosion_events=eroded,deposition_events=deposited,dry_observations=dry,exhaustions=exhausted,unsafe_explicit_observations=unsafe_count,eroded_kg=float(ero),deposited_kg=float(dep),max_abs_height_change_m=float(maxheight),solid_residual_kg=0,max_water_residual_m3=float(maxwater),counts_reference=counts0,counts_cached=counts1,ledger_sha256=hashlib.sha256(dump(record).encode()).hexdigest()))
    assert unsafe_witness is not None
    convergence=[]
    for a,h,e in ((F(1,4),F(1,10),F(1,5)),(F(1,4),F(1,5),F(2,5)),(F(1,16),F(1,10),F(2,5)),(F(1,16),F(1,5),F(1,5))):
        c0=Column(a,h,F(10),F(1,10),F(-2),F(1600),e);ref=analytical(c0);errors=[]
        for n in (4,8,16,32):
            c=c0
            for _ in range(n):c=local_source({'a':c},F(1,n))[0]['a'].after
            assert c.bed+c.suspended==c0.bed+c0.suspended
            with localcontext() as ctx:ctx.prec=60;errors.append(abs(dec(c.suspended)-ref))
        assert all(x>y for x,y in zip(errors,errors[1:])) and errors[-1]<=D('.001')
        convergence.append(dict(area=str(a),depth=str(h),erosion=str(e),errors_kg=list(map(str,errors))))
    if path:
        with open(path,'wb') as f:f.write(gzip.compress(dump(raw).encode(),mtime=0))
    return dict(screen='PASS_BOUNDED_ONE_WAY_MORPH_NOT_ACTIVATED',cases=cases,unsafe_explicit_witness=unsafe_witness,convergence=convergence)
if __name__=='__main__': print(json.dumps(experiment(sys.argv[1] if len(sys.argv)>1 else None),sort_keys=True,indent=2,allow_nan=False))
