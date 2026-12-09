import json
from fractions import Fraction as F
from pathlib import Path
from src.dynamic_manning import run,common_depth,mean_abs
from src.uniform_flow_reference import mass_ng

def experiment():
    duration=F(1,4);uniform=[run(dx,F(1,512),duration,False) for dx in (F(1),F(1,2),F(1,4))]
    temporal=[run(F(1,2),F(1,k),duration) for k in (512,1024,2048,4096)]
    t=[float(mean_abs(common_depth(r,F(1,2)),common_depth(temporal[-1],F(1,2)))) for r in temporal[:-1]]
    spatial=[run(F(1),F(1,4096),duration),temporal[-1],run(F(1,4),F(1,4096),duration)]
    e=[float(mean_abs(common_depth(r),common_depth(spatial[-1]))) for r in spatial[:-1]]
    n=F('0.010047845002346532');q=[mass_ng(F('.34'),F(h),F('.0015'),n,1)/10**12 for h in ('.076','.107')]
    return dict(uniform=uniform,uniform_exact=all(r['initial_ng']==r['final_ng'] and r['in_ng']==r['out_ng'] for r in uniform),temporal=temporal,temporal_mae_m=t,temporal_screen=t[0]>t[1]>t[2] and t[2]<=.0001,spatial=spatial,spatial_mae_m=e,spatial_screen=e[0]>e[1],observation_range=dict(source='https://d-nb.info/1170766234/34',depth_m=[.076,.107],observed_L_s=[12,20],predicted_L_s=q,paired=False,status='RANGE_DIAGNOSTIC_ONLY'))

def render(r):
    dx=F(r['dx_m']);cap=dx*10**15
    vals=[tuple(float(F(v)/cap) for v in r[k]) for k in ('initial_ng','final_ng')];lo=min(map(min,vals));hi=max(map(max,vals));span=max(hi-lo,1e-9)
    def points(v):return ' '.join(f'{70+700*(i+.5)/len(v):.3f},{275-205*(z-lo)/span:.3f}' for i,z in enumerate(v))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="360" viewBox="0 0 840 360"><rect width="840" height="360" fill="white"/><g fill="#172b41" font-family="sans-serif"><text x="25" y="27" font-size="18">M0R34 synthetic candidate: 16 m channel depth profile</text><text x="25" y="48" font-size="12">Non-authoritative; fixed bed, prescribed ghost stages, duration {r["duration_s"]} s</text><path d="M70 70 V275 H770" fill="none" stroke="#444"/><text x="8" y="75" font-size="11">{hi:.6f} m</text><text x="8" y="275" font-size="11">{lo:.6f} m</text><text x="70" y="294" font-size="11">0 m</text><text x="750" y="294" font-size="11">16 m</text><polyline points="{points(vals[0])}" fill="none" stroke="#a76b33" stroke-width="2"/><polyline points="{points(vals[1])}" fill="none" stroke="#176f91" stroke-width="2"/><text x="70" y="322" font-size="13" fill="#a76b33">Initial</text><text x="160" y="322" font-size="13" fill="#176f91">Final</text><text x="270" y="322" font-size="13">Water ledger residual: {r["residual_ng"]} ng</text></g></svg>\n'
if __name__=='__main__':
    r=experiment();Path('evidence/M0R34-experiment.json').write_text(json.dumps(r,indent=2)+'\n');Path('evidence/M0R34-profile.svg').write_text(render(r['spatial'][-1]));print({k:v for k,v in r.items() if k not in ('uniform','temporal','spatial')})
