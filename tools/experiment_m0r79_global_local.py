import argparse,json,math,hashlib
from pathlib import Path
from src import m0_v19 as w
from src.m0 import digest
from src.terrain_bundle_candidate import Builder
from src.civil_geography_candidate import project as civil
from src.political_geography_candidate import assemble as local_assemble, REV as POL
from tools.experiment_m0r76_political import fixture
from src import globe_local_candidate as x,globe_hierarchy_candidate as h
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'evidence/m0r77_raw/sources/lsmask_10min_c.bin'
T=125_000_000

def worlds():
    for profile,f in [('civil',x.frame('civil-dateline',.00001,179.99999)),('natural',x.frame('natural-polar',89.9999,20))]:
        s=w.genesis(profile);i=w.identity(profile);n,receipt=w.apply('coordinator',w.command('step79',0,'step',profile=profile,to=T),s);yield f,i,s,n,receipt

def local(builder,s,i):
    d=digest(s);t,_=builder.build(s,d);c=civil(s,i,d)
    e=fixture(c) if i['profile']=='civil' else dict(format=POL,binding={k:c[k] for k in ('identity','source_hash','version','tick_ns','generation','geometry_hash')},sources={},records=[])
    return local_assemble(t,s,i,d,e,digest(e))

def run(raw):
    ws=list(worlds());original=[(digest(s),digest(n)) for f,i,s,n,r in ws];bs=[Builder(s,i,digest(s)) for f,i,s,n,r in ws];pub=x.Publisher(raw);old=None;out=[];details=[]
    for step in (0,1):
        states=[s if step==0 else n for f,i,s,n,r in ws];entries=[(f,local(b,s,i)) for (f,i,_,_,_),b,s in zip(ws,bs,states)];c=x.assemble(raw,entries,str(step*T));old=pub.publish(c,old);assert x.validate(raw,c)==old;assert pub.read()[0]==old
        stats=[];ids=[]
        for key,patch in sorted(c['patches'].items()):
            q=patch['projection'];f=q['frame'];maxerr=0.;maxdist=0.;vs=q['vertices'];base=vs[0]
            for v in vs:
                maxerr=max(maxerr,math.dist(x.inverse(f,v['ecef_m']),v['enu_m']));maxdist=max(maxdist,abs(math.dist(v['ecef_m'],base['ecef_m'])-math.dist(v['enu_m'],base['enu_m'])))
                r,col=divmod(v['child'],180);assert -90+2*r<=v['lat_deg']<=-88+2*r and -180+2*col<=v['lon_deg']<=-178+2*col;assert v['child'] in h.children(v['parent'])
            assert maxerr<=1e-7 and maxdist<=1e-7
            assert sorted(j for v in q['cells'].values() for j in v['face_ids'])==list(range(400));assert len(q['cells'])==100 and len(vs)==221
            ids.extend(v['id'] for v in q['cells'].values());stats.append(dict(patch=key,profile=q['identity']['profile'],version=q['binding']['version'],vertices=len(vs),cells=len(q['cells']),faces=400,children=sorted({v['child'] for v in vs}),parents=sorted({v['parent'] for v in vs}),max_roundtrip_error_m=maxerr,max_pair_distance_error_m=maxdist,villages=len(q['villages']),road_links=len(q['road_links']),source_hash=q['binding']['source_hash'],frame_hash=q['frame_hash']))
        assert len(set(ids))==200
        for patch in (None,'civil-dateline','natural-polar',None):
            v=pub.view(patch);assert v['catalog_hash']==old and v['tick_ns']==str(step*T)
        av=h.audit(*h.shell(c['selected_parents']));co=h.audit(*h.shell([]));out.append(dict(tick_ns=c['tick_ns'],catalog_hash=old,patches=stats,selected_parents=c['selected_parents'],global_faces=co['faces'],refined_faces=av['faces'],open_edges=av['open_edges'],id_hash=digest(sorted(ids))))
        details.append(dict(tick_ns=c['tick_ns'],patches={k:v['projection'] for k,v in c['patches'].items()},static=c['static'],sampled_child_area_m2=c['sampled_child_area_m2'],selected_parent_area_m2=c['selected_parent_area_m2']))
    assert out[0]['id_hash']==out[1]['id_hash'];assert original==[(digest(s),digest(n)) for f,i,s,n,r in ws];assert hashlib.sha256(raw).hexdigest()==x.SOURCE_SHA
    return dict(scope='nominal sphere with synthetic diagnostic placements; not real terrain or shared physics',views=out,receipt_hashes=[digest(r) for f,i,s,n,r in ws],source_unchanged=True,authority_unchanged=True,stable_ids=True),details

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);s,v=run(SOURCE.read_bytes());
    for name,data in [('summary.json',s),('views.json',v)]: (a.out/name).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    print(json.dumps(s,sort_keys=True))
if __name__=='__main__':main()
