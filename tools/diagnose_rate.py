"""Separate transport and coastline exports from gross exchange; not a causal proof."""
import json
from src import spatial as old,morphology_rate as new

def run(module,f):
    x=module.genesis(f);module.change(x,0,5000);module.change(x,0,0);dt=x['config']['max_step_ns']//4;before={k:x[k] for k in ('sea_in_ng','sea_out_ng','sediment_out_ng')};gross=dict(eroded_ng=0,deposited_ng=0,advective_export_ng=0,coast_export_ng=0)
    for t in range(0,module.NS,dt):
        r=module.fixed_step(x,t,t+dt);gross['eroded_ng']+=sum(r['eroded_ng'].values());gross['deposited_ng']+=sum(r['deposited_ng'].values());gross['advective_export_ng']+=r['sediment_out_ng'];gross['coast_export_ng']+=r['coast_reconciliation']['sediment_out_ng']
    module.verify(x,module.NS);diff={k:x[k]-before[k] for k in before};assert diff['sediment_out_ng']==gross['advective_export_ng']+gross['coast_export_ng']
    assert gross['eroded_ng']-gross['deposited_ng']==sum(x['suspended_ng'].values())+diff['sediment_out_ng']
    return dict(factor=f,**gross,**diff,final_ocean_cells=len(x['sea']))
if __name__=='__main__':print(json.dumps({name:[run(m,f) for f in (1,2,4)] for name,m in [('legacy',old),('candidate',new)]},indent=2))
