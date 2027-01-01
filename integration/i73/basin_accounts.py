# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Independently sum every committed stock, impulse and shoreline payment.
This receipt scan supplements, and never replaces, full R02 recomputation.
"""
from collections import Counter, defaultdict
from contextlib import closing
from fractions import Fraction as F
import hashlib
import json
import math
import os
from pathlib import Path
import sys

from parallel_replay import ro
from run_basin import bound, MS, MODELS, LOCAL, need

NG = 10**12


def q(raw):
    a,b = raw
    x = F(int(a,16),int(b,16))
    need([hex(x.numerator),hex(x.denominator)]==raw,'wire rational')
    return x


def stock(keys,state):
    """Decode without solver projection. Tags are part of solid, never extra kg."""
    u = state['core']
    total = [F(0)]*5
    volumes = []
    for k,r,(a,b,p) in zip(keys,u['stocks'],u['layers'],strict=True):
        v,x,y,s = map(q,r)
        pore = q(p)
        bed = sum((q(w) for _,w in a+b),F(0))
        cb,cs = u['carbon'][k]
        need(min(v,s,pore,bed)>=0 and (v or not (x or y or s)) and
             type(cb) is type(cs) is int and 0<=cb<=bed*NG and 0<=cs<=s*NG,'stock')
        for i,value in enumerate((v+pore,bed+s,cb+cs,x,y)):
            total[i] += value
        volumes.append(v)
    need(not any(q(u[k]) for k in ('sea_in','sea_out','solid_out'))
         and u['carbon_out']==0,'closed exterior')
    return total,volumes


class Cut:
    def __init__(self):
        self.flux = Counter()
        self.paid = Counter()
        self.directions = defaultdict(set)
        self.first = {}
        self.returned = {}

    def add(self,seq,fi,sign,water,solid,carbon):
        # sign +1 means the left side is marine. Preserve the physical orientation
        # in the reversal test even if the labels on both endpoints swap.
        side = 'out' if water*sign>0 else 'in'
        for field,value in zip(('water_m3','suspended_ng','carbon_ng'),
                               (abs(water),abs(solid),carbon),strict=True):
            if not value:
                continue
            self.flux[side+'_'+field] += value
            self.paid[side+'_'+field] += 1
            self.directions[fi,field].add(1 if water>0 else -1)
            if side=='in':
                self.first.setdefault((fi,field,sign),seq)
            elif (fi,field,sign) in self.first:
                self.returned.setdefault(field,(fi,self.first[fi,field,sign],seq))

    def report(self):
        fields = ('water_m3','suspended_ng','carbon_ng')
        metrics = [side+'_'+k for side in ('in','out') for k in fields]
        both = all(self.paid[k]>0 for k in metrics)
        return dict(gross={k:str(self.flux[k]) for k in metrics},
                    nonzero={k:self.paid[k] for k in metrics},
                    reversing_faces={k:sum(len(v)==2 for (_,field),v in self.directions.items()
                                          if field==k) for k in fields},
                    first_in_then_out_face_ms=self.returned,
                    both_directions='PASS' if both else 'FAIL')


def payments(keys,mesh,r,n,opened,initial,moving,fixed,volumes,rain,*,grid=None):
    need(not r['reset'] and len(r['faces'])==len(mesh.faces),'reset or face coverage')
    carbon = dict(r['carbon_payments'])
    need(len(carbon)==len(r['carbon_payments']),'duplicate carbon')
    pending = {}
    for name,i,j,c,d,_,amount in r['solid']:
        if name.startswith('T:'):
            fi = int(name[2:])
            a,b = mesh.faces[fi][:2]
            value = q(amount)*NG
            need(fi not in pending and (i,j) in ((a,b),(b,a)) and c==d==1 and
                 value.denominator==1 and value>=0,'suspended settlement')
            pending[fi] = int(value)*(1 if i==a else -1)
    outgoing = [F(0)]*len(keys)
    net = list(rain) if grid is not None else None
    seam = 0
    for fi,((i,j,l,right),face) in enumerate(zip(r['faces'],mesh.faces,strict=True)):
        need((i,j)==face[:2] and l[0]==right[0] and l[3]==right[3],'shared face')
        w,solid = q(l[0]),q(l[3])*NG
        tag = carbon.get('T:'+str(fi),0)
        need(solid==pending.pop(fi,0) and (not solid or w*solid>0)
             and type(tag) is int and 0<=tag<=abs(solid),'carrier direction')
        if j is None:
            need(not w and not solid,'wall discharge')
            continue
        if w:
            outgoing[i if w>0 else j] += abs(w)
            if net is not None:
                net[i] -= w
                net[j] += w
        a,b = keys[i],keys[j]
        for mask,cut in ((opened,moving),(initial,fixed)):
            if (a in mask)!=(b in mask):
                # A local face index can be reused after refinement. Compare only
                # the same geometric segment with the same two ordered owners.
                face_id = fi if grid is None else (grid.edges[fi],a,b)
                cut.add(n,face_id,1 if a in mask else -1,w,int(solid),tag)
        if w and (a in opened)!=(b in opened) and a.split(':')[0]!=b.split(':')[0]:
            seam += 1
    need(not pending and all(out<=v+rainfall for out,v,rainfall in
                             zip(outgoing,volumes,rain,strict=True)),'water donor')
    if net is not None:
        # In AMR the next microstep starts before a serialized endpoint exists.
        # Independently reconstruct its surface inventory using paid exchanges.
        for i,((k,values),key) in enumerate(zip(r['local'],keys,strict=True)):
            release,fill = map(q,values[2:4])
            need(k==key and min(release,fill)>=0,'local source')
            volumes[i] += net[i]+release-fill
        need(min(volumes)>=0,'micro inventory')
    return seam


def scan(root,directory,trust):
    path,w = bound(directory,trust)
    m = MODELS[w['model']](root,w['factor'])
    from src.r02_epoch_ledger import canonical,pin
    keys = m.keys
    initial = set(m.initial['wet'])
    opened = initial
    moving,fixed = Cut(),Cut()
    changes = []
    peak = 0
    retired = 0
    maximum_trials = seam = 0
    levels = []
    erosion = deposition = F(0)
    previous = None
    rain_total = F(0)
    friction = []
    count = 0
    with closing(ro(path)) as db:
        for n,h,raw in db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            b = json.loads(raw)
            s = b['state']
            need(n==count==b['seq'] and b['epoch']==0 and b['prior']==previous and
                 s['model']==w['model'] and s['context']==w['context'] and
                 n*MS==b['tick']==s['tick']==s['core']['tick'] and
                 hashlib.sha256(raw.encode()).hexdigest()==h,'event identity')
            count += 1
            previous = h
            live = set(s['wet'])
            levels.append(float(q(s['head_m'])))
            totals,v = stock(keys,s)
            if not n:
                need(canonical(s)==canonical(m.initial),'wrong physical origin')
                start = totals[:]
                impulse = [F(0),F(0)]
            else:
                need(b['kind']=='advance' and b['request']==dict(opening=prev_state,dt_ns=MS),
                     'clock request')
                r,mix = b['receipt']['transport'],b['receipt']['basin']
                need(math.isfinite(r['cfl']) and 0<=r['cfl']<=.4,'CFL')
                peak = max(peak,r['cfl'])
                rain = list(map(q,r['rain']))
                need(all(a==(F(0) if k in opened else m.area[k]/10**8)
                         for k,a in zip(keys,rain,strict=True)),'rain or mask')
                rain_total += sum(rain)
                seam += payments(keys,m.compact.surface.mesh,r,n,opened,initial,moving,fixed,old_v,rain)
                for row in r['impulse']:
                    for j,z in enumerate(row):
                        impulse[j] += q(z)
                for name,*_,amt in r['solid']:
                    if name.startswith('E:'):
                        erosion += q(amt)
                    elif name.startswith('D:'):
                        deposition += q(amt)
                loss = [q(row[2]) for row in r['friction']]
                need(len(loss)==len(keys) and min(loss)>=0,'friction energy')
                friction.append(math.fsum(map(float,loss)))
                if opened!=live:
                    changes.append([n,len(opened-live),len(live-opened),len(live)])
                debts = {key:rem for key,_,_,_,rem,_,_ in r['feedback'] if rem}
                active = s['core']['debts']
                need(active.keys().isdisjoint(mix['retired']) and
                     debts==active|mix['retired'],'retired debt')
                retired += len(mix['retired'])
                if w['model']==LOCAL:
                    need(mix['joined']==sorted(live-opened) and
                         mix['detached']==sorted(opened-live),'membership')
                else:
                    maximum_trials = max(maximum_trials,mix['trials'])
                    deltas = [list(map(q,d)) for _,d,_ in mix['shifts']]
                    need([k for k,_,_ in mix['shifts']]==[k for k in keys if k in live]
                         and not sum(t for _,_,t in mix['shifts']),'mix support or tags')
                    dw,dx,dy,ds,dp = (sum(col) for col in zip(*deltas,strict=True))
                    need(not any((dw+dp,dx,dy,ds)),'mix budget')
                    before,after,ideal,limit = map(q,mix['kinetic_J'])
                    need(0<=ideal<=after<=ideal+limit and before>=0,'mix energy')
            need(q(s['core']['rain'])==rain_total and
                 totals==[start[0]+rain_total,*start[1:3],*impulse],'global inventory or impulse')
            opened,old_v,prev_state = live,v,pin(s)
    need([n,0,n*MS,previous]==w['head'] and bound(directory,trust)==(path,w),
         'terminal or archive changed')
    return dict(model=w['model'],factor=w['factor'],steps=n,area_m2=str(sum(m.area.values())),
                cells=len(keys),initial_water_m3=str(start[0]),rain_m3=str(rain_total),
                changes_ms_left_joined_total=changes,marine_cells=[len(initial),len(live)],
                retired_debt_keys=retired,max_trial_count=maximum_trials,
                mean_level_m=dict(first=levels[0],last=levels[-1],maximum=max(levels),
                                  decreases=sum(a>b for a,b in zip(levels,levels[1:]))),
                erosion_kg=str(erosion),deposition_kg=str(deposition),
                cutoff='opening masks, actual shared face payments, no membership or pool shifts',
                moving=moving.report(),initial_cut=fixed.report(),wet_seam_face_steps=seam,
                max_cfl=peak,friction_loss_J=math.fsum(friction),
                exact_residuals=dict(water_with_pores_m3=0,solid_kg=0,carbon_ng=0,
                                     momentum_x_with_impulses=0,momentum_y_with_impulses=0),
                full_energy='NOT_RUN',coverage='uniform grid only',formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(scan(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[1]),sys.argv[2]),
                     indent=2,sort_keys=True))
