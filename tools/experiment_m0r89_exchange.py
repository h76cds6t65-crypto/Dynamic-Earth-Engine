import json,math,hashlib,gzip,sys
from src.mixed_exchange_candidate import geometry,run,ghost,rates,advance
from src.mixed_mesh_candidate import cells
from tools.experiment_m0r88_flux import oracle,close

MASKS={'coarse':set(),'full':{(r,c) for r in range(6) for c in range(6)},'checker':{(r,c) for r in range(6) for c in range(6) if (r+c)%2==0},'strip':{(r,c) for r in range(6) for c in range(6) if abs(r-c)<=1}}

def initial(mask,kind):
    p=cells(6,6,500,mask); out=[]
    for _,poly in p.values():
        x=sum(a for a,b in poly)/len(poly)/2000;y=sum(b for a,b in poly)/len(poly)/2000
        if kind=='rest': u=(.1,0.,0.)
        elif kind=='dry':u=(0.,0.,0.)
        elif kind=='dam':u=(.1 if x<1.5 else 0.,0.,0.)
        else:
            h=.1+.025*math.exp(-((x-1.5)**2+(y+1.5)**2));u=(h,h*.12,h*-.07)
        out.append(u)
    return tuple(out)

def total(mesh,u): return tuple(math.fsum(a*v[k] for a,v in zip(mesh.areas,u)) for k in range(3))

def experiment(ledger_path=None):
    cases=[]; ledgers=[]
    for name,mask in MASKS.items():
      for kind in ('rest','pulse','dam','dry'):
        ini=initial(mask,kind); mesh,end,t,hist,builds=run(6,6,500,mask,ini,.12)
        unc=run(6,6,500,mask,ini,.12,cached=False)
        assert (mesh,end,t,hist)==unc[:4]
        maxcell=maxoracle=0.; boundary=[[],[],[]]; count=mixed=0
        for time,dt,C,old,new,tr in hist:
          assert C<=.4 and min(v[0] for v in new)>=0
          d=[[[] for k in range(3)] for v in old]
          for (i,j,L,f),(a,b,v) in zip(mesh.faces,tr):
            assert (i,j)==(a,b)
            other=old[j] if j is not None else ghost(old[i],f)
            ref=oracle(old[i],other,(f.nx,f.ny))
            for k in range(3):
              expected=dt*L*ref[k]; maxoracle=max(maxoracle,abs(v[k]-expected));assert math.isclose(v[k],expected,rel_tol=1e-12,abs_tol=1e-12)
              d[i][k].append(-v[k])
              if j is not None:d[j][k].append(v[k])
              else:boundary[k].append(-v[k])
            if j is None:assert v[0]==0
            else:
              count+=1
              if ('/t' in mesh.keys[i])!=('/t' in mesh.keys[j]):mixed+=1
          for i,(a,b) in enumerate(zip(old,new)):
            for k in range(3):maxcell=max(maxcell,abs((b[k]-a[k])*mesh.areas[i]-math.fsum(d[i][k])))
        a,b=total(mesh,ini),total(mesh,end); wall=tuple(math.fsum(x) for x in boundary);res=tuple(b[k]-a[k]-wall[k] for k in range(3))
        wet=sum(u[0]==0 and v[0]>0 for u,v in zip(ini,end));rest=max(abs(a-b) for u,v in zip(ini,end) for a,b in zip(u,v)) if kind in ('rest','dry') else None
        assert max(map(abs,res))<=1e-12 and maxcell<=1e-12 and t==.12
        if rest is not None: assert rest<=1e-12
        if kind=='dam':assert wet>0
        raw=dict(mesh=name,kind=kind,keys=mesh.keys,areas=mesh.areas,faces=[(i,j,L,f.nx,f.ny) for i,j,L,f in mesh.faces],history=hist)
        digest=hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
        if ledger_path is not None:ledgers.append(raw)
        cases.append(dict(ledger_sha256=digest,mesh=name,kind=kind,cells=len(end),steps=len(hist),duration_s=t,initial_integral=a,final_integral=b,wall_impulse=wall,residual=res,max_cell_residual=maxcell,max_oracle_residual=maxoracle,newly_wet=wet,min_h=min(v[0] for v in end),max_cfl=max(x[2] for x in hist),rest_error=rest,internal_exchanges=count,mixed_exchanges=mixed,cached_builds=builds,uncached_builds=unc[4],face_evaluations=len(hist)*len(mesh.faces)))
    if ledger_path is not None:
        with open(ledger_path,'wb') as f:f.write(gzip.compress(json.dumps(ledgers,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),mtime=0))
    return {'screen':'PASS_BOUNDED_FIRST_ORDER_FLAT_EXCHANGE','cases':cases}
if __name__=='__main__': print(json.dumps(experiment(sys.argv[1] if len(sys.argv)>1 else None),sort_keys=True,indent=2,allow_nan=False))
