"""Post-failure diagnostic; no altered solver or acceptance threshold."""
import json
from tools.experiment_m0r57_ritter import trial


def diagnose(n,k,cfl):
    try: trial(n,k,cfl)
    except ArithmeticError as e:
        tb=e.__traceback__; caller=None; stage=None
        while tb:
            if tb.tb_frame.f_code.co_name=='run': caller=tb.tb_frame.f_locals
            if tb.tb_frame.f_code.co_name=='step': stage=tb.tb_frame.f_locals
            tb=tb.tb_next
        if str(e)!='stage Courant bound' or not caller or not stage: raise
        rates=stage['rates']; dt=stage['dt']
        return dict(n=n,k=k,cfl=cfl,step=caller['count'],time=caller['t'],dt=dt,stage_courant=dt*(rates[0]/stage['dx']+rates[1]/stage['dy']),cell_rate=caller['rate'],face_rates=rates,stage_depth_min=min(v[0] for v in stage['u']),error=str(e))
    return dict(n=n,k=k,cfl=cfl,status='COMPLETED')

if __name__=='__main__': print(json.dumps(dict(status='POST_HOC',rows=[diagnose(16,k,c) for c,k in ((.4,0),(.2,1))]),sort_keys=True,separators=(',',':'),allow_nan=False))
