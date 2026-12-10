"""Independent bounded fixed-quantum replay against M98 exact ledger."""
import gzip,json,hashlib,sys
from pathlib import Path
from fractions import Fraction as F
from src.mixed_ledger_candidate import decode,Ledger
from src.mixed_quantum_candidate import floor,transport,local
from tools.experiment_m0r98_cost import workload,validate

QUANTA=(F(1,10**12),F(1,10**6))

def compare(rows,q):
    g=rows[0];keys=g['keys'];areas=[F(a) for a in g['areas']];n=len(keys)
    start=g['columns']; b=tuple(floor(start[k]['bed']/q) for k in keys);s=tuple(floor(start[k]['suspended']/q) for k in keys)
    init=[(b[i]*q-start[k]['bed'],s[i]*q-start[k]['suspended']) for i,k in enumerate(keys)]
    initial=sum(abs(x)+abs(y) for x,y in init);budget=initial;total=sum(b)+sum(s)
    ref_total=sum(start[k]['bed']+start[k]['suspended'] for k in keys)
    ledger=Ledger(True);ledger.append(dict(kind='genesis',quantum=q,keys=keys,bed=b,suspended=s,representation_error=init))
    stats=[]; failures=[]
    for r in rows[1:]:
        oldvol=[F(u[0])*a for u,a in zip(r['old'],areas)];newvol=[F(u[0])*a for u,a in zip(r['new'],areas)]
        moved,faces,err=transport(s,oldvol,newvol,g['geometry'],r['water_faces'])
        bs=[];ss=[];localerrors=[];face_dev=max(abs(a*q-v) for a,v in zip(faces,r['solid_faces']));exdev=F(0);height=F(0);l1=F(0);maxlocal=F(0);dt=F(r['dt'])
        delta=[0]*n;outgoing=[0]*n
        for (i,j,*_),v in zip(g['geometry'],faces):
            delta[i]-=v
            if j is not None:
                delta[j]+=v
                outgoing[i if v>=0 else j]+=abs(v)
            else:assert v==0
        assert all(o<=v for o,v in zip(outgoing,s)) and tuple(v+d for v,d in zip(s,delta))==moved
        for i,k in enumerate(keys):
            rr=r['source'][k];a=rr['before'];ref=rr['after'];h=a['depth'];w=a['settling']; demand=a['erosion']*a['area']*dt/q if h else F(0); frac=w*dt/(h+w*dt) if h else F(1)
            bi,si,e,d,ee,de=local(b[i],moved[i],demand,frac,dry=not h)
            assert min(bi,si)>=0 and bi+si==b[i]+moved[i] and (h or not si) and -1<ee<=0 and -1<de<=0
            bs.append(bi);ss.append(si);localerrors.append((e,d,ee*q,de*q));maxlocal=max(maxlocal,abs(ee*q),abs(de*q))
            l1+=abs(bi*q-ref['bed'])+abs(si*q-ref['suspended']);height=max(height,abs(a['datum']+bi*q/(a['density']*a['area'])-rr['height_after']));exdev=max(exdev,abs(e*q-rr['eroded']),abs(d*q-rr['deposited']))
        b,s=tuple(bs),tuple(ss);assert sum(b)+sum(s)==total and (sum(b)+sum(s))*q-ref_total==sum(x+y for x,y in init)
        budget+=q*(2*sum(bool(v[2][0]) for v in r['water_faces'])+4*n)
        limit_l1=F(1,10**8) if q==QUANTA[0] else F(1,100);limit_h=F(1,10**11) if q==QUANTA[0] else F(1,10**5)
        if l1>budget or l1>limit_l1 or height>limit_h:failures.append(r['tick'])
        ledger.append(dict(kind='step',tick=r['tick'],bed=b,suspended=s,face_units=faces,face_errors=[v*q for v in err],local=localerrors))
        stats.append(dict(tick=r['tick']+1,l1_kg=float(l1),bound_kg=float(budget),height_max_m=float(height),face_deviation_max_kg=float(face_dev),source_deviation_max_kg=float(exdev),rounding_max_kg=float(max(maxlocal,max(map(abs,err))*q)),signed_face_rounding_sum_kg=float(sum(err)*q),signed_source_rounding_sum_kg=float(sum(x[2]+x[3] for x in localerrors)),max_stock_bits=max(v.bit_length() for v in b+s),integer_residual=0))
    data,sha,size=ledger.finish()
    return dict(quantum_kg=float(q),initial_l1_kg=float(initial),initial_mass_error_kg=float(total*q-ref_total),stats=stats,failures=failures,raw_bytes=size,gzip_bytes=len(data),sha256=sha,gzip_sha256=hashlib.sha256(data).hexdigest()),data

def experiment(outdir=None):
    baseline=json.loads(Path('evidence/M0R98-science.json').read_text())['cases'];cases=[]
    for spec in baseline:
        n,m,steps=spec['n'],spec['mask'],spec['steps'];science,_,raw=workload(n,m,steps,True,True);assert science==spec and validate(raw,science)
        rows=[json.loads(l,object_hook=decode) for l in gzip.decompress(raw).splitlines()];result=[]
        for q in QUANTA:
            summary,data=compare(rows,q);result.append(summary)
            if outdir:Path(outdir,f'{n}-{m}-{steps}-{q.denominator}.jsonl.gz').write_bytes(data)
        cases.append(dict(n=n,mask=m,steps=steps,reference_sha=spec['ledger_sha256'],exact_denominator_bits=spec['stats'][-1]['denominator_max_bits'],quantized=result))
    return dict(screen='PASS_BOUNDED' if not any(q['failures'] for c in cases for q in c['quantized']) else 'FAIL_BOUNDED',cases=cases)

if __name__=='__main__':print(json.dumps(experiment(sys.argv[1] if len(sys.argv)>1 else None),sort_keys=True,indent=2))
