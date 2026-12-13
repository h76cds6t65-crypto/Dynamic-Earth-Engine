"""Isolated lookup benchmark: schema19 journal layout, generated test rows, not actual world state."""
import json,sqlite3,statistics,time,tracemalloc
from src import module_ingress_candidate as m

def run():
    db=sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE journal19(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))')
        rows=[]; prefixes=[]
        for i in range(2048):
            p=m.PREFIX+m._hash(str(i))+':';prefixes.append(p)
            rows.append((i+1,'coordinator',p+m._hash('proof'+str(i)),'payload','receipt','chain'))
        rows.extend([(2049,'coordinator','legacy','x','y','z'),(2050,'alice',prefixes[0]+'control','x','y','z'),(2051,'coordinator',prefixes[0]+'second','x','y','z')])
        db.executemany('INSERT INTO journal19 VALUES(?,?,?,?,?,?)',rows)
        ps=prefixes[::31]+[m.PREFIX+m._hash('absent')+':'];queries=['SELECT key,payload,receipt FROM journal19 WHERE actor=? AND substr(key,1,?)=? ORDER BY key','SELECT key,payload,receipt FROM journal19 WHERE actor=? AND key>=? AND key<? ORDER BY key']
        def args(p,opt):return ('coordinator',p,p[:-1]+';') if opt else ('coordinator',len(p),p)
        def execute(opt):return tuple(tuple(db.execute(queries[opt],args(p,opt))) for p in ps)
        expected=tuple(tuple(sorted((k,pay,rec) for _,a,k,pay,rec,_ in rows if a=='coordinator' and k.startswith(p))) for p in ps)
        assert execute(0)==execute(1)==expected
        plans=[list(db.execute('EXPLAIN QUERY PLAN '+q,args(ps[0],i))) for i,q in enumerate(queries)]
        pairs=[]
        for i in range(5):
            row={}
            for opt in ([0,1] if i%2==0 else [1,0]):
                t=time.perf_counter_ns();got=execute(opt);row[str(opt)]=time.perf_counter_ns()-t;assert got==expected
            pairs.append(row)
        peaks=[]
        for opt in (0,1):
            tracemalloc.start();execute(opt);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        ratios=[x['1']/x['0'] for x in pairs];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
        return dict(rows=len(rows),queries=len(ps),plans=plans,pairs_ns=pairs,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0])
    finally:db.close()
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
