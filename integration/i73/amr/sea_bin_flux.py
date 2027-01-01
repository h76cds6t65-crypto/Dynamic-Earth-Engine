# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Exact native receipt ledger on the common physical square 10, no solver run."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

from basin_accounts import q
from parallel_replay import ro
from run_basin import LOCAL, MS, LocalBasin, bound, need
from sea_sources import support

BIN = 10
DIR = {(0,1):'N',(1,0):'E',(0,-1):'S',(-1,0):'W'}
TERMS = ('N','E','S','W','wall','bed_pair','drag','pore','round')


def stencil(model, f):
    cells = {i for i,p in enumerate(support(model,f)) if p==BIN}
    edges = []
    lengths = Counter()
    for fi,(i,j,length,frame) in enumerate(model.compact.core.surface.mesh.faces):
        a,b = i in cells,j in cells
        if not (a or b):
            continue
        side = None
        if a!=b:
            sign = 1 if a else -1
            side = DIR[sign*frame.nx,sign*frame.ny]
            lengths[side] += F(length)
        edges.append((fi,i,j,a,b,side))
    need(lengths==dict.fromkeys('NESW',1) and len(cells)==f*f,'bin geometry')
    return cells,edges


def settle(keys, cells, edges, old, new, r, observe=None):
    """Outward water positive. Sum the two native sided impulses, never double charge."""
    sums = Counter()
    paid = {i: [q(v) for v in old['stocks'][i][:3]] for i in cells}
    for i in cells:
        paid[i][0]+=q(r['rain'][i])
    for fi,i,j,a,b,side in edges:
        u,v,lft,rgt = r['faces'][fi]
        need((i,j)==(u,v) and lft[0]==rgt[0],'face identity')
        left,right = [q(x) for x in lft[:3]],[q(x) for x in rgt[:3]]
        if side:
            sums['out_'+side] += left[0] if a else -left[0]
        for k in range(3):
            if a:
                paid[i][k] -= left[k]
            if b:
                paid[j][k] += right[k]
            if k==0:
                continue
            if j is None:
                need(a and not left[0], 'wall')
                sums['wall',k] -= left[k]
            else:
                if side:
                    sums[side,k] += (1 if b else -1)*(left[k]+right[k])/2
                sums['bed_pair',k] += (a+b)*(right[k]-left[k])/2
    for i,p in paid.items():
        key,loc = r['local'][i]
        need(key==keys[i],'local owner')
        vol = p[0]+q(loc[2])
        fill = q(loc[3])
        after = list(map(q,new['stocks'][i][:3]))
        need(vol-fill==after[0] and 0<=fill<=vol,'cell water')
        for k in (1,2):
            drag = q(r['friction'][i][1][k-1])
            pre = p[k]+drag
            need(pre==p[k]*q(r['friction'][i][0]),'friction')
            pore = -pre*fill/vol if vol else -pre
            rounding = q(r['rounding'][i][k-1])
            need(pre+pore+rounding==after[k],'cell momentum')
            sums['drag',k]+=drag
            sums['pore',k]+=pore
            sums['round',k]+=rounding
            sums['change',k]+=after[k]-q(old['stocks'][i][k])
            sums['closing',k]+=after[k]
    for k in (1,2):
        need(sum(sums[t,k] for t in TERMS)==sums['change',k],'aggregate impulse')
    if observe is not None:
        # Immutable pre-drag stocks after rain and paid faces, before pore exchange.
        observe(tuple((i,*paid[i],q(r['friction'][i][0])) for i in sorted(cells)))
    return sums


def scan(base,directory,pin,f,observe=None):
    path,w = bound(directory,pin)
    model = LocalBasin(base/'root',f)
    need(w['steps']==1000 and w['model']==LOCAL and w['factor']==f
         and w['context']==model.context,'candidate')
    cells,edges = stencil(model,f)
    from src.r02_epoch_ledger import canonical
    last=old=None
    rows=[]
    with closing(ro(path)) as db:
        for seq,h,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
            e=json.loads(raw)
            s=e['state']
            need(sha256(raw.encode()).hexdigest()==h and e['prior']==last
                 and e['seq']==seq and e['epoch']==0 and s['tick']==e['tick']==seq*MS
                 and s['model']==LOCAL and s['context']==w['context'],'event identity')
            if not seq:
                need(canonical(s)==canonical(model.initial),'origin')
                need(not any(q(v) for i in cells for v in s['core']['stocks'][i][1:3]),'not at rest')
            else:
                tr=e['receipt']['transport']
                need(e['kind']=='advance' and e['request']['dt_ns']==MS and
                     seq==len(rows)+1 and not tr['reset'],'contiguous paid history')
                rows.append(settle(model.keys,cells,edges,old,s['core'],tr,observe))
            last,old=h,s['core']
    need(len(rows)==1000 and [1000,0,10**9,last]==w['head'] and
         bound(directory,pin)==(path,w),'history changed')
    return rows


def difference(a,b):
    """b minus a. Each column is the sum over the same physical support."""
    need(len(a)==len(b)==1000,'one second')
    delta=[]
    for x,y in zip(a,b,strict=True):
        d=y.copy()
        d.subtract(x)
        delta.append(d)
    def report(lo,hi):
        terms=Counter()
        for row in delta[lo:hi]:
            terms.update(row)
        for k in (1,2):
            start=delta[lo-1]['closing',k] if lo else 0
            need(sum(terms[t,k] for t in TERMS)+start==delta[hi-1]['closing',k],'time closure')
        return dict(outward_m3={d:float(terms['out_'+d]) for d in 'NESW'},
                    impulse_m4_s={t:[float(terms[t,k]) for k in (1,2)] for t in TERMS},
                    end_mean_q_m2_s=[float(delta[hi-1]['closing',k]) for k in (1,2)])
    def onset(keys):
        return next((n for n,d in enumerate(delta,1) if any(d[k] for k in keys)),None)
    first=onset([('closing',k) for k in (1,2)])
    # A close at t also opens the next window, except the terminal close.
    opening = first if first is not None and first<len(delta) else None
    return dict(first_different_closing_ms=first,first_different_opening_ms=opening,
                first_water_ms={s:onset(['out_'+s]) for s in 'NESW'},
                first_change=report(first-1,first) if first else None,
                first_half=report(0,500),second_half=report(500,1000),full=report(0,1000))


def run(base,manifest,pin,fine,trust):
    raw=manifest.read_bytes()
    need(sha256(raw).hexdigest()==pin,'manifest')
    doc=json.loads(raw)
    runs=[]
    for key in ('L1','L2'):
        item=doc['worlds'][key]
        need(item['proof']['full_chain']=='PASS','coarse replay')
        runs.append(scan(base,base/key/'world',item['writer']['sha256'],int(key[1])))
    runs.append(scan(base,fine,trust,4))
    return dict(bin=BIN,area_m2=1,windows=1000,native_cell_steps=21000,
                L2_minus_L1=difference(runs[0],runs[1]),L4_minus_L2=difference(runs[1],runs[2]),
                momentum_and_water_reconciliation='PASS',formal='NOT_ADMITTED',
                scope='Paid faces. Symmetric momentum split, not causal attribution.')


if __name__=='__main__':
    _,base,m,pin,fine,trust=sys.argv
    print(json.dumps(run(Path(base).resolve(),Path(m),pin,Path(fine).resolve(),trust),
                     sort_keys=True,indent=2))
