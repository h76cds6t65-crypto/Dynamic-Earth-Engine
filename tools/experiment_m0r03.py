"""Local candidate evidence, exact comparison to archived schema19 and cycle."""
import copy, importlib.util, pathlib, tempfile, statistics, time, json, sys, sqlite3
from src import m0_v19 as r, road_villages as v, hyd_irrigation as h, road_natural as hyd, core_recovery_audit as audit
from src.m0 import digest, Rejected
from tools.experiment_m0r01 import commands
from tools.experiment_m0r02 import transfer
C=v.CYCLE
ROOT=pathlib.Path(__file__).resolve().parents[1]
def original(name):
    spec=importlib.util.spec_from_file_location('m0r03_original_'+name,ROOT/'historical/m0r03-parent'/f'{name}.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def fixture(stock,suspended=0,flood=False):
    s=r.genesis();n=s['natural'];n['solver_tick']=C
    if flood:hyd.change(n,C,5000)
    else:
        delta=stock-n['water_ng'][h.INTAKE]
        if delta>=0:n['rain_in_ng']+=delta
        else:n['sea_out_ng']-=delta
        n['water_ng'][h.INTAKE]=stock
        if suspended:
            n['bed_solid_ng'][h.INTAKE]-=suspended;n['suspended_ng'][h.INTAKE]=suspended;n['elevation_mm']=hyd.elevations(n,hyd.verified_geometry(n))
    hyd.verify(n,C);return s

def compare_cycle(stock,suspended=0,flood=False):
    s=fixture(stock,suspended,flood);old=copy.deepcopy(s);new=copy.deepcopy(s)
    rr=original('road_villages').cycle(old['civil'],old['natural'],C,old['trade'],old['land'])
    rn=v.cycle(new['civil'],new['natural'],C,new['trade'],new['land'],owned=True)
    assert old==new and rr==rn
    n=new['natural'];assert sum(n['water_ng'].values())==n['initial_ng']+n['rain_in_ng']+n['sea_in_ng']-n['sea_out_ng']-n['irrigation_out_ng']
    assert sum(x['irrigation_ng'] for x in new['civil']['villages'].values())==n['irrigation_out_ng']
    return dict(initial_stock_ng=s['natural']['water_ng'][h.INTAKE],suspended_ng=suspended,flooded=flood,used_ng=rn['water_sink_ng'],remaining_ng=n['water_ng'][h.INTAKE],state_hash=digest(new),receipt_hash=digest(rn))

def compare_world(root):
    root=pathlib.Path(root);old=original('m0_v19').World(root/'old.db');new=r.World(root/'new.db');rows=[]
    try:
        for actor,p,g in commands():
            a=old.execute(actor,p,g);b=new.execute(actor,p,g);assert a==b and audit.snapshot(old)==audit.snapshot(new)
            rows.append(dict(key=p['key'],receipt_hash=digest(b),state_hash=digest(new.snapshot())))
        assert old.checkpoint()==new.checkpoint();assert audit.snapshot(old)==audit.snapshot(new)
        expected=audit.snapshot(old)
    finally:old.close();new.close()
    with_replay=r.World(root/'old.db')
    try:assert audit.snapshot(with_replay)==expected
    finally:with_replay.close()
    return dict(events=rows,old_journal_replay=True,final_hashes={k:digest(x) for k,x in expected.items()})

def benchmark():
    n=fixture(20*v.WATER)['natural'];times=[[],[]];hashes=[]
    for i in range(5):
        for k in ([0,1] if i%2==0 else [1,0]):
            fn=(h.quote_reference,h.quote)[k];start=time.perf_counter_ns();out=[fn(n,C) for _ in range(10000)];times[k].append((time.perf_counter_ns()-start)/1e6);hashes.append(digest([vars(x) for x in out]))
    assert len(set(hashes))==1;med=[statistics.median(x) for x in times];return dict(repeats=10000,raw_ms=times,median_ms=med,reduction_pct=100*(1-med[1]/med[0]),output_hash=hashes[0])

def main():
    with tempfile.TemporaryDirectory() as root:
        rows=[compare_cycle(stock,sus,flood) for stock,sus,flood in [(0,0,False),(1,0,False),(v.WATER,0,False),(v.WATER,1,False),(v.WATER+1,1,False),(20*v.WATER,0,False),(0,0,True)]]
        print(json.dumps(dict(cycles=rows,world=compare_world(root),benchmark=benchmark(),python=sys.version,sqlite=sqlite3.sqlite_version,formal='NOT_RUN'),indent=2))
if __name__=='__main__':main()
