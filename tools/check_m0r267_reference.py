import json
from fractions import Fraction as F
from src.mixed_exchange_candidate import geometry,rates,advance
from src.mixed_sediment_candidate import transport
from src.e018_subcycle import subcycle,extensive
from tools.experiment_m0r267_e018 import MASKS,init

def check():
    results=[]
    for mask in MASKS:
        m=geometry(2,3,500,mask)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind);x,_=subcycle(m,u,s,F(1,8000),64,ratio=1)
            for _ in range(64):
                r,f=rates(m,u,9.81);v,tr=advance(m,u,1/8000,r,f);s,_,_,_=transport(m,u,v,tr,s);u=v
            y=extensive(m,u,s)
            w,z=(float(sum(abs(a[d]-b[d]) for a,b in zip(x,y))) for d in (0,3))
            results.append(dict(mask=sorted(mask),kind=kind,water_m3=w,sediment_kg=z,passed=w<=1e-12 and z<=1e-10))
    return results
if __name__=='__main__':print(json.dumps(check(),sort_keys=True))
