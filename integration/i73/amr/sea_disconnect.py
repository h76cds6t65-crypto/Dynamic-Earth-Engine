# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A1 vertical connectivity control. No horizon extension, new mask policy or DB writes."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from basin_accounts import q
from parallel_replay import ro
from run_sea_front import NS, POLICY, SeaFront, need, seal
from worker import Bridge

TRUST = 'd9216ecf9ece25c4176055491c0a37887d21918b2df016d66f28565b4bc71b07'


def slabs(bounds,edges,seeds):
    """One bit per open vertical slab, separate connected components at each height."""
    rank = {z:i for i,z in enumerate(sorted({v for pair in bounds for v in pair}))}
    need(all(lo<=hi for lo,hi in bounds),'inverted column')
    cover = [(1<<rank[hi])-(1<<rank[lo]) for lo,hi in bounds]
    reach = [b if i in seeds else 0 for i,b in enumerate(cover)]
    # Also test the weaker condition in which each face may use a different height.
    local = list(map(bool,reach))
    links = [(i,j,cover[i]&cover[j]) for i,j in edges if cover[i]&cover[j]]
    changed = True
    while changed:
        changed = False
        for i,j,both in links:
            bits = (reach[i]|reach[j])&both
            if (reach[i]&reach[j])&bits!=bits:
                reach[i] |= bits
                reach[j] |= bits
                changed = True
            if local[i]!=local[j]:
                local[i] = local[j] = True
                changed = True
    return {i for i,b in enumerate(reach) if b},{i for i,v in enumerate(local) if v}


def check_columns(p,u,wet,head):
    from layered import geometry
    g = p.grid
    keys = p.keys
    need(tuple(keys)==tuple(g.mesh.keys),'face order')
    seeds,edges = set(),[]
    for i,j,*_ in g.mesh.faces:
        if j is None:
            if p.compact.core.sea[i]:
                seeds.add(i)
        else:
            edges.append((i,j))
    bounds = []
    for k,datum,stock,(a,b,_) in zip(keys,p.compact.datum,u['stocks'],u['layers'],strict=True):
        layers = [[(mat,q(m)) for mat,m in layer] for layer in (a,b)]
        bottom = geometry(*layers,datum,p.area[k])[0]
        bounds.append((bottom,bottom+q(stock[0])/p.area[k]))
    reached,local = slabs(bounds,edges,seeds)
    need(reached and reached<=local and sorted(keys[i] for i in reached)==wet,'ocean mismatch')
    mean = sum(bounds[i][1]*p.area[keys[i]] for i in reached)/sum(p.area[keys[i]] for i in reached)
    need(mean==q(head),'stage mismatch')
    return {keys[i] for i in local}, {k for k,(a,b) in zip(keys,bounds,strict=True) if b>a}


def reject_mixed(coast,s,rc):
    """Attempt one invalid coarsening on a throwaway in-memory input."""
    from src.r02_epoch_ledger import pin
    inner = {k:s[k] for k in coast.initial}
    before = pin(inner)
    try:
        coast(inner,'remap',dict(opening=before,mask=[p for p in inner['mask'] if p!=rc]))
    except ValueError as e:
        need(str(e)=='nonuniform coastline cannot collapse' and before==pin(inner),'wrong refusal')
    else:
        raise AssertionError('coastline collapsed')


def tail_step(model,old,e,counts,changes):
    """Observe both half steps of a pinned event. Require its exact state and receipt."""
    from src.r02_epoch_ledger import canonical
    p = model.coast.current(old)
    original = p.project
    def observe(core,wet,u):
        out,change = original(core,wet,u)
        local,positive = check_columns(p,u,out['wet'],out['head_m'])
        remaining = set(out['wet'])
        leave = wet-remaining
        need(sorted(leave)==change['detached'] and sorted(remaining-wet)==change['joined'],
             'mask transition')
        # Projection may retire incompatible feedback keys and coalesce equal strata.
        kept = out['core']['debts']
        removed = change['retired']
        need(not (kept.keys() & removed.keys()) and kept|removed==u['debts']
             and p.compact.wrap(dict(u,debts=kept))==out['core'],'projection changed inventory')
        counts['half_steps'] += 1
        if leave:
            row = dict(end_ns=u['tick'],left=len(leave),dry=len(leave-positive),
                       water_no_path=len((leave&positive)-local),pairwise_only=len(leave&local))
            need(row['left']==row['dry']+row['water_no_path']+row['pairwise_only'],'partition')
            changes.append(row)
            counts.update({k:v for k,v in row.items() if k!='end_ns'})
        return out,change
    start = counts['half_steps']
    with patch.object(p,'project',observe):
        new,r = model(old,e['kind'],e['request'])
    need(e['kind']=='advance' and not r['rejected'] and counts['half_steps']==start+2
         and canonical(new)==canonical(e['state']) and canonical(r)==canonical(e['receipt']),
         'tail event mismatch')
    counts['windows'] += 1


