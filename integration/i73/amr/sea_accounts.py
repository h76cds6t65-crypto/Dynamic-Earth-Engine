# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Audit the free Fan8 coast from recorded payments. No physics replay here."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

from basin_accounts import stock,q,Cut,payments
from clock_front import check_tree
from inventory import audit_leaf,seam_faces,pairs
from parallel_replay import ro
from run_sea_front import seal,SeaFront,NS,POLICY,need
from sea_front import inherit


def micros(grid,r,t,patch,total,nonzero,gross):
    if not grid.mask:
        need(set(r)=={'selection','uniform','basin'} and 0<=r['uniform']['cfl']<=.4,
             'uniform receipt')
        total['uniform_steps'] += 1
        yield t+NS,NS,r['uniform'],r['basin']
        return
    total['splits'] += len(r['rejected'])
    seen = set()
    seams = seam_faces(grid)
    for interval,leaf in zip(check_tree(t,r),r['windows'],strict=True):
        audit_leaf(grid,leaf,interval,seen,seams,patch,total,nonzero,gross)
        for start,end,u,mix in zip(interval[:-1],interval[1:],leaf['micro'],leaf['basin'],strict=True):
            yield end,end-start,u,mix


def selection(old,s,decision,counts):
    prior,after = pairs(old['mask']),pairs(s['mask'])
    if old['pending']:
        need(decision is None and not s['pending'] and after==prior,'pending selection')
        return
    marked = pairs(decision['marked'])
    deferred = pairs([v for v,_ in decision['deferred']])
    kept = pairs([v for v,_ in decision['retained']])
    accepted = pairs(decision['accepted'])
    need((accepted|kept)==prior-marked and not accepted&kept and deferred<=marked-prior and
         after==(marked-deferred)|kept and (prior!=after)==s['pending'],'mesh selection')
    counts.update(windows=1,refined=len(after-prior),released=len(accepted),
                  retained_parent_windows=len(kept),deferred_parent_windows=len(deferred))


