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


def inspect(root,base,trust):
    meta = base/'writer.json'
    need(sha(meta)==trust,'writer mismatch')
    w = json.loads(meta.read_bytes())
    path = base/DB
    need(w['driver']==DRIVER and w['factor']==1 and w['plan']==test_plan()
         and path.stat().st_size==w['db_bytes'] and sha(path)==w['db_sha256'],
         'driver, schedule or database mismatch')
    model = CoastalAMR(root,1)
    from bounded import fraction,NG,mass
    from src.r02_joint_checkpoint import wire
    from src.r02_epoch_ledger import token,canonical,Ledger
    with closing(Ledger(':memory:',model.initial,model)) as start:
        genesis = start.genesis()
    total,nonzero = Counter(),Counter()
    remaps = []
    t = epoch = 0
    prior = None
    max_cfl = 0
    gross = [F(0)]*5
    seen = set()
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
            if pos==0:
                need(b==genesis,'origin')
                grid = model.grid(frozenset())
            elif b['kind']=='remap':
                need(t in PLAN and s['mask']==PLAN[t] and r['tick']==t*NS,'remap timing')
                active = PLAN[t]
                need(b['request']['mask']==active, 'request mask')
                epoch += 1
                new = model.grid(decode(s['mask'],5))
                need(grid.identity==r['before'] and new.identity==r['after'],'topology')
                remaps.append(dict(ms=t,cells=[len(grid.fine),len(new.fine)],
                                   old_debts=old_debts,redirected=len(r['feedback']),
                                   quadrants=r['quadrants_verified']))
                grid = new
            else:
                need(b['kind']=='advance' and b['request']['dt_ns']==NS,'window')
                reg = r['register']
                need(reg['topology']==grid.identity and len(r['micro'])==2 and
                     reg['interval_ns']==[t*NS,t*NS+NS//2,(t+1)*NS],'time coverage')
                indices = [row[0] for row in reg['entries']]
                need(len(indices)==len(set(indices)) and set(indices)==grid.interface.keys(),
                     'register ownership')
                for part,micro in enumerate(r['micro']):
                    total['microsteps'] += 1
                    max_cfl = max(max_cfl,micro['cfl'])
                    need(0<=micro['cfl']<=.2,'macro CFL')
                    transfers = {item[0]:item for item in micro['solid']}
                    tags = dict(micro['carbon_payments'])
                    need(len(transfers)==len(micro['solid']) and len(tags)==len(micro['carbon_payments']),
                         'duplicate payment')
                    for fi,co,ch,pair,correction in reg['entries']:
                        need((co,ch)==grid.interface[fi] and len(pair)==2,'owner or time coverage')
                        k = (t,part,grid.edges[fi])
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
                t += 1
            need(s['mask']==active and s['driver']==DRIVER, 'live mask or driver')
            need(s['tick']==s['physical']['tick']==b['tick']==t*NS and
                 epoch==s['epoch']==b['epoch'],'event clock')
            old_debts = len(s['physical']['debts'])
    need(list(token(b))==w['head'] and n==1003 and epoch==3 and t==1000 and
         [v['ms'] for v in remaps]==list(PLAN) and sha(meta)==trust and sha(path)==w['db_sha256'],'terminal')
    state = s['physical']
    x,beds = grid.model.validate(state)
    residuals = (sum(v[0]+bed[2] for v,bed in zip(x,beds,strict=True))-
                 model.base.water0-fraction(state['rain'])-fraction(state['sea_in'])+fraction(state['sea_out']),
                 sum(v[3]+mass(a+b) for v,(a,b,_) in zip(x,beds,strict=True))+
                 fraction(state['solid_out'])-model.base.solid0,
                 sum(map(sum,state['carbon'].values()))+state['carbon_out']-model.base.carbon0)
    need(not any(residuals) and min(gross)>0 and nonzero['water_corrections']>0 and
         nonzero['patch_water']>0,'coverage or closure')
    return dict(remaps=remaps,counts=dict(total),nonzero=dict(nonzero),max_micro_cfl=max_cfl,
                end_ns=t*NS,residuals=dict(water_m3=0,solid_kg=0,carbon_ng=0),
                export_ng=str(fraction(state['solid_out'])*NG),export_carbon_ng=state['carbon_out'],
                interface_gross=dict(water_m3=float(gross[0]),suspended_kg=float(gross[1]),
                                     bed_kg=float(gross[2]),suspended_carbon_ng=int(gross[3]),
                                     bed_carbon_ng=int(gross[4])),
                scope='f1 prescribed head, scheduled topology, not a cross-resolution result',
                formal='NOT_ADMITTED')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('digest')
    a = p.parse_args()
    print(json.dumps(inspect(Path(os.environ['M1_ROOT']).resolve(),a.directory,a.digest),
                     sort_keys=True,indent=2))
