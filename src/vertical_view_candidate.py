"""Read-only logical reservoirs; unknown geometry is never a physical layer."""
from copy import deepcopy
from src.m0 import digest
from src.subsurface_view_candidate import binding, need, integer

FIELDS={'O2_pmol':'pmol','O3_pmol':'pmol','radiation_nj':'nJ','chemical_nj':'nJ','heat_nj':'nJ','water_ng':'ng','salt_ng':'ng'}
CHEM=('O2_pmol','O3_pmol','radiation_nj','chemical_nj','heat_nj')
OCEAN=('water_ng','salt_ng','heat_nj')

def layer(name,role,stock,fields):
    need(stock is None or (type(stock) is dict and set(stock)==set(fields)),'stock schema')
    values={}
    for f in fields:
        v=None if stock is None else stock[f]
        need(stock is None or (integer(v) and v>=0),'stock value')
        values[f]={'unit':FIELDS[f],'value':v,'status':'UNKNOWN' if stock is None else 'KNOWN'}
    return dict(id=name,role=role,geometry=None,temperature=None,pressure=None,density=None,stocks=values)

def project(kind,case,record,pin):
    need(digest(record)==pin,'source digest')
    need(integer(case) and case>=0,'case identity')
    if kind=='historical':
        b=binding(record)
        return dict(kind=kind,case=case,source_sha256=pin,binding=b,interval_ns=None,snapshot_ns=b['tick_ns'],layers=[layer('atmosphere','unknown',None,CHEM),layer('ocean','unknown',None,OCEAN)],scope='READ_ONLY_UNKNOWN_VERTICAL')
    need(kind in ('M129','M130'),'source kind')
    a,b=record['start_ns'],record['end_ns'];need(integer(a) and integer(b) and 0<=a<b,'time interval')
    if kind=='M129':
        need(record['scope']=='SYNTHETIC_NET_REACTION_NOT_ACTIVATED','scope')
        layers=[layer('chemistry_box','logical',record['stock_after'],CHEM)]
    else:
        need(record['scope']=='IDEAL_STOCKS_NOT_ACTIVATED' and set(record['stocks'])=={'upper','lower','river'},'scope/stocks')
        layers=[layer(k,'logical' if k!='river' else 'boundary',record['stocks'][k],OCEAN) for k in ('upper','lower','river')]
        layers.append(layer('air','boundary',{'heat_nj':record['air_nj']},('heat_nj',)))
    return dict(kind=kind,case=case,source_sha256=pin,binding=None,interval_ns=[a,b],snapshot_ns=b,layers=layers,scope='READ_ONLY_SYNTHETIC_NOT_ACTIVATED')

def select(views,queries,*,indexed=True):
    keys=[(v['kind'],v['case']) for v in views];need(len(set(keys))==len(keys),'duplicate view')
    index=dict(zip(keys,views)) if indexed else None
    out=[]
    for key in queries:
        v=index.get(key) if indexed else next((v for k,v in zip(keys,views) if k==key),None)
        need(v is not None,'missing view');out.append(deepcopy(v))
    return out
