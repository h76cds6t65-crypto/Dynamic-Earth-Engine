"""Deterministic paired transport and MAP->HYD experiments, synthetic only."""
import json,copy,tempfile
from pathlib import Path
from src import m0_v17 as w,road_land as land,road_natural as hyd,road_logistics as trade
from src.m0 import digest
C=land.CYCLE

def run(build):
    with tempfile.TemporaryDirectory() as d:
        world=w.World(Path(d)/'w.db'); records=[]
        def op(op,actor='coordinator',**a):
            s=world.snapshot();r=world.execute(actor,w.command(str(s['version']),s['version'],op,**a),s['generation']);s=world.snapshot();n=s['natural'];v=s['civil']['villages'];ls=land.summary(s['land'],n['sea']);balances=dict(water_ng=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng'],solid_ng=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng'],material_g=sum(q['material_stock_g']+q['built_g'] for q in ls.values())-24,grain_g=sum(q['grain_g']-q['harvest_g']+q['consumed_g'] for q in v.values())+trade.cargo(s['trade'])-16,tokens=sum(s['trade']['tokens'].values())-40);assert not any(balances.values());records.append(dict(op=op,tick=s['tick'],state_hash=digest(s),balances=balances));return r
        if build:
            for k,p in [('A','r3c2'),('B','r3c3')]:op('build',land.ACTORS[k],project_id=k,village=k,plot=p,kind='road')
        op('step',to=C);op('offer','alice',contract_id='x',seller='A',buyer='B',grain_g=1,price=1,expiry=2*C);op('accept','bob',contract_id='x');op('dispatch','alice',contract_id='x')
        dispatch=world.snapshot()['trade']['contracts']['x'];start=world.snapshot()['natural'];a=copy.deepcopy(start);b=copy.deepcopy(start);hyd.step(a,C,2*C);hyd.step(b,C,2*C,paved=land.ROAD_CELLS);delta={k:b['water_ng'][k]-a['water_ng'][k] for k in a['water_ng']};op('step',to=2*C);at2=world.snapshot()['trade']['contracts']['x']['status'];op('step',to=3*C);s=world.verify();world.close();return dict(road=build,travel_ns=dispatch['due']-dispatch['depart'],status_at_cycle_2=at2,final=s['trade']['contracts']['x']['status'],paired_hydrology=dict(changed_cells=sum(x!=0 for x in delta.values()),water_l1_difference_ng=sum(abs(x) for x in delta.values()),max_abs_difference_ng=max(map(abs,delta.values())),unpaved_hash=digest(a),paved_hash=digest(b)),records=records)
if __name__=='__main__':print(json.dumps(dict(base=run(False),road=run(True)),indent=2))
