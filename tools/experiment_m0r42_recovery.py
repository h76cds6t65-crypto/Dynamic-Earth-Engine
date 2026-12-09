"""Synthetic eight-period fixture, registered before execution."""
from dataclasses import asdict
import json
from src.land_cover_candidate import Cell, World, totals
from src.ecological_recovery_candidate import initialize, advance, land_change, dry_total


def run():
    initial = initialize(World((Cell('A',10000,4000,4000,2000,40000000),Cell('B',10000,0,9000,1000,0)),work_left=1000))
    state=initial
    steps=[]
    for i in range(1,9):
        state,r=advance(state,{'A':1000000,'B':250000},frozenset({'A'} if i<=2 else {'A','B'}))
        if i==2:
            state,change=land_change(state,'A','abandon',1000)
            r['abandonment']=change
        steps.append({'receipt':r,'state':asdict(state),'dry_total_g':dry_total(state),'totals':totals(state.land)})
    result={'initial':asdict(initial),'steps':steps,'external_total_g':sum(sum(x['receipt']['external_realized_g'].values()) for x in steps),'final_dry_g':dry_total(state),'final_forest_m2':[c.forest_m2 for c in state.land.cells]}
    assert result['external_total_g']==6000000 and result['final_dry_g']==46000000 and result['final_forest_m2']==[7000,1000]
    milestones=[(x['receipt']['period'],k) for x in steps for k in x['receipt']['graduated']]
    result['original_milestone_expected']=[(3,'A'),(5,'A'),(8,'B')]
    result['actual_milestones']=milestones
    result['original_milestone_screen']='FAIL' if milestones!=result['original_milestone_expected'] else 'PASS'
    # Post-hoc independently audited arithmetic; preserve preregistered failure.
    assert milestones==[(3,'A'),(6,'A'),(8,'B')]
    return result

if __name__=='__main__':
    result=run();assert result==run();result['replay_exact']=True
    print(json.dumps(result,indent=2,sort_keys=True))
