# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Read-only 1 ms rectangular subface control. No future or reference input to predict()."""
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from basin_accounts import q, NG
from parallel_replay import ro
from run_basin import LOCAL, MS, LocalBasin, bound, need
from sea_sections import BULK, ORIGINAL
from sea_sources import support

DT = F(1, 1000)
ZERO = (F(),)*3
PAIRS = tuple((a,b) for a in range(25) for b in range(a+1,25)
              if b-a == 5 or (b-a == 1 and b//5 == a//5))
CUT = tuple((b in ORIGINAL)-(a in ORIGINAL) for a,b in PAIRS)
SIGNS = ((-1,1),(1,1),(-1,-1),(1,-1))  # NW NE SW SE


def split(parent, sx, sy):
    """Four equal areas. If the provisional plane touches dry, use the mean."""
    v,px,py,s = parent
    need(min(v,s)>=0 and (v or not (px or py or s)), 'bad parent')
    fallback = abs(sx[0])+abs(sy[0]) >= v
    if fallback:
        sx = sy = ZERO
    out = []
    for east,north in SIGNS:
        row = tuple((a+east*x+north*y)/4
                    for a,x,y in zip(parent[:3],sx,sy,strict=True))
        out.append(row+(s*row[0]/v if v else F(),))
    need(tuple(map(sum,zip(*out)))==parent and min(r[0] for r in out)>=0,
         'parent integral')
    return out, fallback


def slopes(mesh, prev, faces):
    """Accumulate last paid anomalies against homogeneous self flux, in global axes."""
    from src.mixed_hydrostatic_candidate import face_flux
    d = [[list(ZERO),list(ZERO)] for _ in mesh.keys]
    if prev is None:
        need(faces is None, 'origin history')
        return d
    u = [tuple(map(float,row[:3])) for row in prev]
    need(len(faces)==len(mesh.faces),'previous face count')
    if all(not (x or y) for _,x,y in u) and all(not q(l[0]) for _,_,l,_ in faces):
        return d  # a still lake must not respond to pressure roundoff
    for (i,j,length,n),(a,b,left,right) in zip(mesh.faces,faces,strict=True):
        need((i,j)==(a,b) and length==1 and left[0]==right[0], 'coarse face')
        axis = int(bool(n.ny))
        direction = int(n.ny or n.nx)
        for k,paid in ((i,left),(j,right)):
            if k is None:
                need(q(left[0])==0, 'wall')
                continue
            # At the second cell both the outward normal and the flux reverse.
            self_flux = face_flux(u[k],u[k],0.,0.,n,9.81)[0]
            for c in range(3):
                d[k][axis][c] += direction*(DT*F(self_flux[c])-q(paid[c]))
    return d


def patch():
    from src.mixed_exchange_candidate import geometry
    from src.r02_shared_face import prepare, validate
    from src.g1_storage_candidate import Cell
    m = geometry(10,10,500,set())
    need(m.keys==tuple(f'r{r}c{c}' for r in range(10) for c in range(10))
         and set(m.areas)=={.25}, 'quadrant support')
    owner = tuple((r//2)*5+c//2 for r in range(10) for c in range(10))
    plan = prepare(m,tuple(map(str,owner)))
    validate(m,plan)
    need(sorted(i for _,ids in plan.groups for i in ids)==list(range(220)),
         'subface ownership')
    tile = Cell((0,)*4,0,F(1,2))
    need(tile.storage(F(1))==F(1,4), 'flat storage')
    return m,owner


def advance(m, x, bed):
    from src.e018_subcycle import uniform_bed_diagnostic
    from src.r02_nonflat_feedback import audit_sided
    final,log = uniform_bed_diagnostic(m,x,DT,1,bed)
    wall,step,checks = audit_sided(m,log)
    impulse = (0,wall[0]+step[0],wall[1]+step[1],0)
    need(checks==4*len(x) and all(sum(col)-sum(old)==change for col,old,change
         in zip(zip(*final),zip(*x),impulse,strict=True)), 'global balance')
    return log[0][2],log[0][-1]


def opening(model, state):
    c = model.compact.core
    stocks,bed,rain = [],[],[]
    for k,row,(top,sub,_),z,a in zip(model.keys,state['core']['stocks'],
            state['core']['layers'],c.datum,c.area,strict=True):
        v,px,py,s = map(q,row)
        rain.append(F() if k in state['wet'] else a*DT/100000)
        stocks.append((v+rain[-1],px,py,s))
        bed.append(z+sum(BULK[t]*q(w) for t,w in top+sub)/a)
    return stocks,bed,rain


def distribute(total, prior, water):
    """Diagnostic-only parent restriction. Exact ng budgets. No material/bed changes.

    Keep positive transported weights. Remove a surplus proportionally, share a
    deficit by opening water. Round child tracers by largest remainder, with
    stable NW, NE, SW, SE tie order. Never carry rounding into native history.
    """
    need(total>=0 and (total*NG).denominator==1 and len(water)==len(prior)==4
         and min(water)>=0 and min(prior)>=0,'tracer budget')
    if not total:
        return (F(),)*4
    need(sum(water)>0,'dry tracer')
    keep = tuple(t if v else F() for t,v in zip(prior,water))
    have = sum(keep)
    vol = sum(water)
    if have>=total:
        quota = [t*total*NG/have for t in keep]
    else:
        quota = [(t+(total-have)*v/vol)*NG for t,v in zip(keep,water)]
    n = list(map(int,quota))
    left = int(total*NG)-sum(n)
    need(0<=left<4,'apportionment')
    for i in sorted(range(4),key=lambda j:n[j]-quota[j])[:left]:
        n[i]+=1
    need(sum(n)==total*NG and all(abs(a-b)<1 and (v or not a)
         for a,b,v in zip(n,quota,water)), 'child quota')
    return tuple(F(a,NG) for a in n)


class Tracer:
    """A passive diagnostic carried between coarse openings. No feedback to water."""
    def __init__(self,owners):
        self.prev = [F()]*len(owners)
        self.ids = [tuple(i for i,b in enumerate(owners) if b==p) for p in range(25)]
        self.rows = []

    def push(self,m,owners,x,rs,cfl):
        from src.r02_nonflat_feedback import audit_sided
        a = list(x)
        for ids in self.ids:
            weights = distribute(sum(x[i][3] for i in ids),
                                  [self.prev[i] for i in ids],[x[i][0] for i in ids])
            for i,s in zip(ids,weights,strict=True):
                a[i] = (*x[i][:3],s)
        delta = [[F()]*4 for _ in a]
        paid = []
        for i,j,l,r in rs:
            w = l[0]
            k = i if w>=0 else j
            s = w*a[k][3]/a[k][0] if w else F()
            left,right = (*l[:3],s),(*r[:3],s)
            paid.append((i,j,left,right))
            for d in range(4):
                delta[i][d] -= left[d]
                if j is not None:
                    delta[j][d] += right[d]
        b = [tuple(v+t for v,t in zip(row,change)) for row,change in zip(a,delta)]
        audit_sided(m,[(a,b,paid,None,cfl)])
        need(all(z[3]>=0 and (z[0] or not z[3]) for z in b)
             and sum(z[3] for z in b)==sum(z[3] for z in a), 'tracer drift')
        self.prev = [z[3] for z in b]
        self.rows.append(floats(collect(m,owners,paid,2)))


def predict(mesh, groups, child, parents, now, previous, faces, tracer=None):
    """Inputs are the L1 opening, its own preceding payment and static geometry."""
    stocks,bed,_ = now
    d = slopes(mesh,previous,faces)
    columns = [None]*25
    z = [None]*25
    count = 0
    for i,bin_id in enumerate(groups):
        columns[bin_id],limited = split(stocks[i],*d[i])
        z[bin_id] = bed[i]
        count += limited
    x = tuple(columns[b][2*((i//10)%2)+i%2] for i,b in enumerate(parents))
    rs,cfl = advance(child,x,tuple(z[b] for b in parents))
    if tracer is not None:
        tracer.push(child,parents,x,rs,cfl)
    return collect(child,parents,rs,2),count,cfl


def collect(mesh, groups, receipts, f, native=False):
    """Aggregate signed rates integrated over dt by unordered physical interface."""
    totals = {p:[F(),F(),0] for p in PAIRS}
    for face,(i,j,l,r) in zip(mesh.faces,receipts,strict=True):
        need((i,j)==face[:2] and face[2]==1/f and l[0]==r[0] and l[3]==r[3],
             'face identity')
        if j is None:
            need(not (q(l[0]) if native else l[0]) and not (q(l[3]) if native else l[3]),
                 'wall mass')
            # Two corner walls can have the same (i,None). Distinguish their axes.
            tangent = 2 if face[3].nx else 1
            need(not (q(l[tangent]) if native else l[tangent]),'wall direction')
            continue
        a,b = groups[i],groups[j]
        if a==b:
            continue
        sign = 1 if a<b else -1
        out = totals[min(a,b),max(a,b)]
        for col,index in enumerate((0,3)):
            out[col] += sign*(q(l[index]) if native else l[index])
        out[2] += 1
    need(all(n==f for w,s,n in totals.values()), 'missing or duplicate subface')
    return tuple((w,s) for w,s,n in totals.values())


def carriers(groups,prev,faces):
    """Only the four sides crossing the original sea. Keep counterflow separate."""
    stocks = prev[0]
    pool = {g:[F(),F()] for g in groups}
    for g,(v,_,_,s) in zip(groups,stocks,strict=True):
        pool[g][0] += v
        pool[g][1] += s
    # Include zero-water directions so each side's concentration is defined
    # even if it sends water in just one of the two histories.
    parts = {}
    for (a,b),flag in zip(PAIRS,CUT,strict=True):
        if flag:
            for donor,receiver in ((a,b),(b,a)):
                v,s = pool[donor]
                need(v>0 or not s, 'dry parent stock')
                parts[donor,receiver] = [F(),s/v if v else F(),F(),F()]
    for i,j,l,r in faces:
        if j is None or (groups[i],groups[j]) not in parts:
            continue
        w,paid = q(l[0]),q(l[3])
        if not w:
            need(not paid,'sediment without flow')
            continue
        source,sink = (i,j) if w>0 else (j,i)
        v,_,_,s = stocks[source]
        need(v>0 and w*paid>=0, 'suspended donor')
        term = parts[groups[source],groups[sink]]
        term[0] += abs(w)
        term[2] += abs(w)*s/v
        term[3] += abs(paid)
    return parts


def partition(a,b):
    """Exact symmetric product difference plus within-bin variation and settlement."""
    w,c,raw,paid = a
    W,C,other,net = b
    terms = ((W-w)*(C+c)/2, (C-c)*(W+w)/2, (other-W*C)-(raw-w*c),
             (net-other)-(paid-raw))
    need(sum(terms)==net-paid, 'carrier decomposition')
    return terms+(net-paid,)


def explain(left,right):
    keys = ('water','parent_concentration','within_parent','payment','net')
    rows = []
    for x,y in zip(left,right,strict=True):
        need(x.keys()==y.keys() and len(x)==8,'common cut directions')
        parts = []
        for (a,b),old in x.items():
            sign = 1 if b in ORIGINAL else -1
            parts.append(tuple(sign*term for term in partition(old,y[a,b])))
        rows.append(tuple(map(sum,zip(*parts))))
    need(sum(r[-1] for r in rows)*NG==145824549762902-64363412010144,'paid net')
    return {period: {key:math.fsum(float(r[k]) for r in interval)
                     for k,key in enumerate(keys)} for period,interval in
            [('first_half',rows[:500]),('second_half',rows[500:]),('full',rows)]}


def scan(root, item, f):
    pathdir = root/f'L{f}'/'world'
    pin = item['writer']['sha256']
    path,w = bound(pathdir,pin)
    model = LocalBasin(root/'root',f)
    from src.r02_epoch_ledger import canonical
    need(w['steps']==1000 and w['model']==LOCAL and w['factor']==f and
         w['context']==model.context and item['proof']['full_chain']=='PASS', 'source')
    mesh = model.compact.core.surface.mesh
    groups = support(model,f)
    if f==1:
        child,parents = patch()
        tracer = Tracer(parents)
    actual,trial,detail = [],[],[]
    last = prev = None
    max_cfl = limited = 0
    net = [F(),F()]
    with closing(ro(path)) as db:
        for seq,h,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
            e = json.loads(raw)
            s = e['state']
            need(sha256(raw.encode()).hexdigest()==h and e['prior']==last and
                 e['seq']==seq and e['epoch']==0 and s['tick']==e['tick']==seq*MS and
                 s['model']==LOCAL and s['context']==w['context'], 'event identity')
            faces = None
            if seq==0:
                need(canonical(s)==canonical(model.initial), 'origin')
            else:
                tr = e['receipt']['transport']
                need(e['kind']=='advance' and e['request']['dt_ns']==MS and
                     seq==len(actual)+1 and not tr['reset'], 'contiguous history')
                if f==1:
                    need(list(map(q,tr['rain']))==prev[2], 'rain prescription')
                faces = tr['faces']
                row = collect(mesh,groups,faces,f,True)
                net[0] += sum(flag*x[1] for flag,x in zip(CUT,row,strict=True) if flag)
                for name,i,j,_,_,_,amount in tr['solid']:
                    if name.startswith('B:'):
                        net[1] += q(amount)*((groups[j] in ORIGINAL)-(groups[i] in ORIGINAL))
                actual.append(floats(row))
                detail.append(carriers(groups,prev,faces))
            if seq<1000:
                now = opening(model,s)
            if f==1 and seq<1000:
                row,count,cfl = predict(mesh,groups,child,parents,now,prev[0] if prev else None,faces,tracer)
                limited += count
                max_cfl = max(max_cfl,cfl)
                trial.append(floats(row))
            if seq<1000:
                prev = now
            last = h
    need(len(actual)==1000 and [1000,0,10**9,last]==w['head'] and
         bound(pathdir,pin)==(path,w),'history changed')
    need(sum(net)*NG=={1:64363412010144,2:145824549762902}[f],'native solid cut')
    return actual,trial,dict(head=last,solid_ng=int(sum(net)*NG),
                            suspended_ng=int(net[0]*NG),bedload_ng=int(net[1]*NG)),limited,max_cfl,detail,tracer.rows if f==1 else None


def floats(row):
    return tuple((float(w),float(s)) for w,s in row)


def seal(trial):
    need(len(trial)==1000 and all(len(x)==40 for x in trial),'prediction shape')
    return sha256(json.dumps(trial,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def compare(base,trial,target):
    need(len(base)==len(trial)==len(target)==1000, 'duration')
    masks = dict(all=range(40), bin10=[i for i,p in enumerate(PAIRS) if 10 in p],
                 cut=[i for i,c in enumerate(CUT) if c])
    def window(lo,hi):
        def report(keys,k):
            def l1(run):
                return math.fsum(abs(run[t][i][k]-target[t][i][k])
                                 for t in range(lo,hi) for i in keys)
            a,b = l1(base),l1(trial)
            return dict(native=a,trial=b,trial_over_native=b/a if a else None)
        return {name:{kind:report(keys,k) for k,kind in enumerate(('water_m3','suspension_kg'))}
                for name,keys in masks.items()}
    return {name:window(lo,hi) for name,lo,hi in (
        ('first',0,1),('second',1,2),('first_half',0,500),('second_half',500,1000),('full',0,1000))}


def run(root,manifest,pin):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==pin,'manifest')
    items = json.loads(raw)['worlds']
    baseline,trial,a,count,cfl,left,memory = scan(root,items['L1'],1)
    frozen,locked = seal(trial),seal(memory)
    print('L1 prediction SHA-256',frozen,locked,file=sys.stderr,flush=True)
    target,_,b,_,_,right,_ = scan(root,items['L2'],2)
    need(seal(trial)==frozen and seal(memory)==locked,'prediction changed')
    errors = compare(baseline,trial,target)
    better = all(v['trial']<v['native'] for pair in errors['full'].values() for v in pair.values())
    terms = explain(left,right)
    alt = compare(baseline,memory,target)
    need(all(alt[k][p]['water_m3']==errors[k][p]['water_m3']
             for k in alt for p in alt[k]), 'tracer cannot change water')
    use = all(alt['full'][mask]['suspension_kg']['trial']<
              errors['full'][mask]['suspension_kg']['trial'] for mask in ('all','bin10','cut'))
    history = dict(prediction_sha256=locked,
                   suspension_kg={k:{p:r['suspension_kg']['trial'] for p,r in v.items()}
                                  for k,v in alt.items()},
                   improves_over_uniform_concentration='PASS' if use else 'FAIL',
                   balance_and_water_identity='PASS')
    return dict(passive_memory=history,cut_decomposition_kg=terms,scope='Isolated 1 ms flux predictions, no coupled evolution or gate credit',
                L1=a,L2=b,prediction_sha256=frozen,windows=1000,parent_checks=25000,
                child_checks=100000,face_receipts=220000,limited_parents=count,
                max_cfl=cfl,integrals_and_sided_balance='PASS',absolute_errors=errors,
                full_window_improvement='PASS' if better else 'FAIL',formal='NOT_ADMITTED')


if __name__=='__main__':
    _,root,manifest,pin=sys.argv
    print(json.dumps(run(Path(root).resolve(),Path(manifest),pin),indent=2,sort_keys=True))
