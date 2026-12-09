"""Reproduce bilingual output and compare real verified journals, then warm pair timing."""
import io,json,tempfile,statistics,time,platform,sqlite3,hashlib
from pathlib import Path
from unittest.mock import patch
from src import localization as loc,scenario_pack as sp,m0_v19 as rt
from src.m0 import digest
from tools import play_localized as cli
RAW=Path('locales/zh-Hant.json').read_bytes()
CMDS='next\npreview\nconfirm\nnext\nnext\npreview\nconfirm\npreview\nconfirm\npreview\nconfirm\nnext\nnext\nnext\n'

def display(zh):
    d=loc.Display()
    if zh:d.activate('zh-Hant',RAW)
    return d

def trial(pack,cmd,zh):
    saved={};out=io.StringIO()
    class Recorded(sp.Tutorial):
        def __exit__(self,*exc):
            try:
                state=self.world.verify();journal=self.world.db.execute('SELECT * FROM journal19 ORDER BY version').fetchall();saved.update(state_hash=digest(state),journal_hash=digest(journal),tick_ns=state['tick'],events=state['version'])
            finally:super().__exit__(*exc)
    with patch.object(cli,'Tutorial',Recorded):result=cli.tutorial(pack,io.StringIO(cmd),out,display(zh))
    rows=list(map(json.loads,out.getvalue().splitlines()));saved.update(result=result,public_hash=digest([x['data'] for x in rows if 'data'in x]),display_hash=digest(rows),sample_messages=[x['message'] for x in rows[:3]])
    return saved

def main():
    scenarios={}
    for name,cmd in [('river_valley_tutorial',CMDS),('natural_observation','next\n'*3)]:
        p=sp.load(Path('content',name+'.json').read_bytes());a=trial(p,cmd,False);b=trial(p,cmd,True)
        assert a['result']==b['result']=='COMPLETE'
        assert all(a[k]==b[k] for k in ('state_hash','journal_hash','tick_ns','events','public_hash')) and a['display_hash']!=b['display_hash'];scenarios[name]={'en':a,'zh-Hant':b}
    reused=display(True)
    def bench(ref):
        begin=time.perf_counter_ns();rows=[]
        for i in range(1000):
            d=display(True) if ref else reused
            rows.append(d.message('ui.step',step=i%10+1,count=10) if i%2 else d.message('status.DELIVERED'))
        return (time.perf_counter_ns()-begin)/1e6,digest(rows)
    bench(True);bench(False);pairs=[]
    for i in range(5):
        if i%2:b=bench(False);a=bench(True)
        else:a=bench(True);b=bench(False)
        assert a[1]==b[1];pairs.append(dict(reference_ms=a[0],reuse_ms=b[0],output_hash=a[1]))
    ref=statistics.median(x['reference_ms'] for x in pairs);opt=statistics.median(x['reuse_ms'] for x in pairs)
    print(json.dumps(dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,source_hash=loc.SOURCE_HASH,locale_keys=len(loc.BASE),scenarios=scenarios,benchmark=dict(iterations=1000,pairs=pairs,reference_median_ms=ref,reuse_median_ms=opt,reduction_pct=100*(1-opt/ref))),indent=2,ensure_ascii=False))
if __name__=='__main__':main()
