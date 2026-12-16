"""Direct same-genesis A/C1 three-window compare, not C0 proxy."""
from pathlib import Path
import tempfile
from tools.experiment_m1_i26_c1 import execute,compare
from tools.experiment_m1_i24_long import emit
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        ga,a,_,ta=execute(p/'a.db',1,3,False,exact=True)
        gc,c,_,tc=execute(p/'c1.db',1,3,True)
        assert ga=={k:v for k,v in gc.items() if k not in ('bounded_precision','precision_c1')}
        err=compare(a,c)
        emit(phase='direct_A_C1',errors=err,exact_s=ta,c1_s=tc)
