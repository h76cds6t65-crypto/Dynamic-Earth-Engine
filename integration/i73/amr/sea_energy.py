# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Read-only resolved free surface mechanical energy. No independent physics or energy gate."""
from collections import defaultdict
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from math import fsum, isfinite
from pathlib import Path
import sys

from basin_accounts import q
from parallel_replay import ro
from restore_sea import coverage
from run_basin import LOCAL, MS, LocalBasin, bound, need
from sea_sections import BULK

RHO = 1000
G = F(981,100)
PIN = '0ec3838a881909e30c14dca3a470c79b0514ff2844c1b9ec3b3ca43458639539'
FIELDS = ('rain','shared','sided','wall','drag','bed_shift','pores','rounding')


def velocity(v,x,y):
    need(v>=0 and (v or not (x or y)),'dry momentum')
    return (x/v,y/v) if v else (F(),F())


def mechanical(stock,z,a):
    v,x,y = stock
    u,w = velocity(v,x,y)
    need(a>0,'area')
    return RHO*((u*x+w*y)/2+G*v*(z+v/(2*a)))


def gradient(before,after,z,a):
    """Exact secant for the simultaneous change in V, V*u and V*v over a fixed bed."""
    u,w = velocity(*before)
    r,s = velocity(*after)
    return (RHO*(G*(z+(before[0]+after[0])/(2*a))-(u*r+w*s)/2),
            RHO*(u+r)/2,RHO*(w+s)/2)


def bed(row,datum,area):
    bulk = F()
    for mat,raw in row[0]+row[1]:
        need(type(mat) is int and 0<=mat<len(BULK),'material')
        bulk += BULK[mat]*q(raw)
    return datum+bulk/area


def transport(mesh,faces,n):
    # Combine both sides of each interior impulse before measuring its effect.
    # Shared is antisymmetric. The two half-differences have the same sign.
    delta = [[F(),F(),F()] for _ in range(n)]
    side = [[F(),F()] for _ in range(n)]
    wall = [[F(),F()] for _ in range(n)]
    outgoing = [F() for _ in range(n)]
    for edge,(i,j,l,r) in zip(mesh.faces,faces,strict=True):
        need((i,j)==edge[:2] and l[0]==r[0] and l[3]==r[3],'face identity')
        v,x,y = map(q,l[:3])
        delta[i][0] -= v
        delta[i][1] -= x
        delta[i][2] -= y
        if j is None:
            need(not v and not q(l[3]),'exterior')
            wall[i][0] -= x
            wall[i][1] -= y
            continue
        outgoing[i if v>0 else j] += abs(v)
        delta[j][0] += v
        for k,left in enumerate((x,y)):
            right = q(r[k+1])
            delta[j][k+1] += right
            correction = (right-left)/2
            side[i][k] += correction
            side[j][k] += correction
    return delta,side,wall,outgoing


def row_terms(a,z,z1,initial,final,rain,delta,side,wall,local,drag,rounding):
    v,x,y = initial
    e0 = mechanical(initial,z,a)
    wet = v+rain,x,y
    e1 = mechanical(wet,z,a)
    paid = tuple(b+d for b,d in zip(wet,delta,strict=True))
    e2 = mechanical(paid,z,a)
    dv,dx,dy = gradient(wet,paid,z,a)
    shared = (dv*delta[0]+dx*(delta[1]-side[0]-wall[0])
              +dy*(delta[2]-side[1]-wall[1]))
    sided = dx*side[0]+dy*side[1]
    boundary = dx*wall[0]+dy*wall[1]
    need(e2-e1==shared+sided+boundary,'face work')
    factor,change,loss = drag
    scale = q(factor)
    damped = paid[0],paid[1]*scale,paid[2]*scale
    need(0<=scale<=1 and [damped[j]-paid[j] for j in (1,2)]==list(map(q,change)),'drag impulse')
    e3 = mechanical(damped,z,a)
    need(e2-e3==q(loss)>=0,'drag energy')
    release,fill,dz = map(q,local[2:])
    available = damped[0]+release
    need(release>=0 and 0<=fill<=available and z1-z==dz,'bed or pore')
    e4 = mechanical(damped,z1,a)
    keep = 1-fill/available if available else F()
    absorbed = available-fill,damped[1]*keep,damped[2]*keep
    e5 = mechanical(absorbed,z1,a)
    need(absorbed[0]==final[0] and [final[j]-absorbed[j] for j in (1,2)]==
         list(map(q,rounding)),'water or momentum')
    e6 = mechanical(final,z1,a)
    changes = (e1-e0,shared,sided,boundary,e3-e2,e4-e3,e5-e4,e6-e5)
    need(sum(changes)==e6-e0,'cell energy decomposition')
    return changes,(e0,e6)


