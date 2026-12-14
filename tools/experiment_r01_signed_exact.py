import json, random, importlib.util, sys
from fractions import Fraction as F
from src.m1_acscs import Face,correct,correct_exact
from src.r01_signed_exact import candidate,build_faces
from src.r01_matched_flux import prepare,Run,compare
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import MASKS,init


def controls():
    # Real-sized reversal: 4/3 ng forward -> 7/3 ng backward.
    s={'a':F(10),'b':F(10)}
    f=[Face('p','a','b',F(4,3),F(0)),Face('n','b','a',F(0),F(7,3))]
    z,r=correct_exact(s,f);assert z=={'a':F(37,3),'b':F(23,3)}
    # competing outgoing requests plus an upper bound
    s={'a':F(10),'b':F(0),'c':F(0)}
    f=[Face('1','a','b',F(2),F(20)),Face('2','a','c',F(2),F(20))]
    z,r=correct_exact(s,f,upper={'a':F(10),'b':F(4),'c':F(10)})
    assert z=={'a':F(1),'b':F(4),'c':F(5)}
    z,r=correct_exact(s,[Face('1','a','b',F(1,3),F(2,3))]);assert r[0]['applied']==0 and r[0]['reference']-r[0]['flux']==F(1,3)
    z,r=correct_exact(s,[Face('1','a','b',F(2),F(2)),Face('2','b','c',F(0),F(2))]);assert r[1]['applied']==0
    # A donor cannot finance a later outgoing transfer with earlier incoming credit.
    rejects=0
    for fs in ([Face('1','a','b',F(11),F(11))],[Face('1','a','b',F(0),F(-1))],[Face('1','a','b',0,F(1))],[f[0],f[0]]):
        try:correct_exact(s,fs)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    rng=random.Random(140126);limited=0
    for _ in range(400):
        s={str(k):F(rng.randrange(100),rng.randrange(1,10)) for k in range(8)}
        avail=s.copy();fs=[]
        for i in range(24):
            a,b=rng.sample(list(s),2);v=avail[a]*F(rng.randrange(5),4);avail[a]-=v
            fs.append(Face(str(i),a,b,v,F(rng.randrange(100),rng.randrange(1,10))))
        z,r=correct_exact(s,fs);assert (z,r)==correct_exact(s,fs[::-1])
        assert sum(z.values())==sum(s.values()) and min(z.values())>=0
        for k in s:assert sum(x['flux'] for x in r if x['left']==k)<=s[k]
        for x in r:assert min(x['low'],x['reference'])<=x['flux']<=max(x['low'],x['reference'])
        limited+=sum(x['reference']!=x['flux'] for x in r)
    return dict(manufactured_controls=4,rejections=rejects,random_fractional_cases=400,random_unresolved_channels=limited)


def legacy(path):
    spec=importlib.util.spec_from_file_location('acscs_original',path);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    rng=random.Random(140127)
    for i in range(1000):
        s={str(k):rng.randrange(100) for k in range(8)};avail=s.copy();fs=[]
        for j in range(24):
            a,b=rng.sample(list(s),2);v=rng.randrange(avail[a]+1);avail[a]-=v
            fs.append(Face(str(j),a,b,v,rng.randrange(100)))
        assert correct(s,fs,threshold=1+i%3)==m.correct(s,fs,threshold=1+i%3)
    return 1000


def science():
    cases=[];steps=channels=applied=unresolved=opposite=rejects=windows=0
    for mask in MASKS:
        s=prepare(2,3,500,mask);m=s.mesh
        for kind in ('rest','pulse','moving'):
            u,z=init(m,kind);x=extensive(m,u,z);err=[F(0)]*4;worse=0;tracer_defect=F(0);tracer_windows=0
            for n in range(4):
                a,al=subcycle_exact(m,x,F(1,4000),2);b,bl=subcycle_exact(m,x,F(1,16000),8)
                low=Run(s.topology,1,n*500000,250000,x,al);ref=Run(s.topology,1,n*500000,62500,x,bl)
                steps+=10;windows+=1
                rows=compare(s,low,ref,500000)
                assert build_faces(s,low,rows)==build_faces(s,low,rows,indexed=False)
                final,records=candidate(s,low,ref,500000)
                indexed={r['id']:r for r in records};bykey={(g,e,f):(k,sgn) for g,e,f,k,sgn in s.strips}
                for key,l,r,*_ in rows:
                    k,sign=bykey[key[4:]];pos=indexed[f'{k:08d}/0'];neg=indexed[f'{k:08d}/1']
                    target=(r[2]-r[3])*10**12;old=(l[2]-l[3])*10**12;new=(pos['flux']-neg['flux'])*sign
                    err[0]+=abs(old-target);err[1]+=abs(new-target);opposite+=old*target<0
                    channels+=2;applied+=bool(pos['applied'])+bool(neg['applied']);unresolved+=bool(pos['unresolved'])+bool(neg['unresolved'])
                e0=sum(abs((v[3]-w[3])*10**12) for v,w in zip(a,b));e1=sum(abs(final[k].exact-w[3]*10**12) for k,w in zip(m.keys,b))
                err[2]+=e0;err[3]+=e1;worse+=e1>e0
                if kind!='pulse':
                    assert all(v[3]==2*v[0] for v in a+b)
                    defect=sum(abs(final[k].exact-2*v[0]*10**12) for k,v in zip(m.keys,a))
                    tracer_defect+=defect;tracer_windows+=bool(defect)
                assert sum(v.exact for v in final.values())==sum(v[3]*10**12 for v in x)
                x=a # uncorrected physics continues; candidate never committed
            cases.append(dict(mask=sorted(mask),kind=kind,net_flux_low_error_ng=float(err[0]),net_flux_candidate_error_ng=float(err[1]),stock_low_error_ng=float(err[2]),stock_candidate_error_ng=float(err[3]),stock_worse_windows=worse,constant_tracer_defect_ng=float(tracer_defect) if kind!='pulse' else None,constant_tracer_defect_windows=tracer_windows if kind!='pulse' else None))
    return dict(cases=cases,physical_steps=steps,windows=windows,mixed_direction_channels=channels,applied_channels=applied,unresolved_channels=unresolved,opposite_net_pairs=opposite,formal='NOT_RUN',r02='NOT_ACTIVATED',**controls())


if __name__=='__main__':
    result=science()
    if len(sys.argv)>1:result['legacy_equivalence_cases']=legacy(sys.argv[1])
    print(json.dumps(result,sort_keys=True))
