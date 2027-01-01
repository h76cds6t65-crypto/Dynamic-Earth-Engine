# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Replay accepted mixed windows of the pre-existing 50 ms disposable control."""
from collections import defaultdict
from fractions import Fraction as F
import json
from math import fsum
from pathlib import Path
import sys

from sea_energy import bed, gradient, mechanical, need, q, transport
from sea_face_energy import TOL, check_mesh, measure, totals
from sea_front import window
import sea_release_cycle


def columns(grid,core):
    for a,d,b,x in zip(grid.model.area,grid.model.datum,core['layers'],core['stocks'],strict=True):
        yield a,bed(b,d,a),tuple(map(q,x[:3]))


def grouped(model,state):
    grid = model.current(state).grid
    energy = defaultdict(F)
    for key,(a,z,x) in zip(grid.mesh.keys,columns(grid,state['physical']),strict=True):
        energy[grid.parents[key][0]] += mechanical(x,z,a)
    return dict(energy)


def cells_for(grid,core,r):
    delta,_,_,outgoing = transport(grid.mesh,r['faces'],len(grid.mesh.keys))
    cells = []
    for (a,z,(v,x,y)),rain,d,gross in zip(columns(grid,core),r['rain'],delta,outgoing,strict=True):
        before = (v+q(rain),x,y)
        need(gross<=before[0],'mixed donor')
        after = tuple(b+t for b,t in zip(before,d,strict=True))
        change = mechanical(after,z,a)-mechanical(before,z,a)
        cells.append((a,z,before,tuple(d),change))
    return cells


def correction_work(grid,cells,register,faces):
    # Coarse provisional update uses first-half transfers on the interface.
    # All other faces pay their second-half transfers directly.
    entries = {fi:(co,ch,pair,correction) for fi,co,ch,pair,correction in register}
    need(len(entries)==len(register) and entries.keys()==grid.interface.keys(),'register set')
    provisional = [[F()]*3 for _ in cells]
    corr = [[F()]*3 for _ in cells]
    for fi,(i,j,left,right) in enumerate(faces):
        for index,side,sign in ((i,left,-1),(j,right,1)):
            if index is None or grid.fine[index]:
                continue
            paid = tuple(sign*q(x) for x in side[:3])
            if fi in entries:
                co,ch,pair,values = entries[fi]
                need(index==co and (co,ch)==grid.interface[fi] and
                     paid==tuple(map(q,pair[1][:3])),'orientation')
                paid = tuple(map(q,pair[0][:3]))
                for k,value in enumerate(values):
                    corr[co][k] += q(value)
            for k,value in enumerate(paid):
                provisional[index][k] += value
    result = defaultdict(F)
    for i,(a,z,x,d,de) in enumerate(cells):
        if grid.fine[i]:
            continue
        need(tuple(p+c for p,c in zip(provisional[i],corr[i],strict=True))==d,'register closure')
        y = tuple(v+t for v,t in zip(x,d,strict=True))
        weight = gradient(x,y,z,a)
        before,fix = [sum(x*y for x,y in zip(weight,vec,strict=True)) for vec in (provisional[i],corr[i])]
        need(before+fix==de,'coarse energy')
        for key,value in [('provisional',before),('correction',fix),('coarse_actual',de),
                          ('absolute_cell_correction',abs(fix))]:
            result[key] += value
    return {k:float(v) for k,v in result.items()}


