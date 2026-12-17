"""Opt-in I65 continuation: aggregate exact layers in write batches only.
The existing unmodified verification executes after the optimized batches.
Single isolated worker only. No physical model or database format change.
"""
import runpy, sys
from pathlib import Path
from exact_aggregate import exact_aggregate
import run_uniform

if __name__=='__main__':
    reference=run_uniform.ledger_class
    def factory():
        base=reference()
        class ExactAggregateLedger(base):
            def advance_to(self,*args,**kwargs):
                with exact_aggregate(self.model):
                    return super().advance_to(*args,**kwargs)
        return ExactAggregateLedger
    run_uniform.ledger_class=factory
    try:
        runpy.run_path(str(Path(run_uniform.__file__).with_name('resume_uniform.py')),run_name='__main__')
    finally:
        run_uniform.ledger_class=reference
