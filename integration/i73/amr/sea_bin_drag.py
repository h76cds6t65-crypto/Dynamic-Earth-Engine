# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Offline bin-10 controls on paid histories. No new history and no changed coefficient.

Reproduce each native factor, compare with the same friction routine operating
on a single square metre, and price only the next face at 2 ms. No settlement.
"""
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

from sea_bin_flux import scan, stencil, q, bound, need, ro, LocalBasin, MS
from restore_sea import coverage
from sea_sections import BULK

DT = F(1, 1000)
SIDES = 'NESW'


def groups(samples, factor):
    """Return actual subcells and one integral stock of the same physical bin per step."""
    n = factor**2
    for rows in samples:
        need(len(rows)==n and len({r[0] for r in rows})==n, 'support')
        for i,v,x,y,damping in rows:
            need(v>=0 and (v or not (x or y)) and 0<=damping<=1, 'stock')
            yield (v,x,y,F()), F(1,n)
        yield tuple(sum((p[k] for p in rows),F()) for k in (1,2,3))+(F(),), F(1)


def check_drag(samples, balance, factor):
    from friction import friction
    need(len(samples)==len(balance)==1000, 'windows')
    stocks,area=zip(*groups(samples,factor))
    _,receipts=friction(stocks,area,DT)
    stride=factor**2+1
    results=[]
    for t,(actual,totals) in enumerate(zip(samples,balance,strict=True)):
        part=receipts[t*stride:(t+1)*stride]
        need(tuple(p[0] for p in part[:-1])==tuple(p[4] for p in actual),'factor mismatch')
        native=tuple(sum(r[1][k] for r in part[:-1]) for k in (0,1))
        need(native==(totals['drag',1],totals['drag',2]),'impulse mismatch')
        merged=part[-1][1]
        results.append((native,merged))
    first=stocks[stride-1]
    heights=[v*factor**2 for _,v,*_ in samples[0]]
    discharge=[y*factor**2 for _,_,_,y,_ in samples[0]]
    report=dict(native_factors=len(samples)*factor**2,
                active_y_cells_at_1ms=sum(x!=0 for x in discharge),
                total_pre_drag_m3_m4s=list(map(float,first[:3])),
                depth_range_m=list(map(float,(min(heights),max(heights)))),
                qy_range_m2_s=list(map(float,(min(discharge),max(discharge)))),
                aggregate_factor=float(receipts[stride-1][0]))
    return results,receipts[stride-1][0],report


def read_two(path):
    with closing(ro(path)) as db:
        data=db.execute('select seq,body,hash from epoch_events where seq in (1,2) order by seq').fetchall()
    need(len(data)==2,'missing events')
    events=[]
    for k,(n,raw,h) in enumerate(data,1):
        e=json.loads(raw)
        need(e['seq']==n==k and e['tick']==k*MS and e['epoch']==0 and
             sha256(raw.encode()).hexdigest()==h,'second-step identity')
        events.append(e)
    need(events[1]['prior']==data[0][2],'second-step link')
    return events


def price(model,events,samples,factor,merged):
    """Only bin 10's damping factor changes in the drag control.

    Keep the original fill, material, incoming rain, mesh, neighbours and clock.
    For the spatial controls use mean depth and/or mean discharge inside
    this bin at the face evaluation. Neither calculation produces a world state.
    """
    from bounded import round_momentum
    from src.mixed_hydrostatic_candidate import face_flux
    core=model.compact.core
    cells,edges=stencil(model,factor)
    previous=events[0]['state']['core']
    step=events[0]['receipt']['transport']
    tr=events[1]['receipt']['transport']
    pred={i:(v,x,y,d) for i,v,x,y,d in samples}
    need(set(pred)==cells,'first-step support')
    area=F(1,factor**2)
    native,drag,bed={},{},{}
    ids={j for _,a,b,*_ in edges for j in (a,b) if j is not None}
    for i in ids:
        vol,mx,my=map(q,previous['stocks'][i][:3])
        h=(vol+q(tr['rain'][i]))/area
        native[i]=(h,mx/area,my/area)
        top,sub,_=previous['layers'][i]
        bed[i]=float(core.datum[i]+sum(BULK[k]*q(m) for k,m in top+sub)/area)
        drag[i]=native[i]
        if i in cells:
            v,x,y,d=pred[i]
            released,filled=map(q,step['local'][i][1][2:4])
            need(v+released-filled==vol and vol>0,'opening depth')
            ratio=vol/(v+released)
            def applied(mult):
                return (round_momentum(x*mult*ratio),round_momentum(y*mult*ratio))
            need(applied(d)==(mx,my),'native rounding')
            ux,uy=applied(merged)
            drag[i]=(h,ux/area,uy/area)
    mean=tuple(sum(native[i][k] for i in cells)*area for k in range(3))
    smooth={i:mean if i in cells else u for i,u in native.items()}
    depth={i:(smooth[i][0],u[1],u[2]) for i,u in native.items()}
    flow={i:(u[0],smooth[i][1],smooth[i][2]) for i,u in native.items()}

    def flux(hydro,verify):
        by_side=dict.fromkeys(SIDES,F())
        for fi,i,j,inside,_,side in edges:
            if not side:
                continue
            left,right=tr['faces'][fi][2:]
            if j is None:
                need(side=='W' and q(left[0])==q(right[0])==0,'wall flow')
                continue
            _,_,length,normal=core.surface.mesh.faces[fi]
            l,r,_=face_flux(tuple(map(float,hydro[i])),tuple(map(float,hydro[j])),
                            bed[i],bed[j],normal,9.81)
            if verify:
                for calculated,paid in ((l,left),(r,right)):
                    need(tuple(F(v)*F(length)*DT for v in calculated)==tuple(map(q,paid[:3])),
                         'boundary water or momentum')
            by_side[side]+=F(l[0])*F(length)*DT*(1 if inside else -1)
        return by_side
    return dict(native=flux(native,True),common_factor=flux(drag,False),
                mean_depth=flux(depth,False),mean_discharge=flux(flow,False),
                uniform_bin=flux(smooth,False))


def compare_pair(coarse,fine):
    def window(t0,t1):
        def delta(idx,k):
            return sum(fine[0][i][idx][k]-coarse[0][i][idx][k] for i in range(t0,t1))
        a=[delta(0,k) for k in range(2)]
        b=[delta(1,k) for k in range(2)]
        return dict(native_drag_m4_s=list(map(float,a)),mean_stock_drag_m4_s=list(map(float,b)),
                    difference_m4_s=[float(x-y) for x,y in zip(a,b)],
                    native_closing_q_m2_s=[float(fine[2][t1-1]['closing',k]-coarse[2][t1-1]['closing',k])
                                           for k in (1,2)])
    diffs={m:{s:fine[1][m][s]-coarse[1][m][s] for s in SIDES} for m in fine[1]}
    scale=sum(map(abs,diffs['native'].values()))
    effects={m:float(sum(abs(row[s]-diffs['native'][s]) for s in SIDES)/scale) if scale else None
             for m,row in diffs.items() if m!='native'}
    remaining={m:float(sum(map(abs,row.values()))/scale) if scale else None
               for m,row in diffs.items() if m!='native'}
    return dict(step_1=window(0,1),first_half=window(0,500),
                second_half=window(500,1000),full=window(0,1000),
                step_2_outward_m3={m:{s:float(x) for s,x in row.items()} for m,row in diffs.items()},
                step_2_abs_change_ratio=effects,step_2_abs_remaining_ratio=remaining)


def run(base,manifest,pin,fine,writer):
    raw=manifest.read_bytes()
    need(sha256(raw).hexdigest()==pin,'manifest')
    doc=json.loads(raw)
    need('L4' in coverage(doc),'original recovery set')
    details,runs={},{}
    reference=None
    for factor in (1,2,4):
        key='L'+str(factor)
        rec=doc['worlds'][key]
        path,trust=(fine,writer) if factor==4 else (base/key/'world',rec['writer']['sha256'])
        file,w=bound(path,trust)
        if factor==4:
            seq,epoch,tick,digest=rec['world']['head']
            with closing(ro(file)) as db:
                row=db.execute('select hash,body from epoch_events where seq=?',(seq,)).fetchone()
                need(row and sha256(row[1].encode()).hexdigest()==row[0]==digest and
                     json.loads(row[1])['tick']==tick and epoch==0,'fine ancestor')
        else:
            need(w==rec['world'] and rec['proof']['full_chain']=='PASS','stored origin')
        samples=[]
        balance=scan(base,path,trust,factor,samples.append)
        drag,damping,details[key]=check_drag(samples,balance,factor)
        model=LocalBasin(base/'root',factor)
        # Establish equality before interpreting a first-step damping difference.
        totals=tuple(sum(r[k] for r in samples[0]) for k in (1,2,3))
        if reference is None:
            reference=totals
        need(totals==reference,'different post-face integrals')
        parents=model.compact.core.surface.mapping['parents']
        rows=sorted({(parents[model.keys[i]][0]//(5*factor))%factor
                     for i,v,x,y,d in samples[0] if y})
        details[key]['active_y_rows_from_north']=rows
        quotes=price(model,read_two(file),samples[0],factor,damping)
        need(all(quotes['native'][s]==balance[1]['out_'+s] for s in SIDES),'direction')
        need(bound(path,trust)==(file,w),'changed history')
        runs[factor]=(drag,quotes,balance)
    return dict(formal='NOT_ADMITTED',scope='Offline single-face evaluations at 2 ms. No control trajectory.',
                bin=10,area_m2=1,windows=1000,exact_factors=21000,step_1_equal_pre_drag='PASS',step_2_paid_faces='PASS',
                first_step=details,L2_minus_L1=compare_pair(runs[1],runs[2]),
                L4_minus_L2=compare_pair(runs[2],runs[4]))


if __name__=='__main__':
    _,base,m,pin,fine,writer=sys.argv
    print(json.dumps(run(Path(base).resolve(),Path(m),pin,Path(fine).resolve(),writer),
                     indent=2,sort_keys=True,allow_nan=False))
