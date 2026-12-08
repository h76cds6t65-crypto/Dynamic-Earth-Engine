"""Reproducible analytical two-cell and full-grid synthetic comparisons."""
import json, math, tempfile, pathlib
from src import surface as s
from src.m0_v7 import World, command

def run():
    m=s.MASS_PER_MM; pairs=[]
    for dt in (s.NS,s.NS//2,s.NS//4):
        w={'a':100*m,'b':0}
        for _ in range(4*s.NS//dt):w=s.relax({'a':0,'b':0},w,[('a','b')],(),dt)[0]
        d=(w['a']-w['b'])/m; pairs.append({'dt_s':dt/s.NS,'a_kg':w['a']/m,'b_kg':w['b']/m,'head_difference_kg':d,'analytic_difference_kg':100*math.exp(-1),'abs_error_kg':abs(d-100*math.exp(-1)),'balance_error_ng':sum(w.values())-100*m})
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'w.db')
        try:
            for i,h in enumerate((1000,2000,0,-2000,5000,0)):
                st=w.snapshot(); w.execute('coordinator',command('sea'+str(i),st['version'],'sea_level',level_mm=h),1)
                st=w.snapshot(); r=w.execute('coordinator',command('step'+str(i),st['version'],'step',to=st['tick']+s.NS),1)['effects'][0]
                st=w.verify()['natural']; rows.append({'level_mm':h,'sea_cells':len(st['sea']),'basin_kg':st['water_ng']['r2c2']/m,'step_receipt':r,'water_ng':st['water_ng'],'sea':st['sea'],'balance_error_ng':sum(st['water_ng'].values())-st['initial_ng']-st['rain_in_ng']-st['sea_in_ng']+st['runoff_out_ng']+st['sea_out_ng']})
        finally:w.close()
    return {'two_cell':pairs,'grid':rows}
if __name__=='__main__': print(json.dumps(run(),indent=2))
