# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Read-only E018 face-energy diagnostics. See SEA_FACE_ENERGY.md for conventions."""
from collections import defaultdict
from fractions import Fraction as F
import json
from math import fsum, isfinite
from pathlib import Path
import sys

from sea_energy import G, RHO, audit, need, q

GRAV = float(G)
DT = F(1,1000)
TOL = 1e-10
COMPONENTS = ('advective','pressure','jump')


def current(left,right,zl,zr,f):
    """Three oriented energy currents per unit width (W/m)."""
    from src.swe_reference_candidate import physical
    from src.swe_topography_candidate import reconstruct
    top = max(zl,zr)

    def state(z,h,x,y):
        h,n,t = reconstruct((h,f.nx*x+f.ny*y,-f.ny*x+f.nx*y),z,top)
        speed = physical(h,n,GRAV)[2]
        u = n/h if h else 0.
        pressure = RHO*GRAV*h*h/2
        energy = RHO*((n*n+t*t)/(2*h) if h else 0.)+RHO*GRAV*h*top+pressure
        return energy*u,pressure*u,energy,speed

    al,pl,el,sl = state(zl,*left)
    ar,pr,er,sr = state(zr,*right)
    return (al+ar)/2,(pl+pr)/2,-max(sl,sr)*(er-el)/2


def weights(state,z):
    h,x,y = state
    u,w = (x/h,y/h) if h else (0.,0.)
    return RHO*(GRAV*(z+h)-(u*u+w*w)/2),RHO*u,RHO*w,GRAV*h*h/2


def work(v,flux,f,s):
    dv,dx,dy,p = v
    return s*fsum((dv*flux[0],dx*flux[1],dy*flux[2],-p*(dx*f.nx+dy*f.ny)))


def temporal(area,wet,delta):
    before,x,y = wet
    after,r,t = (a+b for a,b in zip(wet,delta,strict=True))
    need(before>=0 and after>=0 and (before or not (x or y)) and
         (after or not (r or t)),'invalid dry cell')
    du = float(r/after if after else 0)-float(x/before if before else 0)
    dw = float(t/after if after else 0)-float(y/before if before else 0)
    return RHO*(float(after)*(du**2+dw**2)+GRAV*float(delta[0])**2/float(area))/2


def receipt(actual,expected,scale):
    need(len(actual)==4 and all(q(x)==scale*F(y) for x,y in
                              zip(actual[:3],expected,strict=True)),'E018 sided transfer')


def check_mesh(mesh):
    normals = [[] for _ in mesh.keys]
    for i,j,length,f in mesh.faces:
        need(length>0 and i!=j,'edge')
        normals[i].append((length*f.nx,length*f.ny))
        if j is not None:
            normals[j].append((-length*f.nx,-length*f.ny))
    for row in normals:
        need(row and all(abs(fsum(col))<=1e-13 for col in zip(*row)),'open cell')


