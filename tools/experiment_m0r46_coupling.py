import json
from test_m0r_civilization_coupling import run

SEASON = ('season','opening_total_g','closing_total_g','in_transit_g','grain_residual_g','external_harvest_g','consumed_g')
VILLAGE = ('village','population','adults','opening_grain_g','dispatched_g','external_harvest_g','grain_consumed_g','shortage_g','arrived_g','closing_grain_g','work_supply','transport_work','harvest_work','clearing_work','expired_work','crop_next_m2','population_residual','adult_residual','allocation_residual_g','grain_residual_g','work_residual','area_residual_m2','forest_dry_residual_g','demand_residual_g')

def summarize(trade):
    _, rows = run(trade)
    return [[ [r[k] for k in SEASON], [[v[k] for k in VILLAGE] for v in r['villages']] ] for r in rows]

if __name__ == '__main__':
    print(json.dumps({'season_columns':SEASON,'village_columns':VILLAGE,'trade':summarize(True),'control':summarize(False)},sort_keys=True,separators=(',',':')))
