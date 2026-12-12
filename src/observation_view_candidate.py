"""Bounded synthetic scalar observation report; no authority writes."""
from fractions import Fraction as F
from src.m0 import digest
from src.subsurface_view_candidate import need, integer

def rat(x):return None if x is None else [x.numerator,x.denominator]

def report(data,pin,*,indexed=True):
    need(digest(data)==pin,'digest')
    need(type(data) is dict and set(data)=={'world','datum','unit','records'},'schema')
    need(data['world']=='synthetic' and data['datum']=='local-static-mm' and data['unit']=='mm','binding')
    rows=data['records'];need(type(rows) is list and 0<len(rows)<=5000,'records')
    ids=set();supports=set();groups={};cal=[];hold=[]
    for r in rows:
        need(type(r) is dict and set(r)=={'id','group','source','license','split','cell','start','end','operator','value','prediction','bound','reason'},'record')
        need(all(type(r[k]) is str and r[k] for k in ('id','group','source','license','cell')) and r['id'] not in ids,'identity')
        need(r['license']=='synthetic-fixture' and r['operator']=='interval-mean' and r['split'] in ('calibration','holdout'),'metadata')
        need(integer(r['start']) and integer(r['end']) and 0<=r['start']<r['end'],'time')
        s=(r['cell'],r['start'],r['end'],r['operator'])
        need(s not in supports,'duplicate support')
        need(groups.setdefault(r['group'],r['split'])==r['split'],'group leakage')
        for k in ('value','prediction','bound'):
            v=r[k];need(v is None or (integer(v) and abs(v)<=10**12),'scalar')
        need(r['bound'] is None or r['bound']>=0,'bound')
        need((r['value'] is None and type(r['reason']) is str and bool(r['reason'])) or (r['value'] is not None and r['reason'] is None),'missing reason')
        ids.add(r['id']);supports.add(s);(cal if r['split']=='calibration' else hold).append(r)
    paired=[r for r in cal if r['value'] is not None and r['prediction'] is not None]
    bias=F(sum(r['value']-r['prediction'] for r in paired),len(paired)) if paired else None
    lookup={r['id']:r for r in rows} if indexed else None
    results=[]
    for ident in sorted(ids):
        r=lookup[ident] if indexed else next(x for x in rows if x['id']==ident)
        raw=None if r['value'] is None or r['prediction'] is None else F(r['value']-r['prediction'])
        corrected=None if raw is None or bias is None or r['split']!='holdout' else raw-bias
        results.append(dict(record=dict(r),raw=rat(raw),corrected=rat(corrected),within_bound=None if corrected is None or r['bound'] is None else abs(corrected)<=r['bound']))
    def metrics(key):
        vals=[F(*r[key]) for r in results if r['record']['split']=='holdout' and r[key] is not None]
        return dict(n=len(vals),mae=rat(sum(map(abs,vals),F(0))/len(vals)) if vals else None,mse=rat(sum((x*x for x in vals),F(0))/len(vals)) if vals else None)
    covered=[r['within_bound'] for r in results if r['within_bound'] is not None]
    return dict(pin=pin,fit_ids=sorted(r['id'] for r in paired),fit_pin=digest(sorted(paired,key=lambda r:r['id'])),bias=rat(bias),rows=results,raw=metrics('raw'),corrected=metrics('corrected'),bound_checked=len(covered),within_bound=sum(covered),scope='SYNTHETIC_READ_ONLY_NO_ASSIMILATION')
