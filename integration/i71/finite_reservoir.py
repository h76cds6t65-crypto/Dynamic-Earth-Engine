"""Finite external reservoir for original I65 prescribed-head core, new genesis only.
No dynamic shoreline, ocean mixing or head adjustment. Insufficient opening
water refuses the atomic transition; no same-step credit from returns.
"""
from fractions import Fraction as F
from copy import deepcopy
from src.r02_epoch_ledger import pin
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.coast_mixed_support import NG, require
MODEL='i71-finite-prescribed-head-reservoir-v1'

def exact(raw):
    q=fraction(raw)
    require(wire(q)==raw,'noncanonical reservoir fraction')
    return q

def flux(core,old,new,receipt):
    expected={k for k,s in zip(core.keys,core.sea,strict=True) if s}
    seen=set();wi=wo=solid=F(0);carbon=0
    for k,raw,tag in receipt['reset']:
        require(k in expected and k not in seen and len(raw)==3,'reset identity')
        seen.add(k);sw,pw,ss=map(exact,raw);delta=sw+pw
        require(ss>=0 and type(tag) is int and 0<=tag<=ss*NG,'reset carrier')
        wi+=max(delta,0);wo+=max(-delta,0);solid+=ss;carbon+=tag
    require(seen==expected,'reset coverage')
    require(wi==exact(new['sea_in'])-exact(old['sea_in']) and wo==exact(new['sea_out'])-exact(old['sea_out']) and solid==exact(new['solid_out'])-exact(old['solid_out']) and carbon==new['carbon_out']-old['carbon_out'],'reset/cumulative ledger')
    return wi,wo,solid,carbon

class FiniteReservoir:
    def __init__(self,core,water,solid=F(0),carbon=0):
        require(type(water) is F and water>=0 and type(solid) is F and solid>=0 and type(carbon) is int and 0<=carbon<=solid*NG,'initial reservoir inventory')
        self.core=core;self.water0=water;self.solid0=solid;self.carbon0=carbon
        require(core.initial['tick']==0 and all(exact(core.initial[k])==0 for k in ('sea_in','sea_out','solid_out')) and core.initial['carbon_out']==0,'new genesis only')
        self.context=pin([MODEL,core.initial['context'],wire((water,solid)),carbon])
        self.initial=dict(model=MODEL,context=self.context,tick=0,core=deepcopy(core.initial),ocean=dict(water_m3=wire(water),solid_kg=wire(solid),carbon_ng=carbon))
        self.validate(self.initial)
    def validate(self,s):
        require(type(s) is dict and set(s)==set(self.initial) and s['model']==MODEL and s['context']==self.context and type(s['tick']) is int and s['tick']==s['core']['tick'],'reservoir state identity')
        c=s['core'];self.core.validate(c);o=s['ocean'];require(type(o) is dict and set(o)=={'water_m3','solid_kg','carbon_ng'},'reservoir fields')
        w,ss=exact(o['water_m3']),exact(o['solid_kg']);tag=o['carbon_ng']
        require(w>=0 and ss>=0 and type(tag) is int and 0<=tag<=ss*NG,'reservoir nonnegative/carrier')
        require(w==self.water0+exact(c['sea_out'])-exact(c['sea_in']) and ss==self.solid0+exact(c['solid_out']) and tag==self.carbon0+c['carbon_out'],'reservoir ledger')
        return w,ss,tag
    def __call__(self,s,kind,q):
        require(kind=='advance' and type(q) is dict and set(q)=={'opening','dt_ns'} and q['opening']==pin(s),'reservoir request')
        w,ss,tag=self.validate(s);old=s['core'];new,r=self.core(deepcopy(old),kind,dict(opening=pin(old),dt_ns=q['dt_ns']))
        wi,wo,sed,carbon=flux(self.core,old,new,r)
        require(wi<=w,'insufficient opening ocean water; prescribed head infeasible')
        n=dict(s,tick=new['tick'],core=new,ocean=dict(water_m3=wire(w-wi+wo),solid_kg=wire(ss+sed),carbon_ng=tag+carbon));self.validate(n)
        return n,dict(core=r,ocean=dict(water_in_m3=wire(wi),water_out_m3=wire(wo),solid_to_ocean_kg=wire(sed),carbon_to_ocean_ng=carbon))
