"""No-due settlement only, not complete runtime speed; alternating warm pairs."""
import json,time,statistics,copy
from src import m0_v19 as r, trade_envelope as e,road_logistics as t
from src.m0 import digest


def main():
    s=r.genesis()
    for i in range(32):
        args=dict(contract_id=str(i),seller='A',buyer='B',grain_g=1,price=2,expiry=t.CYCLE*3)
        e.action(s,'alice','offer',args);e.action(s,'alice','withdraw',dict(contract_id=str(i)))
    # One live future contract, to exercise the actual deadline scan.
    e.action(s,'alice','offer',dict(contract_id='future',seller='A',buyer='B',grain_g=1,price=2,expiry=t.CYCLE*3))
    original=digest(s); samples=[]
    for fast in (False,True):assert e.settle_due(copy.deepcopy(s),t.CYCLE,fast=fast)==[]
    for i in range(5):
        row={}
        for fast in ((False,True) if i%2==0 else (True,False)):
            a=copy.deepcopy(s);begin=time.perf_counter_ns()
            for j in range(1000):assert e.settle_due(a,t.CYCLE,fast=fast)==[]
            row[str(fast)]=(time.perf_counter_ns()-begin)/1e6;assert digest(a)==original
        samples.append(row)
    print(json.dumps(dict(scope='33 contracts, no deadline due, 1000 calls per sample',samples_ms=samples,median_ms={str(f):statistics.median(x[str(f)] for x in samples) for f in (False,True)},equal_output=True,state_hash=original),indent=2))
if __name__=='__main__':main()
