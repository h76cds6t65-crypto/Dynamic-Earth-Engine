import copy,json,random,statistics,tempfile,time,sys
from src.m0 import digest,canonical,Rejected
from src.physical_durable_candidate import World,command
from src.reentry_audit_candidate import inspect,deficit_range
from src.staged_water_candidate import step as water_step
from src.soil_nutrient_interface import step as nutrient_step
from tools.experiment_m0r166_physical_durable import case,make_plan,dump
from tools.experiment_m0r164_biomass import independent_totals
from tools.experiment_m0r163_aquifer_river import forcing as river_force
from tools.experiment_m0r160_water import forcing as water_force
from tools.experiment_m0r169_nutrient import force,check

def reject(fn):
    try:fn()
    except Rejected as e:return str(e)
    raise AssertionError('unexpected success')

def science():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for i in range(6):
            c,s,df=case(i%4)
            if i>=4:
                l=s['state']['land'];l['water']['surface']=100000000;l['column']['config'][4]=1
            path=f'{d}/{i}.db';w=World(path,c,s);plan=make_plan(i%4,w,s,df);receipts=[]
            for cmd,ref in plan:
                r=w.execute(cmd);assert json.loads(r)['native']==json.loads(canonical(ref));receipts.append(r);w.checkpoint()
            final=w.verify();saved=dump(w);l=final['state']['land'];cmd=plan[-1][0];rr=json.loads(receipts[-1]);a=inspect(c,final,rr,cmd)
            assert independent_totals(final['state'])==independent_totals(s['state']);assert a['plant_bound_water_ng']==sum(l['biomass']['cohorts'].values())*1400
            area,depth,p=l['column']['config'][:3];cap=area*depth*p//10**6
            if l['column']['event'] is None:
                valid=[x for x in range(p+1) if area*depth*x//10**6==cap-l['water']['soil']];assert a['new_event_deficit_range']==([valid[0],valid[-1]] if valid else None)
            else:assert a['event_deficit']==l['column']['event'][2]
            assert a['phase_matches_last_declared_caps']
            new=command(w,final,2,'second-cycle','water',river_force(c,final,df));durable=reject(lambda:w.execute(new));assert 'terminal' in durable
            direct=reject(lambda:water_step(c.runoff.land,l,water_force(l,df)))
            assert ('unsupported nutrient transport' in direct if any(a['land_np_pmol'].values()) else 'event deficit' in direct)
            hypothesis=None
            if a['event_deficit'] is not None:
                f=force(l,a['event_deficit'],cmd['forcing']['caps']);h=check(c.runoff.land,l,f);hypothesis=dict(accepted_ng=h['column_receipt']['ponded']['accepted_ng'],proposal_pin=h['proposal_pin'],residual=h['residual']);assert not any(h['residual'].values())
                assert h['proposal']['column']['cumulative']==l['column']['cumulative']+hypothesis['accepted_ng']
            else:
                f=force(l,df,cmd['forcing']['caps']);assert 'event deficit' in reject(lambda:nutrient_step(c.runoff.land,l,f))
            assert dump(w)==saved;w.close();w=World(path,c,s);assert w.verify()==final and dump(w)==saved
            assert [w.execute(q) for q,_ in plan]==receipts;assert dump(w)==saved;w.close()
            rows.append(dict(case=i,audit=a,terminal_rejection=durable,native_rejection=direct,hypothesis=hypothesis,final=final,receipts=[json.loads(r) for r in receipts],totals=independent_totals(final['state'])))
    return dict(cases=len(rows),durable_rejects=len(rows),native_np_rejects=sum('nutrient' in r['native_rejection'] for r in rows),native_event_rejects=sum('event deficit' in r['native_rejection'] for r in rows),hypotheses=sum(r['hypothesis'] is not None for r in rows),positive_hypotheses=sum(r['hypothesis'] is not None and r['hypothesis']['accepted_ng']>0 for r in rows),records=rows)

def cost():
    rng=random.Random(170);args=[]
    for _ in range(1000):
        a=rng.randrange(1,1001);d=rng.randrange(1,100000001);p=rng.randrange(400001);cap=a*d*p//10**6;args.append((a,d,p,rng.randrange(cap+1)))
    ref=[deficit_range(*x,integer=False) for x in args];assert [deficit_range(*x) for x in args]==ref;pairs=[]
    for i in range(5):
        pair={}
        for m in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(10):assert [deficit_range(*x,integer=m) for x in args]==ref
            pair[str(m)]=time.perf_counter_ns()-t
        pairs.append(pair)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);n=sum(x<1 for x in ratios);return dict(pairs_ns=pairs,calls_per_side=10000,median_ratio=med,faster_pairs=n,adopted=med<=.95 and n>=4)
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
