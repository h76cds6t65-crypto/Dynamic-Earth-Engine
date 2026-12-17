"""Bounded direct evolution diagnostic, not durable replay or formal acceptance."""
import json,time
from coast_friction import FrictionSurface
from test_layered import snapshot
from src.r02_epoch_ledger import pin,canonical
from src.r02_epoch_physics import fraction

if __name__=='__main__':
    for f in (1,2):
        _,source=snapshot(f);m=FrictionSurface(source,frozenset({(1,1),(2,2)}));s=m.initial
        for step in range(1,11):
            start=time.perf_counter()
            try:
                n,r=m(s,'advance',dict(opening=pin(s),dt_ns=1000000))
            except (ValueError,ArithmeticError) as exc:
                print(json.dumps(dict(factor=f,step=step,status='REJECTED',error=str(exc),accepted_tick_ns=s['tick'])),flush=True);break
            x,ls=m.validate(n)
            values=[v for row in x for v in row]+[v for a,b,p in ls for v in [p]+[v for _,v in a+b]]
            print(json.dumps(dict(factor=f,step=step,status='PASS',tick_ns=n['tick'],state_bytes=len(canonical(n)),receipt_bytes=len(canonical(r)),max_den_bits=max(v.denominator.bit_length() for v in values),seconds=time.perf_counter()-start,head=pin(n))),flush=True)
            s=n
