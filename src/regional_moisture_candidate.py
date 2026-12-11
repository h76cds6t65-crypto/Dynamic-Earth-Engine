"""M113 offline prescribed transport, finite rain, end-event condensation."""
from math import fsum
from src.natural import need, bounded
from src.catchment_exchange import exchange
from src.moisture_condensation_candidate import adjust, NG, L, T0
from src.solar_thermal_candidate import real

CPV, CPL = 1850., 4180.

def step(parcels, land, links, start, end, *, cached=False):
    need(type(start) is int and type(end) is int and 0 <= start < end, 'interval')
    need(type(parcels) is dict and bool(parcels) and type(land) is dict and bool(land), 'stores')
    need(all(type(k) is str and k for k in (*parcels,*land)), 'store id')
    need(type(links) in (list,tuple), 'links')
    dt=end-start
    stocks={}; coeff={}; info={}; land_energy={}
    for k,row in sorted(land.items()):
        need(type(row) in (list,tuple) and len(row)==2,'land row')
        m,e=row; stocks['l:'+k]=bounded(m); land_energy[k]=real(e,0,1e12,'land sensible')
    for k,row in sorted(parcels.items()):
        need(type(row) in (list,tuple) and len(row)==8,'parcel row')
        v,w,d,t,p,c,target,tau=row
        for m in (v,w,d): bounded(m)
        need(NG<=d<=1000*NG and v*25<=d,'parcel mass domain')
        t=real(t,T0,320,'temperature'); p=real(p,60000,110000,'pressure')
        c=real(c,1000*d/NG,4000*d/NG,'capacity')
        need(type(target) is str and target in land,'rain receiver')
        need(type(tau) is int and tau>=dt,'settling time')
        stocks['v:'+k]=v; stocks['c:'+k]=w
        info[k]=(d,t,p,c,target,tau)
        if cached: coeff[k]=(CPV*(t-T0),CPL*(t-T0))
    edges=[]; sensible={k:[] for k in parcels}; land_add={k:[] for k in land}; energy_rows=[]
    def energy(k,m,phase):
        x=coeff[k][phase] if cached else (CPV,CPL)[phase]*(info[k][1]-T0)
        return x*(m/NG)
    for row in links:
        need(type(row) in (tuple,list) and len(row)==4,'link row')
        id,a,b,m=row
        need(type(id) is str and id and type(a) is str and type(b) is str and a in parcels and b in parcels and a!=b,'vapor link')
        bounded(m); edges.append(('v:'+id,'v:'+a,'v:'+b,m))
        h=energy(a,m,0); sensible[a].append(-h); sensible[b].append(h)
        energy_rows.append(('v:'+id,h,L*(m/NG)))
    for k,(_,_,_,_,target,tau) in info.items():
        m=stocks['c:'+k]*dt//tau
        edges.append(('r:'+k,'c:'+k,'l:'+target,m))
        h=energy(k,m,1); sensible[k].append(-h); land_add[target].append(h)
        energy_rows.append(('r:'+k,h,0.))
    receipt=exchange(stocks,edges,start,end)
    after=receipt['after_ng']; adjusted={}; result={}; final_land={}
    for k,(d,t,p,c,target,tau) in info.items():
        moved_t=t+fsum(sensible[k])/c
        r=adjust(after['v:'+k],after['c:'+k],d,moved_t,p,c,end)
        adjusted[k]=r
        result[k]=(r['vapor_after_ng'],r['cloud_after_ng'],d,r['end_k'],p,c,target,tau)
    for k,e in land_energy.items():
        final_land[k]=(after['l:'+k],real(fsum([e,*land_add[k]]),0,1e12,'land sensible'))
    mass=sum(v[0]+v[1] for v in result.values())+sum(v[0] for v in final_land.values())-sum(stocks.values())
    # Local differences avoid subtracting giant absolute budgets; vapor transport cancels globally.
    residual=fsum([info[k][3]*(result[k][3]-info[k][1]) for k in info]+[L*((sum(v[0] for v in result.values())-sum(stocks['v:'+k] for k in info))/NG)]+[final_land[k][1]-land_energy[k] for k in land])
    need(mass==0 and abs(residual)<=1e-5,'regional conservation')
    return dict(parcels=result,land=final_land,exchange=receipt,adjustment=adjusted,energy_transfers=sorted(energy_rows),water_residual_ng=mass,energy_residual_j=residual)
