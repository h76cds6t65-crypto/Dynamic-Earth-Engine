import argparse,hashlib,json,math,random,time,statistics,platform
from pathlib import Path
import numpy as np
from src import globe_land_candidate as g
from src import globe_hierarchy_candidate as h
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'evidence/m0r77_raw/sources/lsmask_10min_c.bin'
SHA='b4905990479daaa9ba10f69b101ebb6ccb9580ab470a7ca836a49acac7727d93'

def dump(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--cost',type=Path);args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
 raw=SOURCE.read_bytes(); a=g.decode(raw,SHA);area,fr=g.aggregate(a,2);fine,coarse=h.hierarchy(area,fr);total=4*math.pi*g.RADIUS_M**2
 # independent parent sums over explicit child ids, not reshape.
 residual=max(float(np.max(abs(coarse.reshape(-1,3)[p]-fine.reshape(-1,3)[list(h.children(p))].sum(axis=0)))) for p in range(648))/total
 assert residual<=1e-12
 assert np.max(abs(coarse.sum(axis=(0,1))-fine.sum(axis=(0,1))))/total<=1e-12
 # independently compute parent categories directly from native 10-minute raster.
 w=g.weights(); direct=np.stack([((a==k)*w[:,None]).reshape(18,60,36,60).sum(axis=(1,3)) for k in range(3)],axis=-1)
 direct_res=float(np.max(abs(direct-coarse)))/total;assert direct_res<=1e-12
 dump(out/'parent_areas.json',{'source_sha256':SHA,'category_area_m2':coarse.reshape(-1,3).tolist(),'child_ids':[list(h.children(p)) for p in range(648)]})
 scenarios={'coarse':[],'one_equator':[9*36+18],'adjacent_equator':[9*36+18,9*36+19],'dateline':[9*36,9*36+35],'polar':[0,35,612,647],'dispersed':list(range(0,648,17)),'regional_3x3':[r*36+c for r in range(8,11) for c in range(17,20)],'all_fine':list(range(648))}
 results={}
 for name,sel in scenarios.items():
  v,f,o,l=h.shell(sel,True); audit=h.audit(v,f,o); chosen=set(sel)
  for p in range(648):
   assert set(l[o==p])==(set(h.children(p)) if p in chosen else {-p-1})
  # fine face count by original cell must match the old mesh, including poles.
  expected=np.bincount(g.mesh(2)[2],minlength=16200);actual=np.bincount(l[l>=0],minlength=16200)
  assert np.array_equal(actual,expected*np.array([h.parent(*divmod(i,180)) in chosen for i in range(16200)]))
  audit.update(refined_parents=len(sel),active_regions=648+24*len(sel),fine_faces=int(np.count_nonzero(l>=0)))
  results[name]=audit
  if name=='regional_3x3':
   # one group/material for each coarse parent or fine child; index labels shifted by 648
   fractions=np.concatenate([coarse.reshape(-1,3)/coarse.reshape(-1,3).sum(axis=1)[:,None],fr.reshape(-1,3)])
   labels=np.where(l<0,-l-1,l+648)
   g.write_obj(out/'mixed.obj',v,f,labels,fractions)
   # verify serialized topology/face groups and palette mapping, all faces
   group=None;rows=[];groups=[];colors=[];material=None
   for line in (out/'mixed.obj').read_text().splitlines():
    if line.startswith('g cell_'):group=int(line[7:])
    elif line.startswith('usemtl '):material=line[7:]
    elif line.startswith('f '):rows.append([int(x)-1 for x in line.split()[1:]]);groups.append(group);colors.append(material)
   assert np.array_equal(rows,f) and np.array_equal(groups,labels)
   assert colors==['m_%02x%02x%02x'%tuple(c) for c in np.rint(fractions[labels]@g.PALETTE).astype(int)]
 rng=random.Random(78);queries=[(0,89,0,179),(44,46,178,2),(0,0,0,179),(89,89,0,179),(40,44,85,89)]
 for _ in range(100):
  r,s=sorted(rng.sample(range(90),2));c,d=rng.sample(range(180),2);queries.append((r,s,c,d))
 assert all(h.rectangle(*q)==h.scan(*q) for q in queries)
 summary=dict(source_sha256=SHA,parent_count=648,child_count=16200,children_per_parent=25,area_relative_residual=residual,direct_native_parent_relative_residual=direct_res,category_relative_residual=float(np.max(abs(coarse.sum(axis=(0,1))-fine.sum(axis=(0,1)))))/total,scenarios=results,queries=len(queries),query_matches=len(queries),source_unchanged=hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA,scope='offline display only; no DEM, physical AMR, renderer or automatic camera policy')
 dump(out/'summary.json',summary)
 if args.cost:
  def time_it(fn):
   fn();times=[]
   for _ in range(5):
    t=time.perf_counter_ns();fn();times.append(time.perf_counter_ns()-t)
   return {'samples_ns':times,'median_ns':statistics.median(times)}
  cost={'environment':platform.platform(),'python':platform.python_version(),'numpy':np.__version__,'scope':'local warmed CPU; no GPU or end-to-end FPS','query_25_cells_index':time_it(lambda:h.rectangle(40,44,85,89)),'query_25_cells_scan':time_it(lambda:h.scan(40,44,85,89)),'query_global_index':time_it(lambda:h.rectangle(0,89,0,179)),'query_global_scan':time_it(lambda:h.scan(0,89,0,179)),'emit_coarse':time_it(lambda:h.shell([])),'emit_regional':time_it(lambda:h.shell(scenarios['regional_3x3'])),'emit_all':time_it(lambda:h.shell(range(648)))}
  dump(args.cost,cost)
 print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
