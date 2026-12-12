import json,random,sys,subprocess,tempfile,sqlite3,time,statistics,tracemalloc
from pathlib import Path
from src.m0 import Rejected
from src.natural_durable_candidate import World
from src.scheduler_receipt_candidate import initial,step
from tools.experiment_m0r119_exchange import fixture,oracle
from tools.experiment_m0r148_scheduler import command

def setup(seed,n=3):
    reg,b,p,w,v,t,e=fixture(random.Random(seed));s=initial(reg,w,v,t,b,tuple(t+i for i in range(1,n+1)));g=s;rows=[]
    for i in range(n):
        q=[dict(x,id=str(i)+'/'+x['id'],version=s.version,start=s.tick,end=s.tick+1,amount=1) for x in p]
        # canonical units avoid exhaustion across longer fixtures
        q=[dict(x,unit=reg.index[x['source']].unit) for x in q]
        c=command(s,str(i),s.tick+1,q);expected=oracle((reg,dict(s.stocks),q,w,s.version,s.tick,s.tick+1));s,r=step(reg,s,c);assert json.loads(r)['receipt']==expected
        rows.append((c,r,s))
    return reg,g,rows

def science():
    results=[]
    for seed in range(152,156):
        reg,g,rows=setup(seed)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'world.db';w=World(path,reg,g);w.close();codes=[]
            control=World(Path(tmp)/'control.db',reg,g)
            for c,r,s in rows:assert control.execute(c,indexed=False)==r;assert control.verify()==s;control.checkpoint()
            for i,(c,r,s) in enumerate(rows):
                if i<2:
                    mode=('before','after')[i];p=subprocess.run([sys.executable,'-m','tools.experiment_m0r152_durable','child',str(path),str(seed),str(i),mode],capture_output=True,timeout=15);codes.append(p.returncode);assert p.returncode==81+i,p.stderr
                w=World(path,reg,g);assert w.verify()==(g if i==0 else s if i==1 else rows[i-1][2]);assert w.execute(c)==r;assert w.verify()==s;w.checkpoint();w.close()
            w=World(path,reg,g)
            for c,r,s in rows:assert w.execute(c)==r==w.execute(c,indexed=False)
            try:w.execute(dict(rows[0][0],end=0));raise AssertionError('conflict')
            except Rejected:pass
            assert w.verify()==rows[-1][2]==control.verify()
            for table in ('head','journal','outbox','checkpoint'):
                assert sorted(w.db.execute('SELECT * FROM '+table))==sorted(control.db.execute('SELECT * FROM '+table))
            control.close();w.close();bad=[]
            for table,col in [('head','pin'),('journal','receipt'),('outbox','receipt'),('checkpoint','pin')]:
                copy=Path(tmp)/(table+'.db');copy.write_bytes(path.read_bytes());db=sqlite3.connect(copy);db.execute(f"UPDATE {table} SET {col}='bad'");db.commit();db.close()
                try:World(copy,reg,g);raise AssertionError('corruption')
                except Rejected:bad.append(table)
            results.append(dict(seed=seed,exit_codes=codes,windows=3,retries=3,corrupt_rejected=bad,final_pin=rows[-1][2].pin))
    return dict(cases=results)

def cost():
    reg,g,rows=setup(152,40);pairs=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'cost.db';w=World(p,reg,g)
        for c,r,s in rows:assert w.execute(c)==r
        for i in range(5):
            a={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for c,r,s in rows:assert w.execute(c,indexed=mode)==r
                a[str(mode)]=time.perf_counter_ns()-t
            pairs.append(a)
        peaks={}
        for mode in (False,True):
            tracemalloc.start();assert w.execute(rows[-1][0],indexed=mode)==rows[-1][1];peaks[str(mode)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
        assert w.verify()==rows[-1][2];w.close();size=p.stat().st_size
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),db_bytes=size,python_peak_bytes=peaks,adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':
    if 'child' in sys.argv:
        _,_,path,seed,i,mode=sys.argv;reg,g,rows=setup(int(seed));World(path,reg,g).execute(rows[int(i)][0],crash=mode)
    else:print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
