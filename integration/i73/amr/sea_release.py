# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Recompute every synchronized A1 decision. Never run the physical writer."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys

from parallel_replay import ro
from run_sea_front import seal, SeaFront, POLICY, NS, need
from sea_accounts import selection, pairs

REASONS = ('physical','internal remainder','local remainder','shared remainder')


def unequal(grid,u,parent):
    """Report necessary equality failures, not sufficient conditions for release."""
    group = grid.groups[parent]
    need(len(group)==8 and len({grid.parents[k][1] for k in group})==1,'equal Fan8')
    ids = [grid.index[k] for k in group]
    out = []
    for data,fields in ((u['stocks'],('water','east','north','suspension')),
                        (u['layers'],('active_layer','substrate','pore'))):
        for j,field in enumerate(fields):
            if any(data[i][j]!=data[ids[0]][j] for i in ids[1:]):
                out.append(field)
    return out


def classify(model,s,d,total,indices):
    marked = pairs(d['marked'])
    active = pairs(s['mask'])
    accepted = pairs(d['accepted'])
    why = {tuple(p):reason for p,reason in d['retained']}
    need(len(why)==len(d['retained']) and set(why.values())<=set(REASONS)
         and not accepted.intersection(why) and (set(why)|accepted)==active-marked,
         'eligibility')
    total.update(active=len(active),protected=len(active & marked),
                 requested=len(active-marked),accepted=len(accepted))
    total.update(why.values())
    grid = model.coast.current(s).grid
    for rc,reason in why.items():
        pid = rc[0]*5+rc[1]
        by = indices.setdefault(pid,Counter())
        by[reason] += 1
        if reason=='physical':
            diff = unequal(grid,s['physical'],pid)
            # Carbon uses integer apportionment, so raw inequality alone is inconclusive.
            total.update(diff or ['other_physical'])
            total['momentum_either'] += int('east' in diff or 'north' in diff)
            total['any_extensive'] += int(bool(diff))


def scan(root,directory,trust):
    path,w = seal(directory,trust)
    need(w['windows']==1000 and w['factor']==1 and w['controller']==POLICY,'full A1 required')
    model = SeaFront(root,1,cached=True)
    from src.r02_epoch_ledger import canonical
    choices = Counter()
    periods = [Counter(),Counter()]
    by = {}
    last = old = None
    pending = 0
    with closing(ro(path)) as db:
        for n,(seq,h,raw) in enumerate(db.execute('select seq,hash,body from epoch_events order by seq')):
            e = json.loads(raw)
            s = e['state']
            need(seq==n==e['seq'] and e['prior']==last and sha256(raw.encode()).hexdigest()==h
                 and e['epoch']==s['epoch'] and e['tick']==s['tick']==s['physical']['tick']==(n-e['epoch'])*NS
                 and s['controller']==POLICY and s['pending'] is (e['kind']=='remap'),'link')
            if not n:
                need(canonical(s)==canonical(model.initial),'origin')
            else:
                kind,request,_,decision = model.plan(old)
                need(kind==e['kind'] and canonical(request)==canonical(e['request'])
                     and canonical(decision)==canonical(e['receipt']['selection']),'selection mismatch')
                selection(old,s,decision,choices)
                if old['pending']:
                    pending += 1
                else:
                    classify(model,old,decision,periods[int(old['tick']>=500*NS)],by)
            last,old = h,s
    all_counts = periods[0].copy()
    all_counts.update(periods[1])
    need([n,s['epoch'],s['tick'],last]==w['head'] and not s['pending']
         and n==choices['windows']+pending and choices['windows']==1000
         and pending==s['epoch'] and seal(directory,trust)==(path,w),'endpoint')
    need(all_counts['active']==all_counts['protected']+all_counts['requested']
         and all_counts['requested']==choices['retained_parent_windows']+choices['released']
         and all_counts['accepted']==choices['released']
         and sum(all_counts[r] for r in REASONS)==choices['retained_parent_windows'],'account')
    return dict(scope='A1 original physical states. Selection replay only, counts in parent-windows.',
                head=w['head'],choices=choices,paired_advances=pending,full=all_counts,
                first_half=periods[0],second_half=periods[1],refused_by_parent=dict(sorted(by.items())),
                selection_replay='PASS',formal='NOT_ADMITTED')


if __name__=='__main__':
    _,root,directory,trust = sys.argv
    print(json.dumps(scan(Path(root).resolve(),Path(directory).resolve(),trust),indent=2,sort_keys=True))
