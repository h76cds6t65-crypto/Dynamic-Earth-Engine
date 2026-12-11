"""Read-only exact fixed-grid transect observations, not a physical solver."""
from fractions import Fraction
from src import interval_flux_map as flux
from src.m0 import digest

CUTS=tuple((a,k) for a in ('x','y') for k in range(1,10))
FIELDS=('water_forward_ng','water_backward_ng','sediment_forward_ng','sediment_backward_ng')

def coord(cell):
    r,c=map(int,cell[1:].split('c'))
    if cell!=f'r{r}c{c}' or not 0<=r<10 or not 0<=c<10: raise ValueError('cell')
    return c,r

def check_cut(cut):
    if cut not in CUTS or type(cut[1]) is not int: raise ValueError('cut')

def accepted(source, experiment):
    """Expected hashes from separately archived experiment, not authentication."""
    raw=source['raw']; views=source['views']; obs=experiment['observations']; prior=source['base']; cursor=prior['tick']; vi=0
    if len(raw)!=14 or len(obs)!=14 or len(views)!=12: raise ValueError('fixture length')
    rows=[]; events=[]; ident=views[0]['identity']
    for i, (item,o) in enumerate(zip(raw,obs)):
        r,s,cmd=item['receipt'],item['snapshot'],item['command']
        if not (s['version']==prior['version']+1==o['version'] and digest(s)==o['state_hash']==r['state_hash'] and s['tick']==o['tick_ns']==r['tick'] and r['version']==s['version'] and all(r.get(k)==v for k,v in ident.items())): raise ValueError('binding')
        if cmd['op']=='step':
            v=views[vi]; vi+=1
            p=flux.project(prior,s,r,ident,before_hash=digest(prior),after_hash=o['state_hash'],receipt_hash=v['receipt_hash'])
            if p!=v or digest(p)!=o['flux_hash']: raise ValueError('archived projection')
            for b in r['effects'][0]['accepted']:
                for st in b['substeps']:
                    if st['start']!=cursor: raise ValueError('gap')
                    rows.append(st);cursor=st['end']
        elif cmd['op']=='sea_level' and s['tick']==prior['tick']==cursor and i in (0,5):
            events.append({'version':s['version'],'tick_ns':cursor,'level_mm':s['natural']['sea_level_mm'],'receipt_hash':digest(r),'scope':'prescribed boundary event, not face transfer'})
        else: raise ValueError('unexpected event')
        prior=s
    if vi!=12 or cursor!=3_000_000_000 or len(rows)!=40: raise ValueError('coverage')
    return rows,events

def observe(rows,indexed=True):
    out={f'{a}{k}':[] for a,k in CUTS}; visits=0
    cursor=0
    for st in rows:
        start,end=st['start'],st['end']
        if start!=cursor or end<=start: raise ValueError('window')
        cursor=end; acc={cut:[0]*4 for cut in CUTS}
        for kind,field in enumerate(('transfers','sediment_transfers')):
            for mv in st[field]:
                a,b=coord(mv['source']),coord(mv['destination']);mass=mv['amount_ng']
                if sum(abs(x-y) for x,y in zip(a,b))!=1 or type(mass) is not int or mass<=0: raise ValueError('transfer')
                if indexed:
                    visits+=1; axis=0 if a[0]!=b[0] else 1; key=('xy'[axis],max(a[axis],b[axis])); acc[key][2*kind+int(a[axis]>b[axis])]+=mass
                else:
                    for cut in CUTS:
                        visits+=1; axis='xy'.index(cut[0]); left=a[axis]<cut[1];right=b[axis]<cut[1]
                        if left!=right: acc[cut][2*kind+int(not left)]+=mass
        for (a,k),v in acc.items(): out[f'{a}{k}'].append(dict(start_ns=start,end_ns=end,**dict(zip(FIELDS,v))))
    return out,visits

def rate(row,kind):
    return Fraction(row[f'{kind}_forward_ng']-row[f'{kind}_backward_ng'],1000*(row['end_ns']-row['start_ns']))

def aggregate(rows,width):
    if not rows or type(width) is not int or width<=0: raise ValueError('width')
    result=[]; start=rows[0]['start_ns']; cursor=start; total=[0]*4
    for r in rows:
        if r['start_ns']!=cursor or r['end_ns']<=cursor or r['end_ns']>start+width: raise ValueError('unaligned or gap')
        cursor=r['end_ns'];total=[a+r[k] for a,k in zip(total,FIELDS)]
        if cursor==start+width:
            result.append(dict(start_ns=start,end_ns=cursor,**dict(zip(FIELDS,total))));start=cursor;total=[0]*4
    if cursor!=start: raise ValueError('partial window')
    return result

def totals(rows): return {k:sum(r[k] for r in rows) for k in FIELDS}

def peak(rows,kind):
    r=max(rows,key=lambda r:abs(rate(r,kind)));q=rate(r,kind)
    return {'start_ns':r['start_ns'],'end_ns':r['end_ns'],'signed_kg_s':[q.numerator,q.denominator]}