def scan(root,directory,trust):
    path,w = seal(directory,trust)
    m = SeaFront(root,w['factor'])
    from src.r02_epoch_ledger import pin,canonical
    origin = m.coast.current(m.initial).grid
    marine = {origin.parents[k][0] for k in m.initial['wet']}
    moving,fixed = Cut(),Cut()
    patch,total,nonzero,choices = (Counter() for _ in range(4))
    gross = [F(0)]*5
    impulse = [F(0),F(0)]
    rain = erosion = deposition = F(0)
    peak = 0
    changes,remaps,friction = [],[],[]
    prior = None
    with closing(ro(path)) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
             not db.execute('pragma foreign_key_check').fetchall(),'integrity')
        for idx,(n,h,raw) in enumerate(db.execute('select seq,hash,body from epoch_events order by seq')):
            b = json.loads(raw)
            s,r = b['state'],b['receipt']
            need(n==idx==b['seq'] and prior==b['prior'] and b['epoch']==s['epoch'] and
                 b['tick']==s['tick']==s['physical']['tick']==(idx-s['epoch'])*NS and
                 s['controller']==POLICY and s['pending'] is (b['kind']=='remap') and
                 sha256(raw.encode()).hexdigest()==h,'event binding')
            prior = h
            p = m.coast.current(s)
            wet = set(s['wet'])
            need(wet<=p.area.keys() and sum(p.area.values())==25,'shore or area')
            balance,volumes = stock(p.keys,dict(core=s['physical']))
            if not n:
                need(canonical(s)==canonical(m.initial),'origin')
                start = balance[:]
                impulse[:] = start[3:]
            else:
                need(b['request']['opening']==pin(old),'opening')
                selection(old,s,r['selection'],choices)
                opened = set(old['wet'])
                grid = last.support(frozenset(opened))
                if b['kind']=='remap':
                    new = p.support(frozenset(wet))
                    need(s['epoch']==old['epoch']+1 and s['tick']==r['tick']==old['tick'] and
                         s['mask']==b['request']['mask'] and grid.identity==r['before'] and
                         new.identity==r['after'] and s['wet']==inherit(grid,new,opened) and
                         len(r['parents'])*4==r['quadrants_verified'] and
                         s['head_m']==old['head_m'] and balance==previous,'remap')
                    remaps.append(dict(ms=s['tick']//NS,cells=[len(last.keys),len(p.keys)],
                                       quadrants=r['quadrants_verified']))
                else:
                    need(b['kind']=='advance' and b['request']['dt_ns']==NS and
                         old['epoch']==s['epoch'] and s['mask']==old['mask'],'time step')
                    initial = {k for k in p.keys if grid.parents[k][0] in marine}
                    for end,dt,u,mix in micros(grid,r,old['tick'],patch,total,nonzero,gross):
                        peak = max(peak,u['cfl'])
                        a = list(map(q,u['rain']))
                        need(all(v==(0 if k in opened else p.area[k]*dt/10**14)
                                 for v,k in zip(a,p.keys,strict=True)),'micro rain')
                        rain += sum(a)
                        total['moving_shore_patch_payments'] += payments(
                            p.keys,grid.mesh,u,end,opened,initial,moving,fixed,prior_v,a,grid=grid)
                        for row in u['impulse']:
                            for j,v in enumerate(row):
                                impulse[j] += q(v)
                        for name,*_,amount in u['solid']:
                            if name.startswith('E:'):
                                erosion += q(amount)
                            elif name.startswith('D:'):
                                deposition += q(amount)
                        loss = [q(row[2]) for row in u['friction']]
                        need(len(loss)==len(p.keys) and min(loss)>=0,'friction')
                        friction.append(math.fsum(map(float,loss)))
                        leave,join = set(mix['detached']),set(mix['joined'])
                        need(leave<=opened and join<=p.area.keys()-opened and
                             sorted(leave)==mix['detached'] and sorted(join)==mix['joined'],'wet transition')
                        opened = (opened-leave)|join
                        if leave or join:
                            changes.append([end,len(leave),len(join),len(opened)])
                        debts = {k:rem for k,_,_,_,rem,_,_ in u['feedback'] if rem}
                        for k,v in mix['retired'].items():
                            need(debts.pop(k,None)==v,'retired feedback')
                        total['retired_debt_keys'] += len(mix['retired'])
                    need(prior_v==volumes and opened==wet and debts==s['physical']['debts'],
                         'subcycle endpoint')
            need(q(s['physical']['rain'])==rain and
                 balance==[start[0]+rain,*start[1:3],*impulse],'global closure')
            old,last,previous,prior_v = s,p,balance,volumes
    need(not s['pending'] and len(remaps)==s['epoch'] and choices['windows']==w['windows']
         and [idx,s['epoch'],s['tick'],prior]==w['head'] and seal(directory,trust)==(path,w),'terminal')

    def report(cut):
        result = cut.report()
        result['first_in_then_out_segment_ns'] = result.pop('first_in_then_out_face_ms')
        return result
    return dict(controller=POLICY,factor=w['factor'],windows=w['windows'],end_ns=s['tick'],
                remaps=remaps,selection=choices,counts=total,seams=patch,nonzero=nonzero,
                changes_ns_left_joined_total=changes,final_cells=len(p.keys),final_marine=len(wet),
                initial_water_m3=str(start[0]),rain_m3=str(rain),max_cfl=peak,
                erosion_kg=str(erosion),deposition_kg=str(deposition),friction_loss_J=math.fsum(friction),
                moving=report(moving),initial_cut=report(fixed),
                gross_interface=dict(zip(('water_m3','suspended_kg','bed_kg','suspended_tag_ng',
                                          'bed_tag_ng'),map(str,gross),strict=True)),
                exact_residuals=dict(water_with_pores_m3=0,solid_kg=0,carbon_ng=0,
                                     momentum_x_with_impulses=0,momentum_y_with_impulses=0),
                full_energy='NOT_RUN',independent_solver='NOT_RUN',formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(scan(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[1]),sys.argv[2]),
                     indent=2,sort_keys=True))
