import hashlib,json
from pathlib import Path
from fractions import Fraction
from src import archived_transect as t

def run(source,experiment):
    rows,events=t.accepted(source,experiment);fast,n=t.observe(rows);slow,m=t.observe(rows,False);assert fast==slow and m==18*n
    out={}
    for cut,rr in fast.items():
        axis='xy'.index(cut[0]);k=int(cut[1:]); windows={'accepted_substeps':rr}; peaks={}; total=t.totals(rr)
        for width in (250_000_000,500_000_000,1_000_000_000,3_000_000_000):
            agg=t.aggregate(rr,width);assert t.totals(agg)==total;windows[str(width)]=agg
        for v,agg in zip(source['views'],windows['250000000']):
            fw=bw=0
            for f in v['faces']:
                a,b=t.coord(f['a']),t.coord(f['b'])
                if (a[axis]<k)!=(b[axis]<k):
                    fw+=int(f['ab_ng' if a[axis]<k else 'ba_ng']);bw+=int(f['ba_ng' if a[axis]<k else 'ab_ng'])
            assert (fw,bw)==(agg['water_forward_ng'],agg['water_backward_ng'])
        for kind in ('water','sediment'):
            peaks[kind]={w:t.peak(a,kind) for w,a in windows.items()};p=[abs(Fraction(*v['signed_kg_s'])) for v in peaks[kind].values()];assert all(a>=b for a,b in zip(p,p[1:]))
        out[cut]={'totals_ng':total,'windows':windows,'peaks':peaks}
    return {'scope':'synthetic archived receipt observation, not new physics','accepted_substeps':len(rows),'events':events,'cuts':out,'row_visits':{'indexed':n,'membership':m},'source_sha256':hashlib.sha256(Path('evidence/M0R30-source.json').read_bytes()).hexdigest(),'experiment_sha256':hashlib.sha256(Path('evidence/M0R30-experiment.json').read_bytes()).hexdigest()}
if __name__=='__main__':
    x=run(json.loads(Path('evidence/M0R30-source.json').read_text()),json.loads(Path('evidence/M0R30-experiment.json').read_text()));print(json.dumps(x,sort_keys=True,separators=(',',':')))
