import json
from pathlib import Path
from fractions import Fraction as F
from src.macro_flow_comparison import load, split, fit, evaluate, FT

def run():
    rows=load(Path(__file__).resolve().parents[1]/'content/observations/usgs1592a_runs.csv')
    train,test,unsupported=split(rows)
    assert (len(train),len(test),len(unsupported))==(12,12,25)
    width=F('3.5')*FT; n=fit(train,width)
    alt=F('3.487')*FT; alt_n=fit(train,alt)
    return dict(source='USGS WSP1592-A indexed Tables 1/2',status='EXPLORATORY_SAME_FACILITY_NOT_INDEPENDENT',width_m=str(width),calibration_ids=[r.run for r in train],evaluation_ids=[r.run for r in test],unsupported_ids=[r.run for r in unsupported],calibration=evaluate(train,width,n),evaluation=evaluate(test,width,n),stipulated_baseline=evaluate(test,width,F('.015')),width_sensitivity=evaluate(test,alt,alt_n),L3='NOT_RUN_FORMAL',L4='NOT_RUN',activation='NOT_ACTIVATED')
if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