def measure(mesh,cells,record,cut,dt=DT,predictor=None,probe=None):
    """Use the actual state for work, the solver predictor for the numerical flux."""
    from src.e018_subcycle import hydro
    from src.mixed_exchange_candidate import ghost
    from src.mixed_hydrostatic_candidate import rates
    need(dt>0 and all(a==F(b) for (a,*_),b in zip(cells,mesh.areas,strict=True)),'geometry')
    scores = defaultdict(list)
    actual = hydro(mesh,[c[2] for c in cells])
    u = actual if predictor is None else predictor
    z = tuple(float(c[1]) for c in cells)
    rate,flux = rates(mesh,u,z,GRAV)
    need(0<=rate*float(dt)==record['cfl']<=.4,'CFL reproduction')
    if probe is not None:
        _,fresh = rates(mesh,actual,z,GRAV)
        frozen = [weights(a,b) for a,b in zip(u,z,strict=True)]
    v = [weights(a,b) for a,b in zip(actual,z,strict=True)]
    if predictor is not None:
        for state,used,level,cell in zip(actual,u,z,cells,strict=True):
            differences = (a-b for a,b in zip(weights(state,level),weights(used,level),strict=True))
            shift = fsum(x*float(y) for x,y in zip(tuple(differences)[:3],cell[3],strict=True))
            scores['frozen_shift'].append(shift)
    local = [[] for _ in cells]
    count = dict(wall=0,interior=0,positive=0,above_tol=0,cut=0)
    worst = (float('-inf'),None)
    for k,(edge,row,saved) in enumerate(zip(mesh.faces,flux,record['faces'],strict=True)):
        i,j,length,f = edge
        need(row[:3]==edge[:3] and tuple(saved[:2])==(i,j),'owner')
        left,right = row[3:]
        scale = F(length)*dt
        receipt(saved[2],left,scale)
        receipt(saved[3],right,scale)
        s = float(scale)
        l,r = u[i],u[j] if j is not None else ghost(u[i],f)
        parts = current(l,r,z[i],z[j] if j is not None else z[i],f)
        flow = s*fsum(parts)
        hl = work(v[i],left,f,s)
        local[i].extend((-flow,flow-hl))
        if j is None:
            need(not any(parts) and not left[0],'wall energy flux')
            rem,kind = -hl,'wall'
        else:
            hr = work(v[j],right,f,s)
            local[j].extend((flow,hr-flow))
            rem,kind = hr-hl,'interior'
            direction = int(j in cut)-int(i in cut)
            if direction:
                count['cut'] += 1
                for key,val in zip(COMPONENTS,parts,strict=True):
                    scores['cut_'+key].append(direction*s*val)
        if probe is not None:
            def defect(w,face):
                return (work(w[j],face[4],f,s) if j is not None else 0.)-work(w[i],face[3],f,s)
            probe(k,rem,defect(frozen,row),defect(v,fresh[k]))
        need(isfinite(rem),'nonfinite')
        scores[kind].append(rem)
        count[kind] += 1
        count['positive'] += rem>0
        count['above_tol'] += rem>TOL
        if rem>worst[0]:
            worst = rem,k
    error = 0.
    for i,(area,_,stock,delta,change) in enumerate(cells):
        time = temporal(area,stock,delta)
        target = float(change)
        gap = abs(fsum([*local[i],time,-target]))
        need(gap<=TOL*max(1.,fsum(map(abs,local[i]))+time+abs(target)),'cell energy')
        error = max(error,gap)
        scores['temporal'].append(time)
        scores['change'].append(target)
        if i in cut:
            scores['cut_change'].append(target)
            scores['cut_defect'].append(fsum(local[i][1::2]))
            scores['cut_temporal'].append(time)
    return dict(count=count,J={k:fsum(items) for k,items in scores.items()},
                error=error,worst=worst)


def totals(rows):
    sums = {k:fsum(r['J'][k] for r in rows) for k in rows[0]['J']}
    counts = {k:sum(r['count'][k] for r in rows) for k in rows[0]['count']}
    peak,step,face = max((r['worst'][0],i,r['worst'][1]) for i,r in enumerate(rows,1))
    return dict(face_counts=counts,J=sums,max_cell_error_J=max(r['error'] for r in rows),
                max_signed_spatial_J=peak,at_step=step,face_index=face,
                positive_steps=sum(row['J']['change']>0 for row in rows))


def run(base,manifest,world):
    rows = []

    def observe(model,cells,r):
        mesh = model.compact.surface.mesh
        if not rows:
            check_mesh(mesh)
        cut = {i for i,key in enumerate(model.keys) if key in model.initial['wet']}
        need(sum(cells[i][0] for i in cut)==3,'cut support')
        rows.append(measure(mesh,cells,r,cut))

    prior = audit(base,manifest,world,observe)
    reference = Path(__file__).resolve().parents[1]/f'sea_energy_{world}.json'
    need(prior==json.loads(reference.read_bytes()),'previous energy audit changed')
    return dict(world=world,head=prior['head'],scope='E018 synchronous surface face stage only',
                unchanged_events=len(rows),prior_audit='PASS',full=totals(rows),
                first_500ms=totals(rows[:500]),formal='NOT_ADMITTED',full_energy='NOT_RUN')


if __name__=='__main__':
    base,manifest,world = sys.argv[1:]
    print(json.dumps(run(Path(base).resolve(),Path(manifest),world),sort_keys=True,indent=2))