class Trace:
    def __init__(self):
        self.parts = ([],[])
        self.corrections = []
        self.remaps = []
        self.entries = 0
        self.excess = []
        self.levels = defaultdict(int)
        self.pairs = []


    def compare(self,grid,start,k,actual,predicted,fresh,first):
        i,j = grid.mesh.faces[k][:2]
        level = ('wall' if j is None else 'mixed' if k in grid.interface
                 else 'fine' if grid.fine[i] else 'coarse')
        # Pair only the same face within this one accepted predictor interval.
        pair = first+actual
        if pair>TOL:
            self.pairs.append(dict(start_ns=start,face=k,level=level,first_J=first,
                                   second_J=actual,combined_J=pair))
        if actual>TOL:
            self.levels[level] += 1
            self.excess.append(dict(start_ns=start,face=k,level=level,
                                    left=grid.mesh.keys[i],right=None if j is None else grid.mesh.keys[j],
                                    actual_J=actual,predictor_J=predicted,synchronous_J=fresh))

    def diagnostic(self):
        rows = self.excess
        return dict(by_face_type=dict(self.levels),above_threshold_J=TOL,
                    paired_above=len(self.pairs),
                    paired_peak=max(self.pairs,key=lambda x:x['combined_J'],default=None),
                    paired_first=next(iter(self.pairs),None),
                    positive_sum_J=fsum(x['actual_J'] for x in rows),
                    predictor_above=sum(x['predictor_J']>TOL for x in rows),
                    synchronous_above=sum(x['synchronous_J']>TOL for x in rows),
                    first=rows[0] if rows else None,
                    peak=max(rows,key=lambda x:x['actual_J'],default=None))

    def __call__(self,model,old,event):
        from src.e018_subcycle import hydro
        from src.r02_epoch_ledger import canonical
        new = event['state']
        if event['kind']=='remap':
            left,right = grouped(model,old),grouped(model,new)
            need(left==right and len(left)==25,'remap energy')
            self.remaps.append(dict(seq=event['seq'],parents=len(left),surface_change_J=0))
            return
        patch = model.current(old)
        state = patch.pack(old['physical'],old['wet'],old['head_m'])
        start = model.current(model.initial).grid
        sea = {start.parents[key][0] for key in model.initial['wet']}
        for leaf in event['receipt']['windows']:
            lo,mid,hi = leaf['register']['interval_ns']
            need(state['tick']==lo and hi-mid==mid-lo>0,'interval')
            buffers = []
            opening = {}

            def capture(grid,u,r,frozen):
                cells = cells_for(grid,u,r)
                actual = hydro(grid.mesh,[c[2] for c in cells])
                if not buffers:
                    need(actual==frozen,'first substep')
                    check_mesh(grid.mesh)
                predicted = tuple(a if fine else b for a,b,fine in zip(actual,frozen,grid.fine,strict=True))
                cut = {i for i,k in enumerate(grid.mesh.keys) if grid.parents[k][0] in sea}
                need(sum(cells[i][0] for i in cut)==3,'cut area')
                def probe(k,actual,predictor,fresh):
                    if not buffers:
                        need(k not in opening,'duplicate first face')
                        opening[k] = actual
                    else:
                        need(k in opening and grid is buffers[0][0],'unmatched face')
                        self.compare(grid,mid,k,actual,predictor,fresh,opening.pop(k))
                row = measure(grid.mesh,cells,r,cut,F(mid-lo,10**9),predicted,probe)
                buffers.append((grid,cells,row))

            state,repeated = window(patch,state,hi-lo,observe=capture)
            need(not opening and len(buffers)==2 and canonical(leaf)==canonical(repeated),'window receipt')
            for part,(_,_,row) in enumerate(buffers):
                self.parts[part].append(row)
            grid,cells,_ = buffers[1]
            register = leaf['register']['entries']
            self.entries += len(register)
            self.corrections.append(correction_work(grid,cells,register,leaf['micro'][1]['faces']))
        need(canonical(state)==canonical(patch.pack(new['physical'],new['wet'],new['head_m'])),'end state')


def run(root):
    trace = Trace()
    prior = sea_release_cycle.run(root,observe=trace)
    path = Path(__file__).resolve().parents[1]/'sea_release_cycle_results.json'
    need(prior==json.loads(path.read_bytes()),'control drift')
    need(len(trace.remaps)==2 and len(trace.corrections)==50 and trace.entries==596,'coverage')
    second = totals(trace.parts[1])
    need(len(trace.excess)==second['face_counts']['above_tol'],'diagnostic coverage')
    return dict(scope='SeaCoast 50 ms prescribed reversible control, not A1',
                head=prior['head'],unchanged_control='PASS',uncached_reopen=prior['uncached_full_reopen'],
                remaps=trace.remaps,windows=len(trace.corrections),register_entries=trace.entries,
                first=totals(trace.parts[0]),second=second,second_excess=trace.diagnostic(),
                second_coarse_J={k:fsum(r[k] for r in trace.corrections) for k in trace.corrections[0]},
                full_energy='NOT_RUN',formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
