"""Reproduce with python -m tools.experiment_m0r76_political --out DIR."""
import argparse,json
from pathlib import Path
from copy import deepcopy
from src import m0_v19 as w
from src.m0 import digest,Rejected
from src.civil_geography_candidate import project as civil_project
from src.terrain_bundle_candidate import Builder
from src.political_geography_candidate import REV,project,assemble,Publisher,validate
T=125_000_000

def fixture(c):
    def rec(id,kind,actor,cells,level=None,start=0,end=None,source='s1'):
        return dict(id=id,kind=kind,actor=actor,cells=cells,level=level,start=start,end=end,known_at=0,source=source)
    a=['r2c2','r2c3','r3c2']; b=['r2c3','r3c3','r3c4']; allc=sorted(set(a+b))
    sources={s:dict(description='Synthetic fixture '+s,sha256=digest('Synthetic fixture '+s)) for s in ['s1','s2']}
    records=[rec('claim-a','claim','Polity-X',a),rec('claim-b','claim','Polity-Y',b),rec('claim-a-copy','claim','Polity-X',['r2c2'],source='s2'),rec('control-a','control','Polity-X',a,end=T),rec('control-b','control','Polity-Y',b),rec('control-new','control','Polity-Y',['r2c2','r3c2'],start=T),rec('admin-region','admin','Region-R',allc,'regional'),rec('admin-local','admin','District-D',a,'local'),rec('admin-other','admin','District-E',['r2c3'],'local'),rec('expired','claim','Polity-Z',['r9c9'],end=1)]
    # Last record is active at genesis; use a separate cell to test expiry.
    return dict(format=REV,binding={k:deepcopy(c[k]) for k in ('identity','source_hash','version','tick_ns','generation','geometry_hash')},sources=sources,records=records)

def reference(c,e,p):
    t=int(c['tick_ns']); active=[r for r in e['records'] if r['start']<=t and (r['end'] is None or t<r['end'])]; area=c['grid']['side_mm']**2
    for k in c['cells']:
        for kind in ('claim','control','admin'):
            matching=[r for r in active if r['kind']==kind and k in r['cells']]
            keys={kind if kind!='admin' else 'admin:'+r['level'] for r in matching}
            for key in keys:
                names={r['actor'] for r in matching if kind!='admin' or key=='admin:'+r['level']};assert p['cells'][k]['labels'][key]==sorted(names)
            assert (kind in p['cells'][k]['unknown_layers'])== (not matching)
        assert p['cells'][k]['mesh_face_ids']==c['cells'][k]['mesh_face_ids']
    for kind in ('claim','control','admin'):
        assert p['union_area_mm2'][kind]==len(set().union(*(set(r['cells']) for r in active if r['kind']==kind)))*area
    for key,actors in p['actor_area_mm2'].items():
        for actor,v in actors.items():
            assert v==sum(area for k,row in p['cells'].items() if actor in row['labels'].get(key,[]))

def run():
    s=w.genesis();i=w.identity('civil');h=digest(s);n,receipt=w.apply('coordinator',w.command('step76',0,'step',to=T),s);nh=digest(n)
    builder=Builder(s,i,h);pub=Publisher();views=[];summ=[];parent=None
    for st,sh in [(s,h),(n,nh)]:
        t,_=builder.build(st,sh);c=civil_project(st,i,sh);e=fixture(c);p=project(c,e,digest(e));reference(c,e,p);b=assemble(t,st,i,sh,e,digest(e));assert b['political']['content']==p;parent=pub.publish(b,parent);assert pub.read()[0]==parent and digest(pub.read()[1])==digest(b);assert validate(b)==parent
        counts={k:sum(k in q['competing'] for q in p['cells'].values()) for k in ('claim','control','admin:local','admin:regional')}
        summ.append(dict(version=st['version'],tick_ns=st['tick'],active=len(p['active']),inactive=len(p['inactive']),union_area_mm2=p['union_area_mm2'],actor_area_mm2=p['actor_area_mm2'],competing=counts,claim_control_differ=sum(q['claim_control_differ'] for q in p['cells'].values()),unknown={k:sum(k in q['unknown_layers'] for q in p['cells'].values()) for k in ('claim','control','admin')},edges=len(p['label_edges']),bundle_hash=parent,source_hash=sh,registry_hash=digest({k:q['registered_owner'] for k,q in c['cells'].items()})))
        views.append(dict(evidence=e,political=p,registry={k:q['registered_owner'] for k,q in c['cells'].items()}))
    assert digest(s)==h and digest(n)==nh;assert summ[0]['registry_hash']==summ[1]['registry_hash']
    return dict(scope='synthetic evidence projection, no political authority',views=summ,physics_receipt_hash=digest(receipt),authority_unchanged_by_projection=True,reference_exact=True),views

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);s,v=run()
    for name,obj in [('M0R76-political-summary.json',s),('M0R76-political-views.json',v)]: (a.out/name).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print(json.dumps(s,sort_keys=True))
if __name__=='__main__':main()
