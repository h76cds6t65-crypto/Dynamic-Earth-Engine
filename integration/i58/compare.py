"""Paired direct evolution; identical initial physical stock, separate histories."""
import json,time
from test_bounded import audit,stats,snapshot,BoundedSurface,FrictionSurface,F,NG,pin,mass,geometry,fraction


def error(m,s,e,t):
    x,ls=m.validate(s);y,ns=e.validate(t)
    return [float(max(abs(a-b) for a,b in zip(u,v))) for u,v in [
        ([r[0] for r in x],[r[0] for r in y]),([r[1] for r in x],[r[1] for r in y]),([r[2] for r in x],[r[2] for r in y]),([r[3] for r in x],[r[3] for r in y]),([mass(a+b) for a,b,p in ls],[mass(a+b) for a,b,p in ns]),([p for a,b,p in ls],[p for a,b,p in ns]),([geometry(a,b,d,ar)[0] for (a,b,p),d,ar in zip(ls,m.datum,m.area)],[geometry(a,b,d,ar)[0] for (a,b,p),d,ar in zip(ns,e.datum,e.area)])]]

if __name__=='__main__':
    for f in (1,2):
        _,source=snapshot(f);mask=frozenset({(1,1),(2,2)});m=BoundedSurface(source,mask);e=FrictionSurface(source,mask);s=m.initial;t=e.initial;assert m.validate(s)==e.validate(t)
        st=et=0.;errors=[0.]*7;gross={k:F(0) for k in 'EDBT'};cancel=0;maxbits=0;maxreceipt=0;maxstate=0;maxgrossdiff=0.
        for step in range(1,31):
            old=s;start=time.perf_counter();s,r=m(s,'advance',dict(opening=pin(s),dt_ns=1000000));st+=time.perf_counter()-start
            g,err,c=audit(m,old,s,r);cancel+=c
            for k,v in g.items():gross[k]+=v
            bs=stats(m,s,r);maxbits=max(maxbits,bs['bits']);maxreceipt=max(maxreceipt,bs['receipt_bytes']);maxstate=max(maxstate,bs['state_bytes'])
            if step<=10:
                start=time.perf_counter();t,tr=e(t,'advance',dict(opening=pin(t),dt_ns=1000000));et+=time.perf_counter()-start
                errors=list(map(max,zip(errors,error(m,s,e,t))));es=stats(e,t,tr)
                eg={k:sum(fraction(row[-1]) for row in tr['solid'] if row[0][0]==k) for k in 'EDBT'}
                maxgrossdiff=max(maxgrossdiff,max(float(abs(g[k]-eg[k])) for k in g))
                if step==10:print(json.dumps(dict(factor=f,step=10,bounded=bs,exact=es,bounded_seconds=st,exact_seconds=et,max_abs_cell=errors,max_abs_gross_step_kg=maxgrossdiff,heads=[pin(s),pin(t)]),sort_keys=True),flush=True)
            if step==30:print(json.dumps(dict(factor=f,step=30,bounded=bs,max_bits=maxbits,max_receipt=maxreceipt,max_state=maxstate,bounded_seconds=st,head=pin(s),cancelled_subunits=cancel,gross_kg={k:float(v) for k,v in gross.items()}),sort_keys=True),flush=True)
