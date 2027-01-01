# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Compare paid suspension sources on the complement of the initial sea.

Read-only diagnostic on the authenticated LocalBasin one-second histories.
Reconcile each native cell at each step before combining cells on the same
physical support. No solver step, AMR inference, coefficient change or admission.
"""
from collections import Counter
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

from basin_accounts import NG, q
from parallel_replay import ro
from restore_sea import coverage
from run_basin import LOCAL, MS, LocalBasin, bound, need
from sea_sections import ORIGINAL

FIELDS = ('erosion','deposition','dry_return','storage_change','net_to_sea')


def integer(raw, scale=NG):
    value = q(raw)*scale
    need(value.denominator==1 and value>=0,'off lattice or negative solid')
    return int(value)


def reconcile(keys,bins,opened,receipt,prior,after):
    """Check actual suspension changes, including transfers and dry deposition."""
    need(len(prior)==len(keys)==len(after)==len(bins) and not receipt['reset'],'support')
    delta = [0]*len(keys)
    paid = Counter()
    seen = set()
    for name,i,j,c,d,requested,raw in receipt['solid']:
        kind,ident = name.split(':',1)
        need(name not in seen and 0<=i<len(keys) and 0<=j<len(keys),'duplicate or unknown payment')
        seen.add(name)
        if kind=='B':
            need((c,d)==(0,0),'bedload carrier')
            continue
        n = integer(raw)
        if kind=='T':
            need((c,d)==(1,1) and i!=j,'transport carrier')
            delta[i] -= n
            delta[j] += n
            paid['net_to_sea'] += n*((bins[j] in ORIGINAL)-(bins[i] in ORIGINAL))
            continue
        need(i==j and ident==keys[i] and keys[i] not in opened and
             (kind,c,d) in (('E',0,1),('D',1,0)),'source or mask')
        change = n if kind=='E' else -n
        delta[i] += change
        if bins[i] not in ORIGINAL:
            paid['erosion' if kind=='E' else 'deposition'] += n
            paid['source',bins[i]] += change
            if kind=='E':
                demand = q(requested)
                need(demand>=0,'negative erosion demand')
                paid['demand',bins[i]] += demand
                paid['erosion',bins[i]] += n
                paid['active',bins[i]] += int(demand>0)
    for name,(k,c),(target,d),raw in receipt['dry']:
        need(name=='dry:'+k and name not in seen and k==target and (c,d)==(1,0),'dry return')
        seen.add(name)
        i = keys.index(k)
        n = integer(raw,1)  # dry entries already use ng
        need(n>0 and after[i]==0,'dry endpoint')
        delta[i] -= n
        if bins[i] not in ORIGINAL:
            paid['dry_return'] += n
            paid['source',bins[i]] -= n
    for k,j,a,b,x in zip(keys,bins,prior,after,delta,strict=True):
        need(b-a==x,'native suspended balance')
        if j not in ORIGINAL:
            paid['storage_change'] += x
            paid['exposure',j] += int(k not in opened)
    need(paid['erosion']-paid['deposition']-paid['dry_return']-paid['storage_change']
         ==paid['net_to_sea'],'cut balance')
    return paid


def support(model,f):
    mapping = model.compact.core.surface.mapping['parents']
    bins = []
    for k in model.keys:
        parent,area = mapping[k]
        r,c = divmod(parent,5*f)
        bins.append((r//f)*5+c//f)
        need(area==Fraction(1,f*f) and ((bins[-1] in ORIGINAL)==(k in model.initial['wet'])),
             'initial support')
    need(Counter(bins)=={j:f*f for j in range(25)},'missing area')
    return bins


def inspect(root,directory,entry,expected):
    trusted = entry['writer']['sha256']
    path,w = bound(directory,trusted)
    need(w==entry['world'] and w['model']==LOCAL and w['steps']==1000 and
         w['factor']==expected['factor'] and entry['proof']['full_chain']=='PASS',
         'complete local world required')
    f = w['factor']
    m = LocalBasin(root,f)
    from src.r02_epoch_ledger import canonical
    keys,bins = m.keys,support(m,f)
    total = Counter()
    prior = None
    count = 0
    with closing(ro(path)) as db:
        for n,h,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
            event = json.loads(raw)
            state = event['state']
            need(sha256(raw.encode()).hexdigest()==h and event['prior']==prior and
                 count==n==event['seq'] and event['epoch']==0 and
                 event['tick']==state['tick']==n*MS and state['model']==LOCAL,'stored chain')
            count += 1
            prior = h
            stock = [integer(row[3]) for row in state['core']['stocks']]
            if not n:
                need(canonical(state)==canonical(m.initial),'origin')
            else:
                need(event['kind']=='advance' and event['request']['dt_ns']==MS,'clock')
                tx = event['receipt']['transport']
                total.update(reconcile(keys,bins,opened,tx,previous,stock))
            previous,opened = stock,set(state['wet'])
    need(count==1001 and [count-1,0,10**9,prior]==w['head'] and bound(directory,trusted)==(path,w),
         'incomplete or changed world')
    need(expected['cut_closure']=='PASS' and
         str(total['net_to_sea'])==expected['initial_cut_net']['solid_ng'],'endpoint mismatch')
    need(total['erosion']==sum(total['erosion',j] for j in range(25)),'erosion split')

    def area_time(key):
        return [str(Fraction(total[key,j],f*f*1000)) for j in range(25)]

    return dict(ng={k:total[k] for k in FIELDS},
                net_sources_by_bin_ng=[total['source',j] for j in range(25)],
                requested_erosion_by_bin_kg=[str(total['demand',j]) for j in range(25)],
                paid_erosion_by_bin_ng=[total['erosion',j] for j in range(25)],
                positive_demand_m2_s=area_time('active'),
                nonmarine_area_time_m2_s=area_time('exposure'),
                native_cell_steps=(count-1)*len(keys),suspension_balance='PASS')


def difference(first,last):
    change = {k:last['ng'][k]-first['ng'][k] for k in FIELDS}
    need(change['erosion']-change['deposition']-change['dry_return']-change['storage_change']
         ==change['net_to_sea'],'difference')
    delta = [y-x for x,y in zip(first['net_sources_by_bin_ng'],last['net_sources_by_bin_ng'],strict=True)]
    need(sum(delta)==change['net_to_sea']+change['storage_change'],'bins')
    demand = sum(map(Fraction,last['requested_erosion_by_bin_kg']))-sum(
        map(Fraction,first['requested_erosion_by_bin_kg']))
    return dict(signed_ng=change,net_source_difference_by_bin_ng=delta,
                requested_erosion_difference_kg=str(demand),
                paid_minus_requested_difference_ng=str(change['erosion']-NG*demand))


def run(base,raw,pin):
    need(sha256(raw).hexdigest()==pin,'external manifest')
    doc = json.loads(raw)
    partial = coverage(doc)
    codes = ['L1','L2'] if partial else ['L1','L2','L4']
    rows = {k:inspect(base/'root',base/k/'world',doc['worlds'][k],doc['sections']['summaries'][k])
            for k in codes}
    return dict(scope='Fixed complement, 22 m2. Net source = paid erosion minus deposition and dry return. '
                      'Positive transfer enters the original 3 m2. Bins are zero-based row-major. '
                      'Nonmarine mask time is not wet time or shear. No new solver replay.',
                runs=rows,changes={b+'_minus_'+a:difference(rows[a],rows[b])
                                  for a,b in zip(codes,codes[1:])},formal='NOT_ADMITTED')


if __name__=='__main__':
    result = run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).read_bytes(),sys.argv[3])
    print(json.dumps(result,indent=2,sort_keys=True))
