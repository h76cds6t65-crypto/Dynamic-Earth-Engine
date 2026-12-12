"""M173: one explicitly declared, wetted synthetic aquifer–inlet contact.
Genesis-only offline experiment; no real geometry, persistent authority or runtime.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from src.m0 import canonical,digest
from src.natural import need,bounded,NS
from src.synthetic_geometry_candidate import declare
from src.aquifer_candidate import step as darcy
from src.aquifer_river_interface import step as contact_step
from src.staged_runoff_candidate import step as runoff_step

SCOPE='ONE_DECLARED_WETTED_SYNTHETIC_CONTACT_NOT_ACTIVATED'
@dataclass(frozen=True)
class HeadDeclaration:
    payload:str
    pin:str

def declare_head(c,s,g,p):
    need(c.runoff.land.domain.world.startswith('m172-m173-'),'new hydraulic genesis')
    geo=declare(c,s,g)
    need(type(p) is dict and set(p)=={'owner','K_nm_s','area_mm2','length_mm','river_area_mm2','river_bed_mm','interface_bottom_mm','interface_top_mm','river_cap_ng'},'hydraulic declaration')
    k=p['owner'];need(k in ('A','B'),'owner')
    i=('A','B').index(k);need(c.enabled[1-i] is False,'one contact only')
    for n in ('K_nm_s','area_mm2','length_mm','river_area_mm2','river_cap_ng'):bounded(p[n])
    need(all(p[n]>0 for n in ('area_mm2','length_mm','river_area_mm2','river_cap_ng')),'positive geometry/capacity')
    need(c.enabled[i] or p['K_nm_s']==0,'closed conductivity')
    for n in ('river_bed_mm','interface_bottom_mm','interface_top_mm'):need(type(p[n]) is int and abs(p[n])<=10**9,'local datum')
    cfg=s['state']['land']['column']['config'];S=bounded(cfg[5][i]);datum=cfg[6][i];cap=bounded(cfg[8][i]);need(S>0 and cap>0,'native storage')
    need(p['interface_top_mm']>p['interface_bottom_mm']>=max(datum,p['river_bed_mm']),'positive wetted band')
    sr=bounded(p['river_area_mm2']*10**6)
    # Shared freshwater density: 1 mm3 = 10^6 ng. River storage derives from declared plan area.
    need(s['state']['river']['inlet']<=p['river_cap_ng'],'genesis river capacity')
    need(F(cap,S)+datum>=p['interface_top_mm'] and F(p['river_cap_ng'],sr)+p['river_bed_mm']>=p['interface_top_mm'],'wetted capacity possible')
    body=dict(scope=SCOPE,geometry_pin=geo.pin,genesis_pin=digest(s),contact=c.identity,domain=c.runoff.land.domain.identity,parameters=p,storage_ng_mm=[S,sr],datum_mm=[datum,p['river_bed_mm']],capacity_ng=[cap,p['river_cap_ng']])
    return HeadDeclaration(canonical(body),digest(body))

def proposal(p,stocks,start,end,*,integer=False):
    """Exact local two-store proposal using M117; stock roles explicit in caller."""
    cfg=p['parameters'];sa,sr=p['storage_ng_mm'];da,dr=p['datum_mm'];ca,cr=p['capacity_ng'];a,r=stocks
    for m,cap in zip(stocks,(ca,cr)):need(bounded(m)<=cap,'start capacity')
    # Fully wetted single interface, no dry-flow or change of support.
    need(a>0 and r>0 and F(a,sa)+da>=cfg['interface_top_mm'] and F(r,sr)+dr>=cfg['interface_top_mm'],'wetted start')
    need(type(start) is int and type(end) is int and 0<end-start<=10**12,'contact interval')
    d=darcy(dict(A=a,B=r,surface=0,pumped=0),[sa,sr],[da,dr],[cfg['K_nm_s'],cfg['area_mm2'],cfg['length_mm']],0,0,start,end,integer=integer)
    after=d['exchange']['after_ng'];a1,r1=after['A'],after['B'];need(a1<=ca and r1<=cr,'end capacity')
    need(a1>0 and r1>0 and F(a1,sa)+da>=cfg['interface_top_mm'] and F(r1,sr)+dr>=cfg['interface_top_mm'],'wetted end')
    return dict(request_ng=a-a1,head_before_mm=d['head_before_mm'],head_after_mm=d['head_after_mm'],alpha=d['alpha'],signed_exact_ng=d['signed_exact_ng'],before_ng=[a,r],after_ng=[a1,r1],scope=SCOPE)

def step(c,s,g,parameters,decl,expected_pin,f,*,integer=False):
    need(type(decl) is HeadDeclaration and decl.pin==expected_pin and decl==declare_head(c,s,g,parameters),'hydraulic declaration/pin')
    need(type(f) is dict and set(f)=={'pin','declaration','runoff','end'},'forcing schema')
    need(f['pin']==digest(s) and f['declaration']==decl.pin,'forcing pin')
    import json
    p=json.loads(decl.payload);k=p['parameters']['owner'];i=('A','B').index(k)
    prior=runoff_step(c.runoff,s['state'],f['runoff']);mid=prior['state'];land=mid['land'];cfg=land['column']['config']
    need([cfg[5][i],cfg[6][i],cfg[8][i]]==[p['storage_ng_mm'][0],p['datum_mm'][0],p['capacity_ng'][0]],'native support changed')
    # No thermal or solute law. M163 validates remaining inherited constraints.
    need(land['land']['heat']==0 and land['land']['tracer']==[0,0],'zero composition only')
    q=proposal(p,[land['water'][k],mid['river']['inlet']],land['tick'],f['end'],integer=integer)
    requests=dict(A=0,B=0);requests[k]=q['request_ng']
    native=contact_step(c,s,dict(contact=c.identity,pin=f['pin'],runoff=f['runoff'],end=f['end'],requests=requests))
    need(native['mid_pin']==digest(mid) and native['runoff_receipt']==prior,'prefix identity')
    out=native['state']['state'];need([out['land']['water'][k],out['river']['inlet']]==q['after_ng'],'native receipt agreement')
    return dict(declaration=decl.pin,proposal=q,native=native,scope=SCOPE)
