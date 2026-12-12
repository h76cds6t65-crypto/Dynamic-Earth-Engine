import hashlib,json,random,statistics,sys,time,tempfile,subprocess
from pathlib import Path
from dataclasses import asdict
from src.receipt_timeline_candidate import Record, pin, query, packed, validate
from src.natural_durable_candidate import World
from tools.experiment_m0r152_durable import setup
from tools.experiment_m0r147_compound import history
from src.m0 import Rejected
from src import map_snapshot_candidate as maps
PINS={'114-evolution':'b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf','147-compound':'83a4789c5da8ce4699529dc035de4808343dc0ba4f12a8ccf9d35b99df67c7f8','152-durable':'c2d895771aa3c0fa26989476f492057aab66674d6f127483ec68d4fdeae118e2','154-snapshot':'caafe24a61c7a5fb0ea011391eea9be3f5cee27c0367f80c339bedc4a61f78ea','154-map':'723b15129292d51d41f55da13981b5478ff7290244ba4ae1e339ed3715963d6b','155-estuary-raw':'0581ac6d4fb625590944963ece5d44066e7f096dfc7f9f5b1500215e40e8ef65','156-biomass-raw':'0539a7c09086431fa3b115962b2f9751f55cab38a5ed11b00f33ee26d24ecf7d'}
def load(k):
    raw=Path('evidence/M0R'+k+'.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[k];return json.loads(raw)
def record(*a, support=None, **kw):
    return Record(*a, support=packed(support).decode(), support_pin=pin(support), **kw)
def archive_rows():
    h=load('114-evolution');c=load('147-compound');alias=history();assert c['history']==json.loads(packed(alias));m=load('154-map');a=load('154-snapshot');e=load('155-estuary-raw');b=load('156-biomass-raw');out=[]; pointkeys={}
    for stream,s in h['streams'].items():
        domain=('M114',PINS['114-evolution'],stream,'native-ns')
        prev=None
        for f,fp in zip(s['frames'],s['hashes'],strict=True):
            assert pin(f)==fp;z=f['map'];v=z['version'];t=int(z['tick_ns']);pointkeys[stream,v]=(t,z['source_hash'],fp)
            support={k:z[k] for k in ('identity','grid','frame')}
            out.append(record(domain,f'p{v}','point',t,t,v,fp,support=support,source_state_pin=z['source_hash']))
            tr=f['transition']
            if tr is not None and stream=='natural':
                assert (tr['before_version'],tr['after_version'],tr['start_ns'],tr['end_ns'])==(v-1,v,prev,t)
                if tr['start_ns']==tr['end_ns']:out.append(record(domain,f'e{v}','event',t,t,v,pin(tr),support={**support,'role':'boundary-reconciliation'},source_state_pin=z['source_hash']))
                for i,n in enumerate(tr['native']):
                    assert prev<=n['start_ns']<n['end_ns']<=t
                    out.append(record(domain,f'i{v}/{i}','interval',n['start_ns'],n['end_ns'],v,pin(n),support={**support,'role':'native-transect-mean','source':alias['native_peaks']['source']},source_state_pin=z['source_hash']))
            prev=t
    assert len(pointkeys)==26
    assert len(m['rows'])==78
    for r in m['rows']:
        _,sp,fp=pointkeys[r['stream'],r['version']];assert (r['source_state_pin'],r['frame_pin'])==(sp,fp)
    for r in alias['exposure']['points']:
        assert (r['tick_ns'],r['state_sha256'])==pointkeys['natural',r['version']][:2]
    for r in alias['facility_frames']:
        z=r['binding'];assert (int(z['tick_ns']),z['source_hash'],r['frame_sha256'])==pointkeys['civil',z['version']]
    exp=alias['exposure']['interval_report'];assert alias['joint_ns'] is None
    for cell,r in sorted(exp['cells'].items()):
        assert r['ns']['missing']==exp['end_ns']-exp['start_ns']
        out.append(record(('M120',alias['pins']['M0R120-exposure'],cell,'native-ns'),'missing-depth','interval',exp['start_ns'],exp['end_ns'],0,pin(r),'MISSING',support={'binding':exp['binding'],'cell':cell,'role':'missing-depth-interval'}))
    for r in a['views']:
        domain=(r['source'],r['artifact'],str(r['case']),'native-ns')
        out.append(record(domain,'w'+str(r['window']),'interval',r['start_ns'],r['end_ns'],r['version'],r['receipt_pin'],'KNOWN' if r['status']=='NATIVE_ONLY' else 'QUARANTINED',support=r['support'],source_state_pin=r['state_pin']))
        out.append(record(domain,'p'+str(r['window']),'point',r['end_ns'],r['end_ns'],r['version'],r['state_pin'],'KNOWN' if r['status']=='NATIVE_ONLY' else 'QUARANTINED',support=r['support'],source_state_pin=r['state_pin']))
    for i,r in enumerate(e['records']):
        z=r['result'];p=r['prior_receipt'];assert p['end_ns']==z['start_ns']
        out.append(record(('M155',PINS['155-estuary-raw'],str(i),'native-ns'),'route','interval',p['start_ns'],p['end_ns'],0,pin(p),support={'role':'river-route','declared_context':z['context']}))
        out.append(record(('M155',PINS['155-estuary-raw'],str(i),'native-ns'),'export','interval',z['start_ns'],z['end_ns'],1,pin(z),support={'role':'river-mouth-exchange','declared_context':z['context']}))
    for i,r in enumerate(b):
        f=r['forcing'];z=r['result'];assert f['start']<f['end']
        assert (z['state']['world'],z['state']['support'],z['state']['tick'],z['state']['version'])==(f['world'],f['support'],f['end'],f['version']+1)
        out.append(record(('M156',PINS['156-biomass-raw'],str(i),'native-ns'),'growth','interval',f['start'],f['end'],f['version']+1,pin(z),support={'world':f['world'],'support':f['support']},source_state_pin=pin(z['state'])))
    return tuple(out)
def durable():
    archive=load('152-durable');out=[];results=[]
    for case in archive['cases']:
        seed=case['seed'];reg,g,rows=setup(seed);domain=('M152',PINS['152-durable'],str(seed),'native-ns');assert rows[-1][2].pin==case['final_pin']
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'interrupted.db';control=World(Path(d)/'control.db',reg,g);w=World(path,reg,g);w.close();prior=g;exits=[];old=None
            for i,(cmd,receipt,state) in enumerate(rows):
                assert control.execute(cmd)==receipt
                if i<2:
                    mode=('before','after')[i];p=subprocess.run([sys.executable,'-m','tools.experiment_m0r152_durable','child',str(path),str(seed),str(i),mode],capture_output=True,timeout=15);assert p.returncode==81+i,p.stderr;exits.append(p.returncode)
                w=World(path,reg,g);assert w.verify()==(state if i==1 else prior);assert w.execute(cmd)==receipt;assert w.execute(cmd)==receipt;assert w.verify()==state;w.close()
                out.append(record(domain,cmd['id'],'commit',cmd['start'],cmd['end'],state.version,pin(json.loads(receipt)),support={'world':state.world,'registry_pin':state.registry_pin},source_state_pin=state.pin,predecessor=old,before_pin=prior.pin,after_pin=state.pin));prior=state;old=cmd['id']
            w=World(path,reg,g);assert w.verify()==control.verify();assert list(w.db.execute('SELECT * FROM journal ORDER BY version'))==list(control.db.execute('SELECT * FROM journal ORDER BY version'));assert list(w.db.execute('SELECT * FROM outbox ORDER BY version'))==list(control.db.execute('SELECT * FROM outbox ORDER BY version'));w.close();control.close();results.append(dict(seed=seed,exits=exits,final_pin=prior.pin,commits=len(rows)))
    return tuple(out),results

def oracle(rows,requests):
    # independent membership enumeration, explicit point versus finite interval and sort key
    result=[]
    for stream,t in requests:
        a=[]
        for r in rows:
            if r.stream!=stream:continue
            if r.kind=='point' or r.kind=='event': active=t==r.end
            else:active=0<=t-r.start<r.end-r.start
            if active:a.append(r)
        a.sort(key=lambda r:(r.start,r.end,r.version,r.kind,r.key));result.append(tuple(a) if a else None)
    return tuple(result)
def requests(rows):
    rng=random.Random(157);a=[]
    for r in rng.sample(list(rows),400):a.extend([(r.stream,r.start),(r.stream,r.end)])
    a.extend([(('unknown','0'*64,str(i),'native-ns'),0) for i in range(200)]);rng.shuffle(a);return a

def camera_check(rows):
    h=load('114-evolution');p=maps.load('125',Path('evidence/M0R125-subsurface.json').read_bytes());before=packed([h,p]);results=[]
    for stream,s in sorted(h['streams'].items()):
        for f in s['frames']:
            z=f['map'];v=z['version'];t=int(z['tick_ns']);domain=('M114',PINS['114-evolution'],stream,'native-ns');q=[(domain,t)];expected=query(rows,q,indexed=True);prep=maps.prepare(h,p,stream,v,2);svgs=[]
            for cam in [(0,0,10,10),(2,3,4,5),(0,0,10,10)]:
                view=maps.viewport(prep,cam);assert view['binding']['source_hash']==z['source_hash'] and view['frame_pin']==pin(f)
                assert query(rows,q,indexed=True)==expected;svgs.append(hashlib.sha256(maps.svg(view).encode()).hexdigest())
            assert svgs[0]==svgs[2]!=svgs[1];results.append({'stream':stream,'version':v,'tick':t,'view_pins':svgs})
    assert packed([h,p])==before
    return results
def science():
    raw=archive_rows();d,cases=durable();rows=raw+d;qs=requests(rows);before=packed([asdict(r) for r in rows]);expected=oracle(rows,qs);assert query(rows,qs)==expected==query(reversed(rows),qs,indexed=True);assert packed([asdict(r) for r in rows])==before
    return dict(records=[asdict(r) for r in rows],queries=len(qs),unknown=sum(r is None for r in expected),matched=sum(len(r or ()) for r in expected),durable=cases,streams=len({r.stream for r in rows}),counts={k:sum(r.kind==k for r in rows) for k in ('point','event','interval','commit')},status={k:sum(r.status==k for r in rows) for k in ('KNOWN','MISSING','QUARANTINED')},camera_checks=camera_check(rows),physical_bindings=0,scope='source-isolated time query; commit dependency not physical causation')
def cost():
    rows=archive_rows();qs=requests(rows);expected=oracle(rows,qs);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();v=query(rows,qs,indexed=mode);p[str(mode)]=time.perf_counter_ns()-t;assert v==expected
        pairs.append(p)
    ratios=[r['True']/r['False'] for r in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4,queries=len(qs),rows=len(rows))
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
