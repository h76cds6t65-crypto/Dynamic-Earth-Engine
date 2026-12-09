"""Synthetic deep time / frame reference; raw paired route microbenchmark."""
import json, sqlite3, tempfile, time, statistics
from pathlib import Path
from contextlib import closing
from fractions import Fraction as F
from src.deep_frame_reference import *
BASE=10**9*JULIAN_YEAR_NS
R=((F(3,5),-F(4,5),0),(F(4,5),F(3,5),0),(0,0,1))
S=Stamp(EPOCH,BASE)

def graph():
    return Snapshot(S,{'cosmic':Frame(None),'galaxy':Frame('cosmic',(10**25,0,0)),
      'system':Frame('galaxy',(10**15,0,0),(1000,0,0)),
      'body':Frame('system',(10**11,0,0),(0,100,0),R,(0,0,F(1,1000))),
      'room':Frame('body',(6371000,0,0),(0,1,0),R,(0,0,F(1,100))),
      'sibling':Frame('body',(6371000,3,0),(1,0,0))})

def clock_trial(path):
    rows=[(BASE+1_000_000,3),(0,0),(BASE,2),(MAX_NS,9),(BASE,1),(BASE-1_000_000,4)]
    with closing(sqlite3.connect(path)) as db:
        db.execute('CREATE TABLE events(epoch TEXT NOT NULL CHECK(epoch=\'synthetic-v1\'), tick TEXT COLLATE BINARY NOT NULL CHECK(typeof(tick)=\'text\' AND length(tick)=31 AND tick NOT GLOB \'*[^0-9]*\' AND tick<=\'1000000000000000000000000000000\'), seq INTEGER NOT NULL, PRIMARY KEY(epoch,tick,seq)) STRICT')
        db.executemany('INSERT INTO events VALUES(?,?,?)',[(*Stamp(EPOCH,n).encode(),i) for n,i in rows]);db.commit()
    db=sqlite3.connect(path)
    try: result=[(Stamp.decode(e,t).ns,i) for e,t,i in db.execute('SELECT epoch,tick,seq FROM events ORDER BY epoch,tick,seq')]
    finally: db.close()
    assert result==sorted(rows)
    return result

def experiment():
    with tempfile.TemporaryDirectory() as td: rows=clock_trial(Path(td)/'time.db')
    g=graph();p=(F(1,100),F(2,100),F(-3,100));v=(1,2,3)
    comparisons=0
    frames=('cosmic','galaxy','system','body','room','sibling')
    for a in frames:
        for b in frames:
            q=g.transform(a,b,p,v,S);assert q==g.transform(a,b,p,v,S,cached=False)
            assert g.transform(b,a,*q,S)==(p,v);comparisons+=1
    origin=g.transform('room','cosmic',(0,0,0),Z,S)[0]
    moved=g.transform('room','cosmic',(F(1,100),0,0),Z,S)[0]
    delta=sub(moved,origin);assert sum(x*x for x in delta)==F(1,10000)
    routes=[(a,b) for a in frames for b in frames];raw=[]
    def run(cached):
        start=time.perf_counter_ns();out=[g.route(*routes[i%len(routes)],cached=cached) for i in range(10000)];return (time.perf_counter_ns()-start)/1e6,out
    for i in range(5):
        a,b=(run(False),run(True)) if i%2==0 else tuple(reversed((run(True),run(False))))
        assert a[1]==b[1];raw.append({'uncached_ms':a[0],'cached_ms':b[0]})
    return {'baseline_ns':str(BASE),'ordered_events':[(str(t),s) for t,s in rows],'frame_pairs':comparisons,'cm_delta_m':[str(x) for x in delta],'cm_squared_m2':str(sum(x*x for x in delta)), 'route_benchmark':raw,'median_ms':{k:statistics.median(x[k] for x in raw) for k in raw[0]},'scope':'synthetic exact snapshot, not active solver; route-only benchmark'}
if __name__=='__main__': print(json.dumps(experiment(),indent=2))
