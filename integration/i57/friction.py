"""Native Manning damping on extensive stocks; exact impulse and kinetic loss.
Only friction energy, not total hydromorphodynamic energy conservation.
"""
from fractions import Fraction as F
from pathlib import Path
import json, subprocess, math
from layered import native
from src.coast_mixed_support import require


def kinetic(v,q):
    require(v>=0 and (v or not any(q)),'kinetic stock')
    return F(500)*sum(z*z for z in q)/v if v else F(0)


def friction(rows,areas,dt):
    require(type(dt) is F and dt>0 and len(rows)==len(areas),'friction support')
    payload=[]
    for r,a in zip(rows,areas,strict=True):
        v,qx,qy,_=r;require(a>0 and v>=0 and (v or not (qx or qy)),'friction stock')
        floats=[float(v),float(a),float(qx/a),float(qy/a)]
        require(all(math.isfinite(x) for x in floats) and (not v or floats[0]>0) and (not qx or floats[2]!=0) and (not qy or floats[3]!=0),'binary64 range')
        payload.append([floats[0],floats[1],floats[2:]])
    script=Path(__file__).with_name('native_friction.cjs')
    proc=subprocess.run(['node',str(script),str(native.WORKER.with_name('m0r268_material_registry.js'))],input=json.dumps(dict(dt=float(dt),rows=payload),allow_nan=False),text=True,capture_output=True,check=True,timeout=15)
    factors=json.loads(proc.stdout);require(len(factors)==len(rows),'factor count')
    result=[];receipts=[]
    for r,f in zip(rows,factors,strict=True):
        require(type(f) in (int,float) and math.isfinite(f) and 0<=f<=1,'factor')
        v,qx,qy,s=r;f=F(f);q=(qx,qy);after=tuple(x*f for x in q)
        loss=kinetic(v,q)-kinetic(v,after);require(loss>=0,'negative dissipation')
        result.append((v,*after,s));receipts.append((f,tuple(b-a for a,b in zip(q,after)),loss))
    return tuple(result),tuple(receipts)
