"""M160: bounded, explicit alternating native water stages, not runtime authority."""
from copy import deepcopy
from src.m0 import digest
from src.natural import need, bounded
from src.local_domain_candidate import Contract, WATER, packet, project
from src.moisture_water_interface import step as air_step
from src.soil_aquifer_interface import step as soil_step
from src.solute_candidate import LAND


def step(c, s, f, *, minimal=False):
    need(type(c) is Contract and type(f) is dict and set(f)=={
        'domain','version','start','air_end','end','pin','evap_rate','energy_nj','donor_k','deficit'}, 'forcing schema')
    def view(state, source):
        if minimal:
            native=project(c,state)[source]
            return native,digest(state),digest(native)
        p=packet(c,state)
        return p['views'][source],p['state_pin'],p['pins'][source]
    a, start_pin, apin=view(s,'M151')
    v,t=s['version'],s['tick'];m,e=bounded(f['air_end']),bounded(f['end']);bounded(v+2)
    need(type(f['domain']) is list and f['domain']==c.domain.identity and type(f['domain'][-1]) is int and type(f['version']) is int and f['version']==v and type(f['start']) is int and f['start']==t and t<m<e and f['pin']==start_pin,'domain/time/version/pin')
    tr=s['land']['tracer'];need(type(tr) is list and len(tr)==2 and all(type(x) is int and x==0 for x in tr),'unsupported tracer transport')
    nu=s['biomass']['nutrient'];need(type(nu) is dict and set(nu)=={'N','P'},'nutrient identity')
    for pools in nu.values():
        need(type(pools) is dict and set(pools)==set(LAND)|{'sorbed','amendment'},'nutrient pools')
        for k in LAND:
            row=pools[k];need(type(row) is list and len(row)==2 and all(type(x) is int and x==0 for x in row),'unsupported nutrient transport')
    g=s['column']['config'][7];need(type(g) is list and len(g)==3 and type(g[0]) is int and g[0]==0,'active Darcy not in scope')
    need(type(f['deficit']) is int,'ponded deficit required')
    af=dict(support=a['support'],version=v,start=t,end=m,state_pin=apin,evap_rate=f['evap_rate'],energy_nj=f['energy_nj'],donor_k=f['donor_k'])
    ar=air_step(a,af);an=ar['state'];mid=deepcopy(s)
    mid.update(version=v+1,tick=m,air=an['parcel'][2:]);mid['water'].update(vapor=an['parcel'][0],cloud=an['parcel'][1],surface=an['surface'][0]);mid['land'].update(heat=an['surface'][1],tracer=list(an['tracer']))
    need(ar['evap_ng']<=s['water']['surface'] and ar['water_residual_ng']==0 and sum(mid['water'].values())==sum(s['water'].values()),'air stage closure')
    b,mid_pin,bpin=view(mid,'M153');bf=dict(support=b['support'],version=v+1,start=m,end=e,pin=bpin,deficit=f['deficit'],recharge=0,pump=0)
    br=soil_step(b,bf);bn=br['state'];q=br['ponded']['accepted_ng']
    need(q==0 or mid['land']['heat']==0,'unsupported nonzero sensible energy during infiltration')
    need(q<=mid['water']['surface'] and br['receipt']['residual_ng']==0,'soil stage donor/closure')
    out=deepcopy(mid);out.update(version=v+2,tick=e);out['water'].update(bn['stocks']);out['column'].update(event=deepcopy(bn['event']),cumulative=bn['cumulative'])
    need(all(out['water'][k]==s['water'][k] for k in ('A','B','pumped')),'unmodeled deep exchange')
    residual=sum(out['water'].values())-sum(s['water'].values());need(residual==0,'canonical closure')
    return dict(state=out,intermediate=mid,start_pin=start_pin,mid_pin=mid_pin,end_pin=digest(out),stages=[dict(source='M151',start=t,end=m,before_version=v,after_version=v+1,native_pin=apin,forcing=af,receipt=ar),dict(source='M153',start=m,end=e,before_version=v+1,after_version=v+2,native_pin=bpin,forcing=bf,receipt=br)],water_residual_ng=residual,scope='SYNTHETIC_NONOVERLAPPING_WATER_ONLY_NOT_ACTIVATED')
