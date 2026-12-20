"""Read-only re-accounting of every time slice. No solver invocation."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
import argparse
import hashlib
import json
import os
from pathlib import Path

from coastal_amr import CoastalAMR,decode
from cycle import PLAN,NS,DB,DRIVER,test_plan
from run_common import sha,need
from parallel_replay import ro


def seam_faces(grid):
    keys = grid.mesh.keys
    return tuple(fi for fi,(i,j,*_) in enumerate(grid.mesh.faces)
                 if j is not None and keys[i].split(':')[0]!=keys[j].split(':')[0])


def audit_leaf(grid,r,interval,seen,seams,patch,total,nonzero,gross):
    from bounded import fraction
    from src.r02_joint_checkpoint import wire
    max_cfl = 0
    reg = r['register']
    need(reg['topology']==grid.identity and len(r['micro'])==2 and
         reg['interval_ns']==interval,'time coverage')
    indices = [row[0] for row in reg['entries']]
    need(len(indices)==len(set(indices)) and set(indices)==grid.interface.keys(),
         'register ownership')
    for part,micro in enumerate(r['micro']):
        total['microsteps'] += 1
        for edge in seams:
            i,j,left,right = micro['faces'][edge]
            need((i,j)==grid.mesh.faces[edge][:2] and left[0]==right[0] and
                 left[3]==right[3],'interpatch face')
            level = 'mixed' if edge in grid.interface else 'fine' if grid.fine[i] else 'coarse'
            patch[level+'_slots'] += 1
            patch[level+'_water_nonzero'] += int(bool(fraction(left[0])))
        max_cfl = max(max_cfl,micro['cfl'])
        need(0<=micro['cfl']<=.2,'macro CFL')
        transfers = {item[0]:item for item in micro['solid']}
        tags = dict(micro['carbon_payments'])
        need(len(transfers)==len(micro['solid']) and len(tags)==len(micro['carbon_payments']),
             'duplicate payment')
        for fi,co,ch,pair,correction in reg['entries']:
            need((co,ch)==grid.interface[fi] and len(pair)==2,'owner or time coverage')
            k = (interval[part],grid.edges[fi])
            need(k not in seen,'duplicate subface')
            seen.add(k)
            i,j,left,right = micro['faces'][fi]
            need((i,j)==grid.mesh.faces[fi][:2] and left[0]==right[0]
                 and left[3]==right[3],'shared face')
            sign = 1 if co==j else -1
            q = [sign*fraction(v) for v in (right if co==j else left)[:3]]
            counts = []
            for family in ('T','B'):
                name = f'{family}:{fi}'
                if name in transfers:
                    _,u,v,_,_,_,paid = transfers[name]
                    need({u,v}=={i,j},'carrier owner')
                    rev = 1 if v==co else -1
                    counts.append((rev*fraction(paid),rev*tags.get(name,0)))
                else:
                    need(name not in tags,'carbon without carrier')
                    counts.append((F(0),0))
            (sand,cs),(bed,cb) = counts
            need(sand==sign*fraction(left[3]) and
                 wire(q+[sand,bed,cs,cb])==pair[part],'actual payment')
            if part:
                need(wire([q[j]-fraction(pair[0][j]) for j in range(3)])==correction,
                     'coarse correction')
                total['corrections'] += 1
                nonzero['water_corrections'] += int(bool(fraction(correction[0])))
            total['face_times'] += 1
            if grid.mesh.keys[co].split(':')[0]!=grid.mesh.keys[ch].split(':')[0]:
                total['patch_boundary_times'] += 1
                nonzero['patch_water'] += int(bool(q[0]))
            for j,(key,value) in enumerate(zip(
                ('water','suspended','bed','suspended_carbon','bed_carbon'),
                (q[0],sand,bed,cs,cb),strict=True)):
                nonzero[key] += int(bool(value))
                gross[j] += abs(value)
    return max_cfl


def pairs(items):
    z = set(map(tuple,items))
    need(len(z)==len(items),'duplicate selection')
    return z


def inspect(root,base,trust,*,live=False):
    meta = base/'writer.json'
    if live:
        from front import Front
        from clock_front import CLOCK,ClockFront,check_tree
        from run_front import bound
        path,w = bound(base,trust)
        callback = (ClockFront if w['controller']==CLOCK else Front)(root,w['factor'])
        model = callback.coast
        selection = Counter()
        pending = False
        released = set()
    else:
        need(sha(meta)==trust,'writer mismatch')
        w = json.loads(meta.read_bytes())
        path = base/DB
        need(w['driver']==DRIVER and w['factor']==1 and w['plan']==test_plan()
             and path.stat().st_size==w['db_bytes'] and sha(path)==w['db_sha256'],
             'driver, schedule or database mismatch')
        callback = model = CoastalAMR(root,1)
    from bounded import fraction,NG,mass
    from src.r02_epoch_ledger import token,canonical,Ledger
    with closing(Ledger(':memory:',callback.initial,callback)) as start:
        genesis = start.genesis()
    total,nonzero = Counter(),Counter()
    remaps = []
    t = epoch = 0
    prior = None
    max_cfl = 0
    gross = [F(0)]*5
    patch,splits = Counter(),[]
    active = []
    with closing(ro(path)) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
             db.execute('pragma foreign_key_check').fetchall()==[],'integrity')
        for pos,(n,h,raw) in enumerate(db.execute('select seq,hash,body from epoch_events order by seq')):
            b = json.loads(raw)
            need(n==pos==b['seq'] and b['prior']==prior and canonical(b)==raw and
                 hashlib.sha256(raw.encode()).hexdigest()==h,'stored event')
            prior = h
            s = b['state']
            r = b['receipt']
            if live and pos:
                decision = r['selection']
                action = b['kind']
                need(s['controller']==w['controller'] and s['pending'] is (action=='remap')
                     and b['request']['opening']==previous_pin,'unbound decision')
                if pending:
                    need(action=='advance' and decision is None,'remap without advance')
                else:
                    need(decision is not None,'missing selection')
                    prior_cells = pairs(active)
                    marks = pairs(decision['marked'])
                    refused = pairs([v for v,_ in decision['deferred']])
                    retained = pairs([v for v,_ in decision['retained']])
                    accepted = pairs(decision['accepted'])
                    need(accepted|retained==prior_cells-marks and not accepted&retained
                         and refused<=marks-prior_cells,'invalid release or deferral')
                    target = (marks-refused)|retained
                    add = target-prior_cells
                    need(target==pairs(s['mask']) and (target!=prior_cells)==(action=='remap'),
                         'selection differs from actual grid')
                    selection['windows'] += 1
                    selection['refinements'] += len(add)
                    selection['reentries'] += len(add&released)
                    selection['releases'] += len(accepted)
                    selection['retained_parent_windows'] += len(retained)
                    selection['deferred_parent_windows'] += len(refused)
                    released.update(accepted)
                pending = action=='remap'
            if pos==0:
                need(b==genesis,'origin')
                grid = model.grid(frozenset())
                seams = seam_faces(grid) if live else ()
            elif b['kind']=='remap':
                need((live or (t in PLAN and s['mask']==PLAN[t])) and r['tick']==t*NS,'remap timing')
                active = s['mask']
                need(b['request']['mask']==active, 'request mask')
                epoch += 1
                new = model.grid(decode(s['mask'],5*model.factor))
                need(grid.identity==r['before'] and new.identity==r['after'],'topology')
                remaps.append(dict(ms=t,cells=[len(grid.fine),len(new.fine)],
                                   old_debts=old_debts,redirected=len(r['feedback']),
                                   quadrants=r['quadrants_verified']))
                if live:
                    remaps[-1].update(signals=decision['signals'],added=len(add),released=len(accepted),retained=len(retained))
                grid = new
                seams = seam_faces(grid) if live else ()
            else:
                need(b['kind']=='advance' and b['request']['dt_ns']==NS,'window')
                if live and w['controller']==CLOCK:
                    intervals = check_tree(t*NS,r)
                    entries = r['windows']
                    if r['rejected']:
                        splits.append(dict(ms=t,rejected=r['rejected'],paid_ns=intervals))
                else:
                    intervals = [[t*NS,t*NS+NS//2,(t+1)*NS]]
                    entries = [r]
                # Contiguous clock coverage lets us discard past subface keys.
                seen = set()
                for interval,entry in zip(intervals,entries,strict=True):
                    max_cfl = max(max_cfl,audit_leaf(grid,entry,interval,seen,seams,patch,
                                                    total,nonzero,gross))
                t += 1
            need(s['mask']==active and s['driver']==DRIVER, 'live mask or driver')
            need(s['tick']==s['physical']['tick']==b['tick']==t*NS and
                 epoch==s['epoch']==b['epoch'],'event clock')
            if live:
                previous_pin = hashlib.sha256(canonical(s).encode()).hexdigest()
            old_debts = len(s['physical']['debts'])
    need(list(token(b))==w['head'] and n==epoch+t and sha(meta)==trust and sha(path)==w['db_sha256'],'terminal')
    if live:
        need(t==w['windows']==selection['windows'] and not pending and epoch==len(remaps)
             and total['microsteps']==2*(t+sum(len(y['rejected']) for y in splits)),'front history')
    else:
        need(n==1003 and epoch==3 and t==1000 and [v['ms'] for v in remaps]==list(PLAN),'schedule')
    state = s['physical']
    x,beds = grid.model.validate(state)
    residuals = (sum(v[0]+bed[2] for v,bed in zip(x,beds,strict=True))-
                 model.base.water0-fraction(state['rain'])-fraction(state['sea_in'])+fraction(state['sea_out']),
                 sum(v[3]+mass(a+b) for v,(a,b,_) in zip(x,beds,strict=True))+
                 fraction(state['solid_out'])-model.base.solid0,
                 sum(map(sum,state['carbon'].values()))+state['carbon_out']-model.base.carbon0)
    need(not any(residuals),'world closure')
    coverage = dict(all_carriers=min(gross)>0, corrections=nonzero['water_corrections']>0,
                    interpatch_water=nonzero['patch_water']>0)
    result = dict(remaps=remaps,counts=dict(total),nonzero=dict(nonzero),max_micro_cfl=max_cfl,
                end_ns=t*NS,residuals=dict(water_m3=0,solid_kg=0,carbon_ng=0),
                export_ng=str(fraction(state['solid_out'])*NG),export_carbon_ng=state['carbon_out'],
                interface_gross=dict(water_m3=float(gross[0]),suspended_kg=float(gross[1]),
                                     bed_kg=float(gross[2]),suspended_carbon_ng=int(gross[3]),
                                     bed_carbon_ng=int(gross[4])),
                scope='f1 prescribed head, scheduled topology, not a cross-resolution result',
                formal='NOT_ADMITTED')
    if live:
        result.update(factor=model.factor,controller=w['controller'],selection=dict(selection),
                      scope='field-driven Fan8, prescribed head, mixed windows only',
                      seam_faces=dict(patch),splits=splits,coverage=coverage,
                      coverage_status='PASS' if all(coverage.values()) else 'FAIL')
    else:
        need(all(coverage.values()),'coverage or closure')
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('digest')
    p.add_argument('--front',action='store_true')
    a = p.parse_args()
    report = inspect(Path(os.environ['M1_ROOT']).resolve(),a.directory,a.digest,live=a.front)
    print(json.dumps(report,sort_keys=True,indent=2))
    if report.get('coverage_status')=='FAIL':
        raise SystemExit('conservation verified, incomplete exchange coverage')
