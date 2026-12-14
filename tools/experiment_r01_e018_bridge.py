import json
from fractions import Fraction as F
from src.mixed_exchange_candidate import geometry
from src.e018_subcycle import subcycle
from src.r01_e018_bridge import bridge, refine_after_window
from tools.experiment_m0r267_e018 import MASKS,init


def science():
    count=windows=reverse=debt=remaps=checks=rejects=0
    for mask in MASKS:
        m=geometry(2,3,500,mask)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind)
            for dt,n,ratio in ((F(1,8000),64,1),(F(1,1000),8,2),(F(1,2000),16,2),(F(1,4000),32,2)):
                final,log=subcycle(m,u,s,dt,n,ratio=ratio)
                states,w=bridge(2,3,500,mask,1,dt,ratio,log)
                assert tuple(x.suspended.exact for x in states)==tuple(a[3]*10**12 for a in final)
                assert len(w)==n//ratio*(3 if len(mask)==1 else 5)
                assert all(x[-2]+x[-1]==x[-4]-x[-3] for x in w)
                count+=n;windows+=len(w);reverse+=sum(x[-3]>0 for x in w);debt+=sum(bool(x[-1]) for x in w)
                target=mask|{next((r,c) for r in range(2) for c in range(3) if (r,c) not in mask)}
                new,rec=refine_after_window(2,3,500,states,target)
                assert len(rec)==1
                for name in ('water','suspended','solid'):
                    for attr in ('ng','debt','exact'):
                        assert sum(getattr(getattr(x,name),attr) for x in states)==sum(getattr(getattr(x,name),attr) for x in new);checks+=1
                remaps+=1
                if count==64:
                    a,b,rs,p,c=log[0]
                    bad=[(a,b,rs[:-1],p,c)]+list(log[1:])
                    wrong=list(rs);i,j,v=wrong[0];wrong[0]=(i,j,v[:3]+(v[3]+F(1),))
                    for args in ((dt,ratio,bad),(dt,ratio,[(a,b,tuple(wrong),p,c)]+list(log[1:])),(F(1,3),ratio,log),(dt,3,log)):
                        try:bridge(2,3,500,mask,1,*args)
                        except ValueError:rejects+=1
                        else:raise AssertionError('invalid accepted')
    return dict(scope='NATIVE_READ_ONLY_E018_TO_E017_BRIDGE',steps=count,windows=windows,negative_direction_windows=reverse,noninteger_net_windows=debt,refinements=remaps,stock_checks=checks,rejections=rejects,formal='NOT_RUN',r02='NOT_ACTIVATED')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
