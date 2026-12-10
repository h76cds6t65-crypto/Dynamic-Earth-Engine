"""Replay science without timing or peak-memory claims; verify each complete ledger."""
import json,sys
from tools.experiment_m0r98_cost import workload,validate


def experiment(ledger_path=None):
    cases=[]
    for n,mask,steps in [(n,m,4) for n in (4,6,8) for m in ('coarse','checker')]+[(6,'checker',8)]:
        science,_,raw=workload(n,mask,steps,True,True,ledger_path=ledger_path if steps==8 else None)
        assert validate(raw,science)
        cases.append(science)
    assert cases[-1]['stats'][:4]==cases[3]['stats']
    return dict(screen='PASS_BOUNDED_EXACT_LEDGER_REPLAY',cases=cases)

if __name__=='__main__':print(json.dumps(experiment(sys.argv[1] if len(sys.argv)>1 else None),sort_keys=True,indent=2))