def step(model,old,new,r,observer=None):
    cells = []
    start,end = old['core'],new['core']
    wet = set(old['wet'])
    n = len(model.keys)
    need(not r['reset'] and 0<=r['cfl']<=0.4,'configuration')
    delta,side,wall,outgoing = transport(model.compact.surface.mesh,r['faces'],n)
    sums = defaultdict(list)
    for i,(key,d,raw,close,b,b1,fall,loc,drag,rounding) in enumerate(zip(
            model.keys,model.compact.datum,start['stocks'],end['stocks'],start['layers'],end['layers'],
            r['rain'],r['local'],r['friction'],r['rounding'],strict=True)):
        a = model.area[key]
        initial,final = tuple(map(q,raw[:3])),tuple(map(q,close[:3]))
        rain = q(fall)
        need(rain==(0 if key in wet else a/10**8) and outgoing[i]<=initial[0]+rain,'rain or donor')
        need(loc[0]==key and q(b1[2])-q(b[2])==q(loc[1][3])-q(loc[1][2]),'pore inventory')
        z = bed(b,d,a)
        changes,(first,last) = row_terms(a,z,bed(b1,d,a),initial,final,rain,
                                        delta[i],side[i],wall[i],loc[1],drag,rounding)
        if observer is not None:
            stock = (initial[0]+rain,*initial[1:])
            cells.append((a,z,stock,tuple(delta[i]),sum(changes[1:4])))
        for name,value in zip(FIELDS,changes,strict=True):
            sums[name].append(float(value))
        sums['opening'].append(float(first))
        sums['closing'].append(float(last))
    if observer is not None:
        observer(model,tuple(cells),r)
    return {name:fsum(items) for name,items in sums.items()}


def summary(steps):
    first,last = steps[0]['opening'],steps[-1]['closing']
    need(all(a['closing']==b['opening'] for a,b in zip(steps,steps[1:])),'energy chain')
    parts = {k:fsum(row[k] for row in steps) for k in FIELDS}
    need(all(map(isfinite,parts.values())),'nonfinite report')
    return dict(opening_J=first,closing_J=last,change_J=last-first,terms_J=parts,
                reported_sum_difference_J=fsum([last,-first,*(-x for x in parts.values())]),
                face_stage_J=fsum(parts[k] for k in ('shared','sided','wall')),
                positive_face_steps=sum(fsum(row[k] for k in ('shared','sided','wall'))>0
                                        for row in steps))


def audit(base,manifest,world,observer=None):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==PIN and world in ('L1','L2'),'source')
    doc = json.loads(raw)
    coverage(doc)
    rec = doc['worlds'][world]
    folder = base/world
    trust = rec['writer']['sha256']
    directory = folder/'world'
    path,w = bound(directory,trust)
    report = (folder/'proof'/'inventory.json').read_bytes()
    need(sha256(report).hexdigest()==rec['inventory_sha256'],'inventory pin')
    inventory = json.loads(report)
    model = LocalBasin(base/'root',int(world[1]))
    from src.r02_epoch_ledger import canonical,pin
    need(w==rec['world'] and w['steps']==1000 and w['model']==LOCAL and w['context']==model.context
         and w['head']==rec['proof']['head'] and rec['proof']['full_chain']=='PASS','world')
    prev = old = None
    steps = []
    with closing(ro(path)) as db:
        for i,(n,h,body) in enumerate(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')):
            e = json.loads(body)
            s = e['state']
            need(i==n==e['seq'] and e['prior']==prev and e['epoch']==0
                 and e['tick']==s['tick']==s['core']['tick']==i*MS and s['model']==LOCAL
                 and s['context']==model.context and sha256(body.encode()).hexdigest()==h,'event')
            if not i:
                need(canonical(s)==canonical(model.initial),'origin')
            else:
                need(e['kind']=='advance' and e['request']==dict(opening=pin(old),dt_ns=MS),'request')
                steps.append(step(model,old,s,e['receipt']['transport'],observer))
                if observer is not None:
                    need(canonical(e)==body,'event changed during audit')
            prev,old = h,s
    need([i,0,i*MS,h]==w['head'] and len(steps)==1000 and bound(directory,trust)==(path,w),'seal')
    total = summary(steps)
    need(-total['terms_J']['drag']==inventory['friction_loss_J'],'prior friction sum')
    return dict(world=world,scope='Resolved surface water only. Diagnostic decomposition, not physical closure.',
                head=w['head'],cell_steps=len(model.keys)*len(steps),native_frictions_exact='PASS',
                checks='exact rational per cell, binary64 fsum summaries',full=total,
                first_500ms=summary(steps[:500]),last_500ms=summary(steps[500:]),
                full_energy='NOT_RUN',formal='NOT_ADMITTED')


if __name__=='__main__':
    base,manifest,world = sys.argv[1:]
    print(json.dumps(audit(Path(base).resolve(),Path(manifest),world),sort_keys=True,indent=2))
