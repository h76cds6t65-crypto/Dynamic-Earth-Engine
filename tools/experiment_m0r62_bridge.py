import json
from src.swe_ng_bridge import genesis,advance
from src.m0 import digest


def fixture(dry=False):
    water=tuple(12500000000000 if not dry or i%4 in (1,2) else 0 for i in range(16))
    q=tuple((0.,0.) if dry else (.001*(1+i%3),.0005*(i%4-1)) for i in range(16))
    bed=tuple(0. if dry else .001*(i%5) for i in range(16))
    return genesis(4,4,500,water,q,bed)


def trial(dry):
    s=fixture(dry); initial=s; rows=[]
    for _ in range(8 if dry else 20):
        s,r=advance(s,10**7); rows.append(r)
    return dict(dry=dry,steps=len(rows),initial_ng=sum(initial['water_ng'].values()),final_ng=sum(s['water_ng'].values()),newly_wet=sum(not initial['water_ng'][k] and s['water_ng'][k]>0 for k in s['water_ng']),max_depth_error_ng=max(r['max_depth_error_ng'] for r in rows),max_debt_ng=max(r['max_debt_ng'] for r in rows),max_momentum_residual=max(abs(x) for r in rows for x in r['momentum_residual']),max_energy_delta=max(abs(r['energy_delta']) for r in rows),max_speed_delta=max(r['max_speed_delta'] for r in rows),max_c=max(r['max_c'] for r in rows),state_hash=digest(s),final=s,receipts=rows)


def experiment():
    rows=[trial(False),trial(True)]
    ok=all(r['initial_ng']==r['final_ng'] and r['max_depth_error_ng']<=10 and r['max_debt_ng']<1 and r['max_momentum_residual']<=1e-10 and r['max_c']<=.5 for r in rows) and rows[1]['newly_wet']>0
    return dict(cases=rows,screen='PASS_BOUNDED' if ok else 'FAIL_BOUNDED')

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
