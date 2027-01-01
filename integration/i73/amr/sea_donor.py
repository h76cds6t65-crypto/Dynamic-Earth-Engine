# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Isolated M268 E/D control and exact origin accounting for the cut donor term."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import subprocess
import sys

from sea_nearface import (DT, NG, ORIGINAL, LOCAL, MS, LocalBasin, bound, carriers,
                          need, opening, q, ro, slopes, split, support)
from sea_sources import integer, reconcile

COLUMNS = ('initial','erosion','deposition','dry','transport')
WINDOWS = (('first_half',0,500),('second_half',500,1000),('full',0,1000))
NATIVE = 'bff8685cd4808204e21b09af67e08c31d1a24127033572ecfc0d3c31acdc57b0'


def demand(cells):
    """Existing I62 adapter and pinned M268 kernel. Batch independent local inputs."""
    import layered
    from src import m1_authority_coast as native
    from src.m1_authority_bridge import config
    adapter = Path(layered.__file__).with_name('native_local.cjs')
    need(sha256(adapter.read_bytes()).hexdigest()==NATIVE, 'adapter digest')
    registry = native.WORKER.with_name('m0r268_material_registry.js')
    doc = dict(cells=cells,config=config()['material'],sea=[False]*len(cells),dt=float(DT))
    raw = subprocess.run(['node',str(adapter),str(registry)],check=True,timeout=20,
                         input=json.dumps(doc,allow_nan=False),capture_output=True,text=True)
    rows = json.loads(raw.stdout)
    result = {(i,k):F(v) for i,k,v in rows}
    need(len(rows)==len(result)==2*len(cells) and all(
        result[i,k]>=0 for i in range(len(cells)) for k in 'ED'),'M268 batch')
    return result


def payload(row,area,mass):
    v,x,y,s = row
    need(v>0 and min(s,mass)>=0,'wet local source')
    return dict(h=float(v/area),q=[float(x/area),float(y/area)],A=[float(mass)],S=[float(s)])


def prepare(cells,slots,t,model,state,groups,now,prev,faces):
    """L1 only. No exposure to the payment ending at t+1."""
    d = slopes(model.compact.core.surface.mesh,prev[0] if prev else None,faces)
    for i,g in enumerate(groups):
        if model.keys[i] in state['wet']:
            continue
        a = sum((q(w) for _,w in state['core']['layers'][i][0]),F())
        p = now[0][i]
        children,_ = split(p,*d[i])
        slots.append((t,g,len(cells)))
        cells.append(payload(p,F(1),a))
        cells.extend(payload(c,F(1,4),a/4) for c in children)


def flush(cells,slots,baseline,prediction):
    if cells:
        table = demand(cells)
        for t,g,i in slots:
            for j,k in enumerate('ED'):
                need(table[i,k]==baseline[t][g][j], 'native M268 request')
                prediction[t][g][j] = sum(table[i+n,k] for n in range(1,5))
    cells.clear()
    slots.clear()


def pooled(groups,stocks):
    pool = [F()]*25
    for g,w in zip(groups,stocks,strict=True):
        pool[g]+=w
    return pool


def account(ledger,groups,tr):
    """Only suspended-stock changes. Bedload does not move suspension."""
    raw = [[F(),F()] for _ in range(25)]
    for name,i,j,_,_,requested,amount in tr['solid']:
        k = name.split(':',1)[0]
        a,b = groups[i],groups[j]
        n = integer(amount)
        if k in ('E','D'):
            raw[a][int(k=='D')] += q(requested)
            ledger[a]['erosion' if k=='E' else 'deposition'] += n if k=='E' else -n
        elif k=='T':
            ledger[a]['transport'] -= n
            ledger[b]['transport'] += n
        else:
            need(k=='B','unknown solid')
    return raw


