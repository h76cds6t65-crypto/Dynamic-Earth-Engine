"""M0R83 preregistered exact storage and mass exchange diagnostic."""
import json,sys,time,statistics
from pathlib import Path
from fractions import Fraction as F
from src.g1_storage_candidate import Cell,invert,edge_depth,exchange
from src.terrain_water_candidate import clip

GEOMS=[('flat',(0,0,0,0),0),('ramp',(0,1,1,0),F(1,2)),('peak',(0,0,0,0),1),('pit',(1,1,1,1),0),('saddle',(0,2,0,2),1),('repeated',(0,0,1,1),0)]
def encode(x):
 if isinstance(x,F):return str(x)
 if isinstance(x,tuple):return [encode(v) for v in x]
 if isinstance(x,list):return [encode(v) for v in x]
 if isinstance(x,dict):return {str(k):encode(v) for k,v in x.items()}
 return x

def main(out,cost=False):
 out.mkdir(parents=True,exist_ok=True); rows=[]; workload=[]
 for name,z,c in GEOMS:
  cell=Cell(z,c);pts=tuple((F(x),F(y),F(h)) for (x,y),h in zip([(0,1),(1,1),(1,0),(0,0)],z));mid=(F(1,2),F(1,2),F(c))
  for h in sorted(set([min(cell.bed),min(cell.bed)+F(1,10**6),*cell.bed,F(1,4),F(1,2),F(3),F(4)])):
   v=sum(clip((pts[(i+1)%4],pts[i],mid),h)[2] for i in range(4));assert v==cell.storage(h)
   result=[]
   for mode in (False,True):
    lo,hi,n=invert(cell,v,shortcut=mode); assert lo<=h<=hi and hi-lo<=F(1,10**9) and 0<=v-cell.storage(lo)<=v/F(10**9) and cell.storage(hi)>=v
    result.append({'lo':lo,'hi':hi,'iterations':n,'deficit':v-cell.storage(lo),'relative_deficit':(v-cell.storage(lo))/v if v else F(0)})
   rows.append({'geometry':name,'stage':h,'volume':v,'baseline':result[0],'shortcut':result[1]});workload.append((cell,v))
 a,b,c=(0,0),(0,1),(1,0);flat=Cell((0,0,0,0),0);cells={k:flat for k in (a,b,c)};v={a:F(1),b:F(0),c:F(0)};cases=[]
 def run(name,cs,stock,links,dt):
  before=stock.copy();new,t,scale=exchange(cs,stock,links,dt);assert stock==before and sum(new.values())==sum(stock.values()) and min(new.values())>=0
  cases.append(dict(name=name,before=stock,after=new,links=links,dt=dt,transfers=t,scales=scale,residual=sum(new.values())-sum(stock.values())));return new
 n=run('rest',cells,v,[(a,b,0),(a,c,0)],1);assert n==v
 n=run('multi_outflow_cap_wetting',cells,v,[(a,b,2),(a,c,2)],1);assert n=={a:0,b:F(1,2),c:F(1,2)}
 n=run('reverse_retreat',cells,n,[(a,b,-1),(a,c,-1)],1);assert n==v
 n=run('dry_donor',cells,v,[(a,b,-1)],1);assert n==v
 # shared sill is 1m above the trough, both cells partially wet below it
 sill={a:Cell((0,1,1,0),0),b:Cell((1,0,0,1),0)};stock={a:sill[a].storage(F(1,2)),b:F(0)}
 assert run('closed_sill',sill,stock,[(a,b,1)],1)==stock
 # independently known edge profile, donor fully wet, volume transfer exactly 3/8 m3
 ramp={a:Cell((0,0,1,1),F(1,2)),b:Cell((0,0,1,1),F(1,2))};stock={a:ramp[a].storage(2),b:F(0)}
 n=run('ramp_edge_wetting',ramp,stock,[(a,b,F(1,2))],F(1,2));assert n[b]==F(3,8)
 # Repeated exact transfers on flat bed, with explicit reversing speeds.
 n=v
 for i in range(20):n=run('cycle_'+str(i),cells,n,[(a,b,F(1,4) if i%2==0 else -F(1,4))],F(1,2))
 summary={'screen':'PASS_BOUNDED_MASS_ONLY_NOT_ACTIVATED','geometry_cases':len(GEOMS),'inversions':len(rows),'baseline_iterations':sum(r['baseline']['iterations'] for r in rows),'shortcut_iterations':sum(r['shortcut']['iterations'] for r in rows),'exact_shortcuts_positive':sum(r['volume']>0 and r['shortcut']['iterations']==0 for r in rows),'max_relative_deficit':float(max(r[m]['relative_deficit'] for r in rows for m in ('baseline','shortcut'))),'max_stage_width_m':float(max(r[m]['hi']-r[m]['lo'] for r in rows for m in ('baseline','shortcut'))),'exchange_steps':len(cases),'limited_steps':sum(any(s<1 for s in r['scales'].values()) for r in cases),'mass_residual_m3':'0','min_volume_m3':'0','momentum_energy':'NOT_MODELED','w04':'OPEN'}
 for filename,data in [('inversions.json',rows),('exchange.json',cases),('summary.json',summary)]: (out/filename).write_text(json.dumps(encode(data),indent=2,sort_keys=True)+'\n')
 if cost:
  samples={str(m):[] for m in (False,True)}
  for m in (False,True):
   for c,v in workload:invert(c,v,shortcut=m)
  for _ in range(5):
   for m in (False,True):
    t=time.perf_counter_ns()
    for c,v in workload:invert(c,v,shortcut=m)
    samples[str(m)].append(time.perf_counter_ns()-t)
  (out/'cost.json').write_text(json.dumps({'samples_ns':samples,'median_ns':{m:statistics.median(v) for m,v in samples.items()},'scope':'same tolerance, full wet analytic shortcut vs generic bisection; shared geometry code; no formal performance'},indent=2)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),'--cost' in sys.argv)
