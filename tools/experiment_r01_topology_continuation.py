import json
from fractions import Fraction as F
from src.e018_subcycle import subcycle,subcycle_exact,hydro
from src.mixed_exchange_candidate import geometry
from src.r01_topology_continuation import genesis,advance
from tools.experiment_m0r267_e018 import MASKS,init


def science():
    cases=steps=windows=remaps=checks=rejects=lossy=0
    dt=F(1,4000)
    for mask in MASKS:
        m=geometry(2,3,500,mask)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind);cp=genesis(2,3,500,mask,u,s)
            a,al=subcycle(m,u,s,dt,8,ratio=2)
            assert (a,al)==subcycle_exact(m,cp.x,dt,8,ratio=2)
            mid,w1,_,l1=advance(cp,cp.token,dt,4)
            end,w2,_,l2=advance(mid,mid.token,dt,4)
            assert end.x==a and l1+l2==al and end.tick==2000000
            target=mask|{next((r,c) for r in range(2) for c in range(3) if (r,c) not in mask)}
            cut,w3,rr,l3=advance(cp,cp.token,dt,4,target=target)
            assert cut.epoch==1 and cut.tick==1000000 and l3==l1
            newm=geometry(2,3,500,target)
            projected=subcycle(newm,hydro(newm,cut.x),tuple(x[3] for x in cut.x),dt,2)[1][0][0]
            lossy+=sum(x!=y for x,y in zip(projected,cut.x))
            done,w4,_,l4=advance(cut,cut.token,dt,4)
            assert l4[0][0]==cut.x and done.tick==2000000 and done.epoch==1
            assert all(w[1]==0 and 0<=w[5]<w[6]<=cut.tick for w in w3)
            assert all(w[1]==1 and cut.tick<=w[5]<w[6]<=done.tick for w in w4)
            assert {w[0] for w in w3}.isdisjoint({w[0] for w in w4})
            for d in range(4):
                assert sum(x[d] for x in done.x)-sum(x[d] for x in cp.x)+sum(v[d] for _,_,rs,_,_ in l3+l4 for i,j,v in rs if j is None)==0
                checks+=1
            for bad in (cp.token,mid.token,cut.token[:-1]+(cut.tick+1,)):
                try:advance(cut,bad,dt,2)
                except ValueError:rejects+=1
                else:raise AssertionError('stale token accepted')
            cases+=1;steps+=len(l3)+len(l4);windows+=len(w3)+len(w4);remaps+=len(rr)
    return dict(cases=cases,continued_steps=steps,mixed_windows=windows,remaps=remaps,exact_global_checks=checks,stale_rejections=rejects,lossy_binary64_cell_controls=lossy,segmented_exact_cases=cases,formal='NOT_RUN',r02='NOT_ACTIVATED')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