def scan(root,directory):
    path,w = seal(directory,TRUST)
    m = SeaFront(root,1,cached=False)
    from src.r02_epoch_ledger import canonical
    need(w['windows']==1000 and w['factor']==1 and w['controller']==POLICY,'A1')
    counts,tail = Counter(),Counter()
    lifecycle,changes = {},[]
    mixed = prior = old = first = None
    with closing(ro(path)) as db, Bridge(root).installed():
        for n,(i,h,raw) in enumerate(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')):
            e = json.loads(raw)
            s = e['state']
            need(n==i==e['seq'] and sha256(raw.encode()).hexdigest()==h and e['prior']==prior
                 and s['epoch']==e['epoch'] and s['tick']==e['tick']==s['physical']['tick']
                 and s['tick']==(i-s['epoch'])*NS,'event')
            if not n:
                need(canonical(s)==canonical(m.initial),'origin')
            else:
                d = e['receipt']['selection']
                if d is not None:
                    for (row,col),reason in d['retained']:
                        slot = lifecycle[5*row+col]
                        slot.setdefault('first_request_ms',old['tick']//NS)
                        need(reason=='physical','unexpected inverse')
                        counts['requests'] += 1
                windows = e['receipt'].get('windows',[])
                if first is None and any(c['detached'] for win in windows for c in win['basin']):
                    first = i
                if first is not None:
                    tail_step(m,old,e,tail,changes)
            p = m.coast.current(s)
            local,_ = check_columns(p,s['physical'],s['wet'],s['head_m'])
            counts['checked_states'] += 1
            counts['columns'] += len(p.keys)
            counts['pairwise_extra_columns'] += len(local)-len(s['wet'])
            wet = set(s['wet'])
            for rc in s['mask']:
                pid = rc[0]*5+rc[1]
                group = p.grid.groups[pid]
                tick = s['tick']//NS
                record = lifecycle.setdefault(pid,dict(refined_ms=tick))
                if len({p.area[k] for k in group})!=1:
                    raise ValueError('unequal area')
                x = s['physical']['stocks']
                if any(x[p.grid.index[k]][0]!=x[p.grid.index[group[0]]][0] for k in group[1:]):
                    record.setdefault('first_unequal_water_ms',tick)
                if 0<len(wet.intersection(group))<len(group):
                    counts['mixed_parent_states'] += 1
                    if mixed is None and not s['pending']:
                        reject_mixed(m.coast,s,rc)
                        mixed = dict(seq=i,ms=tick,parent=rc,marine_children=len(wet.intersection(group)),
                                     refused_without_mutation=True)
            old,prior = s,h
    requested = [a for a in lifecycle.values() if 'first_request_ms' in a]
    counts['parents_ever_requested'] = len(requested)
    counts['unequal_before_first_request'] = sum(
        'first_unequal_water_ms' in a and a['first_unequal_water_ms']<a['first_request_ms']
        for a in requested)
    need([i,s['epoch'],s['tick'],h]==w['head'] and not s['pending'] and mixed and first
         and len(lifecycle)==23 and counts['requests']==6736 and first+tail['windows']==i+1
         and seal(directory,TRUST)==(path,w),'end')
    return dict(scope='A1 stored states and exact tail replay only, shared geometry and physics.',
                vertical_slab_check='PASS',head=w['head'],first_mixed_sync=mixed,counts=counts,
                timeline=dict(sorted(lifecycle.items())),tail=tail,first_replayed_seq=first,
                exits=changes,formal='NOT_ADMITTED',independent_physics='NOT_RUN')


if __name__=='__main__':
    print(json.dumps(scan(*[Path(s).resolve() for s in sys.argv[1:]]),sort_keys=True,indent=2))
