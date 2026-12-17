"""Matched local fixed-bed R02 physical workload; not I58 or global benchmark."""
import json, statistics, tempfile, time, platform, sqlite3, sys
from pathlib import Path
from test_session import fixture, rows
from session_ledger import SessionLedger
from batch_ledger import BatchLedger, Ledger, token
from src.r02_epoch_physics import PhysicalModel

def run():
    pairs=[];s=fixture();n=15
    for trial in range(5):
        with tempfile.TemporaryDirectory() as d:
            result={};hist={}
            order=[('baseline',BatchLedger),('session',SessionLedger)]
            if trial%2:order.reverse()
            for label,cls in order:
                p=Path(d)/label;model=PhysicalModel(cached=True);l=cls(p,s,model);h=token(l.genesis());start=time.perf_counter()
                for _ in range(4): h=l.advance_many(h,5,1000000)
                elapsed=time.perf_counter()-start;hist[label]=rows(l);l.close()
                l=Ledger(p,s,PhysicalModel(cached=False));assert token(l.verify(h))==h;l.close()
                result[label]=dict(seconds=elapsed,head=h,db_bytes=p.stat().st_size,updates_per_second=n*20/elapsed)
            assert hist['baseline']==hist['session'];pairs.append(result)
    print(json.dumps(dict(scope='R02 fixed-bed mixed support; fresh DB; 4x5 steps; replay excluded from timed window; same hardware, receipts and outputs',python=sys.version.split()[0],sqlite=sqlite3.sqlite_version,machine=platform.machine(),cells=n,steps=20,pairs=pairs,median_ratio=statistics.median(p['session']['seconds']/p['baseline']['seconds'] for p in pairs),wins=sum(p['session']['seconds']<p['baseline']['seconds'] for p in pairs)),indent=2,sort_keys=True))
if __name__=='__main__':run()
