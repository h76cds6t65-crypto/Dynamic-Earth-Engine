import hashlib,json,statistics,sys,time
from pathlib import Path
from src.m0 import digest
from src.vertical_view_candidate import project,select
from tools.experiment_m0r125_subsurface import historical

SOURCES={'M129':('M0R129-ozone.json','01df220162b943d137ef88aac8bb1a31b59dcf0d8be369f0d10306e08a6be4b4'),'M130':('M0R130-ocean.json','881676c15254122c80dea86aa5eb62ce150f1255540a1fe52073cf11fd74c107')}

def science():
    out=[]
    for kind,(name,pin) in SOURCES.items():
        raw=Path('evidence',name).read_bytes();assert hashlib.sha256(raw).hexdigest()==pin
        for i,r in enumerate(json.loads(raw)):
            v=project(kind,i,r,digest(r));expected={'chemistry_box':r['stock_after']} if kind=='M129' else dict(r['stocks'],air={'heat_nj':r['air_nj']})
            assert {l['id']:{f:s['value'] for f,s in l['stocks'].items()} for l in v['layers']}==expected
            assert v['binding'] is None and v['snapshot_ns']==r['end_ns'] and v['interval_ns']==[r['start_ns'],r['end_ns']]
            for l in v['layers']:
                assert all(l[k] is None for k in ('geometry','temperature','pressure','density'))
                for f,s in l['stocks'].items():assert s['status']=='KNOWN' and s['unit']==('pmol' if f.endswith('_pmol') else 'ng' if f.endswith('_ng') else 'nJ')
            assert [l['id'] for l in v['layers'] if l['role']=='boundary']==(['river','air'] if kind=='M130' else [])
            out.append(v)
    for i,(name,f,pin) in enumerate(historical()):
        v=project('historical',i,f,pin);assert v['binding']['identity']==f['map']['identity'] and v['binding']['source_hash']==f['map']['source_hash'] and v['binding']['version']==f['map']['version'] and v['snapshot_ns']==f['map']['tick_ns']
        assert v['interval_ns'] is None and all(s['value'] is None and s['status']=='UNKNOWN' for l in v['layers'] for s in l['stocks'].values());out.append(v)
    return out

def cost():
    v=science();q=[(x['kind'],x['case']) for x in reversed(v[:400])];expected=select(v,q,indexed=False);assert expected==select(v,q,indexed=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20):result=select(v,q,indexed=mode)
            row[str(mode)]=time.perf_counter_ns()-t;assert result==expected
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
