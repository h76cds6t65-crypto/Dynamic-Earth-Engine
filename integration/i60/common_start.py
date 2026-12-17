"""Rebuild three native I46 time-zero coastal inputs; no history splice or admission."""
import argparse, hashlib, importlib.util, json, sqlite3
from contextlib import closing
from pathlib import Path
from src import m1_coast_durable as d
from src.r02_epoch_ledger import pin, token

def need(ok, message):
    if not ok: raise ValueError(message)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def load_carbon(path):
    raw=path.read_bytes()
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='00dbd17a2109be5aff8c4a583e757c642056d50c','I46 source pin')
    spec=importlib.util.spec_from_file_location('src.m1_coast_solid_carbon',path)
    c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c

def build(c,f,path):
    need(not path.exists(),'fresh destination required')
    g=d.genesis(f);tags=[[a*(i%7+1)//100,0] for i,(a,b) in enumerate(c.carriers(g))]
    initial=c.initial(g,tags);model=c.SolidCarbonModel();l=c.SolidCarbonLedger(path,initial,model)
    try:
        h=token(l.genesis());s=initial
        for level in (5000,0):
            h=l.commit(h,'sea_level',dict(opening=pin(s),level_mm=level));s=l.verify(h)['state']
        need(h[:3]==(2,0,0) and s['physical']['tick']==0,'common clock')
        need(l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall(),'database integrity')
    finally:l.close()
    before=sha(path)
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        l=c.SolidCarbonLedger.__new__(c.SolidCarbonLedger);l.initial=initial;l.model=model;l.db=db
        need(l.verify(h)['state']==s,'read-only full replay')
    need(sha(path)==before,'database changed')
    x=s['physical']['coast'];d.verify(s['physical'],f)
    need(not any(v['rain_rem'] for v in x['cells']) and x['solid_out']==0,'genesis export/debt')
    return dict(factor=f,cells=len(x['cells']),tick_ns=x['tick'],head=h[-1],state_pin=pin(s),sha256=before,sea_cells=len(x['sea']),initial_solid_ng=x['initial'][1],carbon_ng=s['initial_carbon_ng'])

def run(carbon_path,old_dir,out):
    c=load_carbon(carbon_path);out.mkdir(exist_ok=False);results=[]
    for f in (1,2,4):
        row=build(c,f,out/f'f{f}.sqlite')
        if f in (1,2):
            old=old_dir/f'f{f}_carbon.sqlite';before=sha(old)
            pins={1:'8c8454a8d5c35bb25cb7d99ec09e2f3af885408256ef5f8848abc8a12d775002',2:'ae86e3f6060ed8e2a28a6a742f031ecec0fcbd13734af2d2c4db0f7e8d39de8a'}
            need(before==pins[f],'historical source pin')
            with closing(sqlite3.connect(old.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
                h,raw=db.execute('select hash,body from epoch_events where seq=2').fetchone();last=json.loads(db.execute('select body from epoch_events order by seq desc limit 1').fetchone()[0]);e=json.loads(raw)
            need(h==pin(e)==row['head'] and pin(e['state'])==row['state_pin'],'historical prefix mismatch')
            need(sha(old)==before,'historical database changed');row['old_snapshot_tick_ns']=last['tick'];row['historical_prefix_exact']=True
        results.append(row)
    return results

if __name__=='__main__':
    a=argparse.ArgumentParser();[a.add_argument(x,type=Path) for x in ('carbon_source','old_dir','output')];p=a.parse_args();print(json.dumps(run(p.carbon_source,p.old_dir,p.output),sort_keys=True,indent=2))
