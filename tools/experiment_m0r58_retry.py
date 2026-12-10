import json
from tools.experiment_m0r57_ritter import trial,screen


def experiment():
    cases={}
    for k in (0,1):
        rows=[]
        for n in (16,32,64):
            log=[]
            try: row=trial(n,k,retry_log=log)
            except (ArithmeticError,ValueError) as e: row=dict(n=n,error=str(e))
            accepted=[v for v in log if v[0]=='accept']; rejected=[v for v in log if v[0]=='reject']
            row.update(accepted=len(accepted),rejected=len(rejected),max_accepted_c=max((max(v[2]) for v in accepted),default=0.),max_rejected_c=max((max(v[2]) for v in rejected),default=0.),min_accepted_dt=min((v[1] for v in accepted),default=None),log=log)
            rows.append(row)
        cases[str(k)]=rows
    passed={k:not any('error' in r for r in v) and screen(v) and all(r['accepted']==r['steps'] and r['max_accepted_c']<=.5 for r in v) for k,v in cases.items()}
    return dict(cases=cases,pass_by_direction=passed,screen='PASS_BOUNDED' if all(passed.values()) else 'FAIL_BOUNDED')

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
