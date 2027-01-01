# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A disposable SeaCoast regression. Never schedule a remap in SeaFront's A1 ledger."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from basin_accounts import Cut, payments, stock, q
from coarsen import request
from run_common import need
from sea_front import SeaCoast, NS, inherit
from sea_accounts import micros
from worker import Bridge

MASK = [[0,0],[0,1],[1,0],[1,1]]


def proposal(model,s):
    """Run the existing conservative eligibility check on *current* wet support."""
    patch = model.current(s)
    grid = patch.support(frozenset(s['wet']))
    def current(active):
        need(grid.mask==active,'stale mask')
        return grid
    return request(SimpleNamespace(factor=model.factor,grid=current),s,s['mask'])


def inventory(model,s):
    return stock(model.current(s).keys,{'core':s['physical']})


def check_balance(after,expected,accumulated):
    # Sum absolute deviations so opposite errors cannot cancel across events.
    for i,(observed,target) in enumerate(zip(after,expected,strict=True)):
        accumulated[i] += abs(observed-target)
    need(not any(accumulated),'stock residual')


def audit(model,old,event,residuals):
    new,r = event['state'],event['receipt']
    before,vol = inventory(model,old)
    after,closed = inventory(model,new)
    p = model.current(old)
    wet = set(old['wet'])
    grid = p.support(frozenset(wet))
    need((new['tick'],new['epoch'])==(event['tick'],event['epoch']),'driver clock')
    item = dict(kind=event['kind'],end_ns=new['tick'],cells=len(closed))
    if event['kind']=='remap':
        g = model.current(new).grid
        check_balance(after,before,residuals)
        need(new['tick']==old['tick'] and new['head_m']==old['head_m']
             and new['wet']==inherit(grid,g,wet) and new['epoch']==old['epoch']+1
             and len(r['parents'])*4==r['quadrants_verified'],'remap closure')
        return dict(item,quadrants=r['quadrants_verified'])
    count,patch,nz = Counter(),Counter(),Counter()
    gross = [F()]*5
    opened = set(wet)
    origin = model.current(model.initial).grid
    sea = {origin.parents[k][0] for k in model.initial['wet']}
    fixed = {k for k in p.keys if grid.parents[k][0] in sea}
    expected = list(before)
    peak = 0.
    # SeaCoast lacks the controller field. Give the clock reader a copy only.
    need(set(r)=={'windows','rejected'},'coast receipt')
    r = dict(r,selection=None)
    for end,dt,u,mix in micros(grid,r,old['tick'],patch,count,nz,gross):
        peak = max(peak,u['cfl'])
        rain = list(map(q,u['rain']))
        need(all(v==(0 if k in opened else p.area[k]*dt/10**14)
                 for v,k in zip(rain,p.keys,strict=True)), 'rain')
        payments(p.keys,grid.mesh,u,end,opened,fixed,Cut(),Cut(),vol,rain,grid=grid)
        expected[0] += sum(rain)
        for row in u['impulse']:
            for j,value in enumerate(row):
                expected[3+j] += q(value)
        opened = (opened-set(mix['detached']))|set(mix['joined'])
        debt = {k:v for k,_,_,_,v,_,_ in u['feedback'] if v}
        for k,v in mix['retired'].items():
            need(debt.pop(k,None)==v,'retired debt')
    check_balance(after,expected,residuals)
    need(vol==closed and opened==set(new['wet'])
         and debt==new['physical']['debts'] and new['mask']==old['mask']
         and new['epoch']==old['epoch'] and new['tick']==old['tick']+NS,'advance closure')
    need(count['microsteps']>=2 and count['face_times']==2*count['corrections']>0,
         'subcycle ownership')
    return dict(item,maximum_cfl=peak,microsteps=count['microsteps'],
                subface_times=count['face_times'],corrections=count['corrections'],
                nonzero_water_corrections=nz['water_corrections'],
                nonzero_water=nz['water'],nonzero_suspension=nz['suspended'],
                nonzero_suspended_carbon=nz['suspended_carbon'],nonzero_bed=nz['bed'])


def run(root,*,observe=None):
    model = SeaCoast(root,1,cached=True)
    from src.r02_epoch_ledger import Ledger, pin, token
    from batch_ledger import BatchLedger
    records = []
    residuals = [F() for _ in range(5)]
    with TemporaryDirectory() as tmp, Bridge(root).installed():
        path = Path(tmp)/'control.sqlite'
        with closing(BatchLedger(path,model.initial,model)) as ledger:
            head = token(ledger.genesis())
            for kind,change in [('remap',dict(mask=MASK)),('advance',dict(dt_ns=NS)),
                                ('remap',None),('advance',dict(dt_ns=NS))]:
                old = ledger.verify(head)['state']
                if change is None:
                    body,report = proposal(model,old)
                    need(report==dict(accepted=[[0,0]],retained=[[p,'physical'] for p in MASK[1:]])
                         and body['mask']==MASK[1:],'expected reversible corner')
                    # Bypass the proposal in a negative test. Actual remap must refuse it.
                    try:
                        ledger.commit(head,'remap',dict(opening=pin(old),mask=[]))
                    except ValueError as exc:
                        failure = str(exc)
                        need(failure in ('lossy coarsening: retain fine cells',
                             'nonuniform coastline cannot collapse','integer child capacity'),'unexpected rejection')
                    else:
                        raise AssertionError('lossy coarsening accepted')
                    need(token(ledger.verify(head))==head,'failed remap changed history')
                else:
                    body = dict(opening=pin(old),**change)
                head = ledger.commit(head,kind,body)
                event = ledger.verify(head)
                records.append(audit(model,old,event,residuals))
                if observe is not None:
                    observe(model,old,event)
            need(head[:3]==(4,2,2*NS) and [r['cells'] for r in records]==[53,53,46,46],
                 'endpoint')
            prefix = list(head)
            old = ledger.verify(head)['state']
            head = ledger.advance_many(head,48,NS)
            totals = Counter()
            peak,first = 0.,None
            for seq,raw in ledger.db.execute('SELECT seq,body FROM epoch_events WHERE seq>4 ORDER BY seq'):
                event = json.loads(raw)
                data = audit(model,old,event,residuals)
                if observe is not None:
                    observe(model,old,event)
                old = event['state']
                need(seq==event['seq'] and data['cells']==46 and data['kind']=='advance',
                     'post-merge topology')
                peak = max(peak,data.pop('maximum_cfl'))
                if data['nonzero_suspension'] and first is None:
                    first = data['end_ns']
                totals.update({k:v for k,v in data.items() if k not in ('cells','kind','end_ns')})
            need(head[:3]==(52,2,50*NS) and totals['microsteps']>=96,'50 ms coverage')
        clean = SeaCoast(root,1,cached=False)
        with closing(Ledger(path,clean.initial,clean)) as fresh:
            final = fresh.verify(head)
            need(token(final)==head and fresh.db.execute('pragma integrity_check').fetchall()==[('ok',)]
                 and not fresh.db.execute('pragma foreign_key_check').fetchall(),'reopen')
    return dict(source='SeaCoast f1 native initial state, prescribed four-parent test only',
                initial_cells=25,events=records,decision=report,unsafe_merge_rejected=failure,
                head=list(head),head_at_2ms=prefix,
                additional_2_to_50ms=dict(totals,maximum_cfl=peak,
                                          first_suspension_window_end_ns=first),
                uncached_full_reopen='PASS',water_with_pores_solid_carbon_xy_residuals=[r.numerator for r in residuals],
                actual_front_release=False,energy='NOT_RUN',independent_solver='NOT_RUN',
                formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
