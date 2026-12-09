"""Persisted console scenario and equal-output map microbenchmark."""
import io,json,tempfile,time,statistics,platform,sqlite3
from pathlib import Path
from src import local_play as lp, m0_v19 as rt, delegation as d
from src.m0 import digest
from tools.play_local import Console
C=d.CYCLE

def main():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'world.db';w=rt.World(path);h=lp.LocalHost(w);c=Console(h);records=[]
        def command(line):
            out=c.command(line);s=w.verify();records.append(dict(command=line,output=out,version=s['version'],tick_ns=s['tick'],state_hash=digest(s)));return out
        def do(key,op,args,host=False):
            r=command('preview '+key+' '+op+' '+json.dumps(args));assert r['status']=='READY',r
            return command(('host confirm ' if host else 'confirm ')+key)
        command('host select alice');command('host grant');command('map');before=digest(w.snapshot())
        # One manual farm and one delegated road at next cycle; same authority core.
        assert do('farm','build',dict(project_id='farm',plot='r3c4',kind='farm'))['status']=='ACTIVE'
        assert command('confirm farm')['status']=='ACTIVE'
        plan=dict(plan_id='roads',expires=3*C,budget=dict(d.zero(),material_g=2,work_slots=2),actions=[dict(due=C,op='build',args=dict(project_id='road',plot='r3c2',kind='road'))])
        assert do('roads','delegate',plan,True)['status']=='SCHEDULED'
        assert do('sale','offer',dict(contract_id='sale',buyer='B',grain_g=2,price=3,expiry=4*C))['status']=='OFFERED'
        command('host select bob');command('host grant');assert command('receipt farm')['status']=='UNAVAILABLE';assert do('accept','accept',dict(contract_id='sale'))['status']=='ACCEPTED'
        command('host select alice');command('host grant');assert do('dispatch','dispatch',dict(contract_id='sale'))['status']=='IN_TRANSIT'
        assert command('host advance 500000000')['status']=='REACHED';command('look');command('map');command('host checkpoint')
        s=w.verify();assert s['land']['projects']['farm']['status']=='COMPLETE';assert s['land']['projects']['road']['status']=='COMPLETE';assert s['trade']['contracts']['sale']['status']=='DELIVERED';assert s['trade']['tokens']=={'A':23,'B':17}
        final=digest(s);w.close();w=rt.World(path);assert digest(w.verify())==final;h=lp.LocalHost(w);assert h.receipt('sale') is None;h.select('alice');assert h.receipt('sale')['status']=='OFFERED'
        views=[]
        for principal in ('alice','bob','observer'):
            h.select(principal)
            for scope in ('personal','village','overview'):views.append(h.scope(scope))
        assert digest(w.snapshot())==final
        def bench(reference):
            start=time.perf_counter_ns();a=[lp.map_text(views[i%len(views)],reference=reference) for i in range(1000)];elapsed=time.perf_counter_ns()-start;return dict(ms=elapsed/1e6,digest=digest(a))
        bench(True);bench(False);pairs=[]
        for i in range(5):
            a,b=(bench(True),bench(False)) if i%2==0 else reversed((bench(False),bench(True)))
            assert a['digest']==b['digest'];pairs.append(dict(reference=a,indexed=b))
        a=statistics.median(x['reference']['ms'] for x in pairs);b=statistics.median(x['indexed']['ms'] for x in pairs)
        assert digest(w.verify())==final;w.close()
        return dict(environment=dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,platform=platform.platform()),records=records,final=dict(tick_ns=s['tick'],version=s['version'],state_hash=final,projects={k:v['status'] for k,v in s['land']['projects'].items()},trade=s['trade']['contracts']['sale']['status'],tokens=s['trade']['tokens'],delegation=s['delegations']['roads']['actions'][0]['status'],reopen_equal=True),benchmark=dict(workload='1000 render calls alternating nine actual scoped views, 100 cells',pairs=pairs,reference_median_ms=a,indexed_median_ms=b,reduction_percent=(1-b/a)*100),initial_hash=before)
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