def history(root,item,f):
    domain = root/f'L{f}'/'world'
    trusted = item['writer']['sha256']
    path,w = bound(domain,trusted)
    m = LocalBasin(root/'root',f)
    from src.r02_epoch_ledger import canonical
    need(w==item['world'] and w['steps']==1000 and w['factor']==f and
         w['model']==LOCAL and w['context']==m.context and
         item['proof']['full_chain']=='PASS', 'world')
    groups = support(m,f)
    ledger = [Counter() for _ in range(25)]
    raw,donors,cells,slots = [],[],[],[]
    prediction = [[[F(),F()] for _ in range(25)] for _ in range(1000)] if f==1 else []
    last = prev = old = None
    eligible = 0
    with closing(ro(path)) as db:
        for t,h,body in db.execute('select seq,hash,body from epoch_events order by seq'):
            e = json.loads(body)
            s = e['state']
            need(sha256(body.encode()).hexdigest()==h and e['prior']==last and
                 e['seq']==t and e['epoch']==0 and e['tick']==s['tick']==t*MS and
                 s['model']==LOCAL and s['context']==w['context'],'source identity')
            current = [integer(z[3]) for z in s['core']['stocks']]
            faces = None
            if not t:
                need(canonical(s)==canonical(m.initial),'origin')
                for g,stock in zip(groups,current,strict=True):
                    ledger[g]['initial'] += stock
            else:
                tr = e['receipt']['transport']
                need(t==len(raw)+1 and e['kind']=='advance' and e['request']['dt_ns']==MS
                     and list(map(q,tr['rain']))==prev[2],'ordering or rain')
                reconcile(m.keys,groups,wet,tr,old,current)
                faces = tr['faces']
                flux = carriers(groups,prev,faces)
                volume = pooled(groups,[row[0] for row in prev[0]])
                snapshot = {}
                for edge,(water,c,_,_) in flux.items():
                    g = edge[0]
                    terms = tuple(F(ledger[g][k],NG) for k in COLUMNS)
                    inv = 1/volume[g] if volume[g] else F()
                    need(sum(terms)*inv==c and (inv or not water),'concentration')
                    snapshot[edge] = (water,inv,terms)
                donors.append(snapshot)
                raw.append(account(ledger,groups,tr))
                for _,(key,_),_,value in tr['dry']:
                    ledger[groups[m.keys.index(key)]]['dry'] -= integer(value,1)
                if f==1 and t%50==0:
                    flush(cells,slots,raw,prediction)
            need([sum(l.values()) for l in ledger]==pooled(groups,current),'stock ledger')
            if t<1000:
                now = opening(m,s)
                wet = set(s['wet'])
                if f==1:
                    prepare(cells,slots,t,m,s,groups,now,prev,faces)
                    eligible += 25-len(wet)
                prev = now
            last,old = h,current
    need(not cells and len(raw)==len(donors)==1000 and [1000,0,10**9,last]==w['head']
         and bound(domain,trusted)==(path,w),'incomplete or changed')
    return raw,prediction,donors,eligible


def components(a,b):
    """Symmetric expansion of mean water times the concentration difference."""
    w,i,x = a
    W,I,y = b
    avg = (w+W)/2
    out = [avg*(i+I)*(v-u)/2 for u,v in zip(x,y,strict=True)]
    out.append(avg*(sum(x)+sum(y))*(I-i)/2)
    out.append(avg*(sum(y)*I-sum(x)*i))
    need(sum(out[:-1])==out[-1],'product identity')
    return out


def explain(left,right):
    names = COLUMNS+('inverse_volume','total')
    rows = []
    for a,b in zip(left,right,strict=True):
        need(a.keys()==b.keys() and len(a)==8,'directions')
        parts = [[v if edge[1] in ORIGINAL else -v for v in components(a[edge],b[edge])]
                 for edge in a]
        rows.append(tuple(map(sum,zip(*parts,strict=True))))
    return {name: {k:fsum(float(row[j]) for row in rows[lo:hi])
                   for j,k in enumerate(names)} for name,lo,hi in WINDOWS}


def score(base,trial,ref):
    need(len(base)==len(trial)==len(ref)==1000,'duration')
    def report(lo,hi,gids,k):
        def error(rows):
            return fsum(float(abs(rows[t][g][k]-ref[t][g][k]))
                        for t in range(lo,hi) for g in gids)
        return dict(native=error(base),trial=error(trial))
    return {window:{scope:{label:report(lo,hi,gids,k)
                           for k,label in enumerate(('erosion','deposition'))}
                    for scope,gids in (('all',range(25)),('bin10',(10,)))}
            for window,lo,hi in WINDOWS}


def digest(rows):
    h = sha256()
    for t in rows:
        for pair in t:
            h.update(f'{pair[0]} {pair[1]}\n'.encode())
    return h.hexdigest()


def run(root,manifest,pin):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==pin,'untrusted manifest')
    d = json.loads(raw)['worlds']
    a,pred,left,count = history(root,d['L1'],1)
    seal = digest(pred)
    print('M268 L1 trial SHA-256',seal,file=sys.stderr,flush=True)
    b,_,right,_ = history(root,d['L2'],2)
    need(digest(pred)==seal,'predictions changed')
    result = score(a,pred,b)
    improved = all(row['trial']<row['native'] for r in result['full'].values() for row in r.values())
    return dict(absolute_request_error_kg=result,parent_concentration_kg=explain(left,right),
                l1_active_openings=count,native_requests_matched=2*count,
                trial_requests=8*count,prediction_sha256=seal,source_ledger='PASS',
                native_cell_steps=125000,donor_directions=8000,
                full_improvement='PASS' if improved else 'FAIL',formal='NOT_ADMITTED',
                scope='M268 raw requests, frozen bed and opening mask. No candidate payment or write.')


if __name__=='__main__':
    _,base,manifest,pin = sys.argv
    print(json.dumps(run(Path(base).resolve(),Path(manifest),pin),indent=2,sort_keys=True))
