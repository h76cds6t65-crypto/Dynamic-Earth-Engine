"""Separation of stair-step geometry and passive advection discretization."""
import json,math,statistics,time
from src import coastal_refinement as c, spatial as s, natural as n, transport_ring as ring
from src.m0 import digest
KG=10**12


def geometry_probe(f, staircase=False):
    n.need(type(f) is int and f in (1,2,4,8),'geometry factor')
    size=5*f;side=1000//f;g=c.cached_geometry(size,size,side);mass=g[-2];dt=g[-1]//4
    base={f'r{i}c{j}':((j//f)*2000+1000 if staircase else 2*j*side+side)-2000 for i in range(size) for j in range(size)}
    sea=s.ocean_mask(base,0,g);w={k:(-z if k in sea else 2000)*mass for k,z in base.items()}
    solid=mass*8//5;bed=dict.fromkeys(base,500*solid);sus=dict.fromkeys(base,0);e=base.copy()
    initial=sum(w.values());initial_solid=sum(bed.values());x=dict(water_ng=w,suspended_ng=sus,sea=sea,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,elevation_mm=e)
    expected=2*side*mass*dt//(8*g[-1]);err=count=0;gross=0;receipts=[]
    for i in range(n.NS//dt):
        before=x['water_ng'];w,ins,outs,moves,rounding=c.relax(e,before,x['sea'],dt,size,size,side)
        if i==0:
            flows={(m['source'],m['destination']):m['amount_ng'] for m in moves}
            for r in range(size):
                for j in range(f+1,size):
                    a,b=f'r{r}c{j}',f'r{r}c{j-1}';q=flows.get((a,b),0)-flows.get((b,a),0);err+=abs(q-expected);count+=1
        bed,sus,rec=c.transport(bed,x['suspended_ng'],before,w,moves,x['sea'],side_mm=side,dt_ns=dt,faces=g[2]);gross+=sum(rec['eroded_ng'].values());e={k:z-500+bed[k]//solid for k,z in base.items()}
        x.update(water_ng=w,suspended_ng=sus,elevation_mm=e);x['sea_in_ng']+=ins;x['sea_out_ng']+=outs;x['sediment_out_ng']+=rec['sediment_out_ng'];coast=s.reconcile(x,0,g)
        n.need(sum(w.values())==initial+x['sea_in_ng']-x['sea_out_ng'],'water balance');n.need(sum(bed.values())+sum(sus.values())+x['sediment_out_ng']==initial_solid,'solid balance')
        receipts.append(digest((moves,rec,coast,rounding)))
    return dict(factor=f,staircase=staircase,initial_water_ng=initial,initial_solid_ng=initial_solid,first_face_relative_l1=err/(count*expected),first_face_count=count,water_out_kg=x['sea_out_ng']/KG,sediment_out_kg=x['sediment_out_ng']/KG,gross_erosion_kg=gross/KG,sea_cells=len(x['sea']),water_residual_ng=sum(w.values())-initial-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(bed.values())+sum(sus.values())+x['sediment_out_ng']-initial_solid,state_hash=digest((x,bed)),receipt_hash=digest(receipts))


def exact_concentration(i,size,t):
    lo=i/size-t;hi=(i+1)/size-t
    return 0.1+0.04*size*(math.cos(2*math.pi*lo)-math.cos(2*math.pi*hi))/(2*math.pi)


def ring_case(size, indexed):
    water=KG//size;flux=water//4
    stock=tuple(round(water*exact_concentration(i,size,0)) for i in range(size))
    t=time.perf_counter();end,history=ring.evolve(stock,water,flux,size,indexed=indexed);seconds=time.perf_counter()-t
    error=sum(abs(v/water-exact_concentration(i,size,0.25)) for i,v in enumerate(end))/size
    return dict(size=size,indexed=indexed,l1=error,initial=sum(stock),final=sum(end),min_ng=min(end),max_ng=max(end),hash=digest((end,history)),seconds=seconds)


def main():
    geo=[geometry_probe(f,stair) for f in (1,2,4,8) for stair in (False,True)]
    runs=[]
    for size in (32,64,128,256):
        a,b=ring_case(size,False),ring_case(size,True);assert a['hash']==b['hash'];runs.append([a,b])
    pairs=[]
    for i in range(5):
        p={str(mode):ring_case(128,mode) for mode in ([False,True] if i%2==0 else [True,False])};assert p['False']['hash']==p['True']['hash'];pairs.append(p)
    errors=[p[0]['l1'] for p in runs]
    print(json.dumps(dict(geometry=geo,ring=runs,ring_gate=all(a>b for a,b in zip(errors,errors[1:])) and errors[-1]<.0015,geometry_gate=all(r['first_face_relative_l1']<=1e-8 for r in geo if not r['staircase']),pairs=pairs,medians={k:statistics.median(p[k]['seconds'] for p in pairs) for k in ('False','True')}),indent=2))
if __name__=='__main__':main()
