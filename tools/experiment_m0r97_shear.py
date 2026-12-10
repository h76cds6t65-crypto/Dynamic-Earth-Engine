import json,hashlib
from collections import Counter
from dataclasses import asdict
from fractions import Fraction as F
from src.mixed_shear_candidate import coupled,Material
from src.mixed_bed_candidate import Column,area
from src.mixed_exchange_candidate import run
from src.mixed_mesh_candidate import cells
from src.mixed_sediment_candidate import volumes
from tools.experiment_m0r89_exchange import MASKS,initial
from tools.experiment_m0r94_sediment import oracle

def dump(x):return json.dumps(x,sort_keys=True,default=str,separators=(',',':'),allow_nan=False)

def terrain_control():
    rows=[]
    for label,mask in [('coarse',set()),('checker',{(0,0),(1,1)})]:
        polys=cells(2,2,500,mask)
        z=tuple(0. if sum(x for x,y in p)/len(p)<1000 else .1 for _,p in polys.values())
        ini=tuple((.2-b,0.,0.) for b in z)
        mesh,end,t,hist,_=run(2,2,500,mask,ini,.01)
        err=max(abs(a[0]-b[0]) for a,b in zip(ini,end));q=max(abs(v) for u in end for v in u[1:])
        assert err>1e-12 and q>1e-12
        rows.append(dict(mask=label,steps=len(hist),z=z,initial=ini,final=end,max_h_drift_m=err,max_abs_q_m2_s=q,screen='FAIL_NAIVE_FLAT_SOLVER_TERRAIN'))
    return rows

def experiment():
    rows=[];m=Material()
    for name,mask in MASKS.items():
      for kind in ('rest','pulse','dam','dry'):
        ini=initial(mask,kind);mesh,end,t,hist,_=run(6,6,500,mask,ini,.08)
        polys=cells(6,6,500,mask)
        cs={k:Column(area(polys[k][1]),F(u[0]),F(1,200) if i%5==0 else F(1,10),2*volumes(mesh,ini)[i],F(-2),F(1600),F(0)) for i,(k,u) in enumerate(zip(mesh.keys,ini))}
        total=sum(c.bed+c.suspended for c in cs.values());start=cs.copy(); counts=Counter();er=de=F(0); maxstress=maxheight=maxwater=F(0); audits=[];n0=n1=mixed=0
        for time,dt,C,old,new,tr in hist:
            a,d,n=coupled(mesh,old,new,tr,cs,F(dt));b,dd,nn=coupled(mesh,old,new,tr,cs,F(dt),cached=False)
            # compare scientific outputs; performance counters differ
            assert (a[:3],a[4:],d)==(b[:3],b[4:],dd)
            n0+=nn;n1+=n;out,face,rec,_,w,unsafe=a;maxwater=max(maxwater,w)
            s=oracle(mesh,old,tr,tuple(cs[k].suspended for k in mesh.keys))
            for i,k in enumerate(mesh.keys):
                h,x,y=map(F,new[i]);v=d[k];c=cs[k]
                # independent form: compare squared discharge before dividing
                status='DRY' if h==0 else 'UNSUPPORTED_SHALLOW' if h<F(1,100) else 'UNSUPPORTED_SPEED' if x*x+y*y>9*h*h else 'SUPPORTED'
                assert v.status==status;counts[status]+=1
                tau=3*(x*x+y*y)/(h*h) if status=='SUPPORTED' else None
                e=F(0) if tau is None or tau<=F(3,100) else (tau-F(3,100))/50
                assert v.tau==tau and v.erosion==e
                if tau is not None:
                    counts['ABOVE' if e else 'BELOW_OR_EQUAL']+=1;maxstress=max(maxstress,tau)
                E=min(c.bed,e*c.area*F(dt));D=s[i] if not h else s[i]*c.settling*F(dt)/(h+c.settling*F(dt))
                assert rec[k].eroded==E and rec[k].deposited==D
                assert out[k].bed==c.bed-E+D and out[k].suspended==s[i]+E-D
                assert min(out[k].bed,out[k].suspended)>=0 and (h or not out[k].suspended)
                assert rec[k].height_after-rec[k].height_before==(D-E)/(c.density*c.area)
                er+=E;de+=D;counts['EROSION_EVENTS']+=E>0;maxheight=max(maxheight,abs((out[k].bed-start[k].bed)/(c.density*c.area)))
            for (i,j,_),f in zip(tr,face):
                if f and ('/t' in mesh.keys[i])!=('/t' in mesh.keys[j]):mixed+=1
            assert sum(c.bed+c.suspended for c in out.values())==total
            audits.append(hashlib.sha256(dump((time,dt,new,face,{k:asdict(v) for k,v in d.items()},{k:asdict(v) for k,v in rec.items()})).encode()).hexdigest());cs=out
        if kind in ('rest','dry'):assert er==0
        assert t==.08 and maxwater<=F(1,10**12)
        rows.append(dict(mask=name,kind=kind,steps=len(hist),counts=dict(counts),eroded_kg=float(er),deposited_kg=float(de),max_tau_pa=float(maxstress),max_abs_dz_m=float(maxheight),water_residual_m3=float(maxwater),solid_residual_kg=0,reference_evaluations=n0,cached_evaluations=n1,mixed_solid_faces=mixed,step_hashes=audits))
    for k in ('ABOVE','BELOW_OR_EQUAL','UNSUPPORTED_SHALLOW'):assert sum(r['counts'].get(k,0) for r in rows)>0,k
    assert sum(r['mixed_solid_faces'] for r in rows)>0
    return dict(screen='PASS_BOUNDED_SHEAR_DIAGNOSTIC_TERRAIN_BLOCKED',cases=rows,terrain_negative_controls=terrain_control())
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True,allow_nan=False))
