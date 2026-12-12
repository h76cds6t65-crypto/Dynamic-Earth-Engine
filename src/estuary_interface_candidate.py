"""M155: isolated staged M108 outlet -> M130/M140 known-basis receipt."""
from dataclasses import dataclass
from src.m0 import digest
from src.natural import need, bounded
from src.river_network_candidate import RiverPlan
from src.ocean_layers_candidate import FIELDS as CARRIER
from src.ocean_dissolved_candidate import FIELDS as TRACE, step as ocean_step

CONTEXT=('world','frame','grid','version','boundary','clock','river_support','ocean_support')
BASIS={'water_ng':'freshwater_mass_ng','salt_ng':'bulk_salt_mass_ng','heat_nj':'ideal_common_reference_nj',
       'dic_pmol_c':'pmol_carbon_DIC','alkalinity_peq':'peq_nonnegative_alkalinity',
       'o2_pmol':'pmol_O2','nitrate_pmol':'pmol_NO3','phosphate_pmol':'pmol_PO4'}
FIELDS=CARRIER+TRACE

def context_key(context):
    need(type(context) is dict and set(context)==set(CONTEXT),'context fields')
    need(all(type(context[k]) is str and bool(context[k]) for k in CONTEXT),'context values')
    need(context['river_support']!=context['ocean_support'],'distinct stock supports')
    return tuple(context[k] for k in CONTEXT)

def stock_row(row,fields):
    need(type(row) is dict and set(row)==set(fields),'all known stock fields required')
    return {k:bounded(row[k]) for k in fields}

@dataclass(frozen=True,slots=True,init=False)
class PreparedOutlet:
    context:tuple
    outlet:str
    tick:int
    water:tuple
    route_pin:str
    def __init__(self, rows, prior_stocks, prior_receipt, outlet, classification, context):
        ck=context_key(context)
        plan=RiverPlan(rows)
        need(type(outlet) is str and outlet in plan.nodes and outlet not in {a for a,_,_ in plan.arcs},'terminal outlet required')
        need(classification=='SEA_OUTLET','explicit sea outlet required')
        need(type(prior_receipt) is dict and 'start_ns' in prior_receipt and 'end_ns' in prior_receipt,'routing receipt')
        r=plan.step(prior_stocks,prior_receipt['start_ns'],prior_receipt['end_ns'])
        need(digest(r)==digest(prior_receipt) and r==prior_receipt,'routing receipt mismatch')
        pin=digest({'context':dict(zip(CONTEXT,ck)),'outlet':outlet,'classification':classification,
                    'nodes':plan.nodes,'arcs':plan.arcs,'receipt':r})
        object.__setattr__(self,'context',ck);object.__setattr__(self,'outlet',outlet)
        object.__setattr__(self,'tick',r['end_ns']);object.__setattr__(self,'water',tuple(sorted(r['after_ng'].items())))
        object.__setattr__(self,'route_pin',pin)

    def export(self, state, state_pin, fresh_ng, start, end):
        need(type(start) is int and type(end) is int and start==self.tick and end>start,'next window only')
        need(type(state) is dict and set(state)=={'context','route_pin','tick','basis','river_known','ocean'},'state schema')
        need(context_key(state['context'])==self.context and state['route_pin']==self.route_pin,'support or route pin mismatch')
        need(type(state['tick']) is int and state['tick']==start,'state tick mismatch')
        need(type(state['basis']) is dict and state['basis']==BASIS,'known common basis required')
        need(digest(state)==state_pin,'state pin mismatch')
        water=dict(self.water)
        river=stock_row(state['river_known'],FIELDS[1:])
        need(river['salt_ng']==0,'freshwater bulk salt must be zero')
        need(type(state['ocean']) is dict and set(state['ocean'])=={'upper','lower'},'ocean stocks')
        stocks={a:stock_row(state['ocean'][a],FIELDS) for a in ('upper','lower')}
        stocks['river']={'water_ng':water[self.outlet],**river}
        carrier={a:{k:row[k] for k in CARRIER} for a,row in stocks.items()}
        dissolved={a:{k:row[k] for k in TRACE} for a,row in stocks.items()}
        r=ocean_step(carrier,0,0,fresh_ng,0,dissolved,start,end)
        after={a:{**r['carrier']['stocks'][a],**r['after'][a]} for a in stocks}
        outwater=dict(water);outwater[self.outlet]=after['river']['water_ng']
        before_total={k:sum(row[k] for row in stocks.values()) for k in FIELDS}
        before_total['water_ng']+=sum(v for a,v in water.items() if a!=self.outlet)
        after_total={k:sum(after[a][k] for a in ('upper','lower'))+after['river'][k] for k in FIELDS}
        after_total['water_ng']+=sum(v for a,v in outwater.items() if a!=self.outlet)
        residual={k:after_total[k]-before_total[k] for k in FIELDS}
        need(not any(residual.values()),'combined stock closure')
        parcel=next(p for p in r['carrier']['parcels'] if p['id']=='river_upper')
        trace=next(p for p in r['parcels'] if p['id']=='river_upper')
        return dict(context=dict(zip(CONTEXT,self.context)),route_pin=self.route_pin,state_pin=state_pin,
                    start_ns=start,end_ns=end,outlet=self.outlet,network_water_ng=outwater,
                    river_known={k:after['river'][k] for k in FIELDS[1:]},
                    ocean={a:after[a] for a in ('upper','lower')},
                    transfer={**{k:parcel[k] for k in CARRIER},**trace['amounts']},
                    before_total=before_total,after_total=after_total,residual=residual,
                    scope='STAGED_KNOWN_BASIS_NOT_ACTIVATED')

def step(rows,prior_stocks,prior_receipt,outlet,classification,context,state,state_pin,fresh_ng,start,end):
    return PreparedOutlet(rows,prior_stocks,prior_receipt,outlet,classification,context).export(state,state_pin,fresh_ng,start,end)
