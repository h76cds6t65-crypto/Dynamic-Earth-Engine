import json
import tempfile
from pathlib import Path
from test_m0r_civilization_store import opened, first
from test_m0r_civilization_coupling import run
from tools.experiment_m0r44_population import CEILINGS
from src.civilization_store_candidate import canonical

if __name__ == '__main__':
    pure, receipts = run()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'world.db'
        s=opened(path,True)
        roots=[s.head()[1]]
        original=first(s)
        assert canonical(original[1])==canonical(receipts[0])
        roots.append(opened(path).head()[1])
        for i in (1,2):
            s=opened(path)
            assert canonical(s.submit('s'+str(i+1),i,(),(),CEILINGS)[1])==canonical(receipts[i])
            roots.append(opened(path).head()[1])
        s=opened(path)
        assert s.head()[0]==pure and first(s)==original and s.head()[1]==roots[-1]
        print(json.dumps(dict(heads=roots,grain_residual_g=[r['grain_residual_g'] for r in receipts],
                              final_grain_g=[v.grain_g for v in pure.villages],
                              final_population=[v.population for v in pure.villages],
                              pure_replay_equal=True,old_command_receipt_equal=True),sort_keys=True,separators=(',',':')))
