"""M181: actual terminal histories, read-only compatibility audit. No admission API."""
import copy,json,tempfile
from fractions import Fraction
from pathlib import Path
from src.m0 import canonical,digest,Rejected
from src.physical_durable_candidate import World,command
from src.event_deficit_candidate import audit_column
from src.nutrient_provenance_candidate import declaration,propose
from src.staged_water_candidate import step as water_step
from tools.experiment_m0r166_physical_durable import case,make_plan,dump
from tools.experiment_m0r164_biomass import independent_totals
from tools.experiment_m0r163_aquifer_river import forcing as river_force
from tools.experiment_m0r160_water import forcing as water_force
from tools.experiment_m0r169_nutrient import force,check
from tools.experiment_m0r170_reentry import reject
from src.solute_candidate import LAND


def science():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for i in range(6):
            c,s,df=case(i%4)
            if i>=4:
                l=s['state']['land'];l['water']['surface']=100000000;l['column']['config'][4]=1
            path=Path(d)/f'{i}.db';w=World(str(path),c,s)
            try:
                plan=make_plan(i%4,w,s,df);receipts=[]
                for cmd,ref in plan:
                    r=w.execute(cmd);assert json.loads(r)['native']==json.loads(canonical(ref));receipts.append(r);w.checkpoint()
                final=w.verify();saved=dump(w);before_bytes=path.read_bytes();before=copy.deepcopy(final)
                land=final['state']['land'];col=land['column'];soil=land['water']['soil'];a,b,p=col['config'][:3]
                assert independent_totals(final['state'])==independent_totals(s['state'])
                desc=audit_column(col,soil);event=col['event'];q=Fraction(p)-Fraction(soil*10**6,a*b)
                if event is None:
                    x=desc['hypothesis'];assert Fraction(x['deficit_ppm_num'],x['deficit_ppm_den'])==q and x['legacy_interval'] is None
                else:assert desc['existing_event']==event and desc['hypothesis'] is None
                caps=copy.deepcopy(plan[-1][0]['forcing']['caps'])
                for el in ('N','P'):
                    for k in ('lake','groundwater'):caps[el][k]=0
                f=force(land,event[2] if event else df,caps)
                # A fresh synthetic declaration is intentionally NOT historical authority.
                dec=declaration(c.runoff.land,copy.deepcopy(caps),'m181-hypothetical-only',land['version'],land['tick'],f['end']);pin=digest(dec)
                stale=copy.deepcopy(dec);stale['version']-=1
                errors={'unknown_pin':reject(lambda:propose(c.runoff.land,land,f,dec,'0'*64)), 'stale':reject(lambda:propose(c.runoff.land,land,f,stale,digest(stale)))}
                local=None
                if event is not None:
                    result=propose(c.runoff.land,land,f,dec,pin);assert result['result']==check(c.runoff.land,land,f) and not result['authority']
                    local=result['result'];assert not any(local['residual'].values()) and local['proposal']['column']['cumulative']==col['cumulative']+local['column_receipt']['ponded']['accepted_ng']
                else:
                    errors['legacy_deficit']=reject(lambda:propose(c.runoff.land,land,f,dec,pin));assert 'event deficit' in errors['legacy_deficit']
                    rational=copy.deepcopy(f);rational['deficit']=[q.numerator,q.denominator]
                    errors['rational_deficit']=reject(lambda:propose(c.runoff.land,land,rational,dec,pin));assert 'explicit deficit' in errors['rational_deficit']
                terminal=command(w,final,2,'m181-new-water','water',river_force(c,final,df));errors['durable']=reject(lambda:w.execute(terminal));assert 'terminal' in errors['durable']
                errors['native']=reject(lambda:water_step(c.runoff.land,land,water_force(land,df)))
                assert ('nutrient' in errors['native']) if event is not None else ('event deficit' in errors['native'])
                assert dump(w)==saved and final==before and w.verify()==before
                assert [w.execute(cmd) for cmd,_ in plan]==receipts and dump(w)==saved
            finally:w.close()
            assert path.read_bytes()==before_bytes
            w=World(str(path),c,s)
            try:assert w.verify()==before and dump(w)==saved
            finally:w.close()
            assert path.read_bytes()==before_bytes
            rows.append(dict(case=i,terminal_pin=digest(final),totals=independent_totals(final['state']),clock=[land['version'],land['tick']],event=copy.deepcopy(event),cumulative=col['cumulative'],deficit=desc,local_proposal=local,errors=errors,committed_receipts=[json.loads(r) for r in receipts],authority=False,db_unchanged=True))
    return dict(scope='ADMISSION_AUDIT_ONLY',decision='BLOCKED_ROTATE_M182',cases=len(rows),commits=12,stages=sum(len(r['native']['stages']) for x in rows for r in x['committed_receipts']),local_hypotheses=sum(r['local_proposal'] is not None for r in rows),positive_hypotheses=sum(r['local_proposal'] is not None and r['local_proposal']['column_receipt']['ponded']['accepted_ng']>0 for r in rows),rejections=sum(len(r['errors']) for r in rows),records=rows)

if __name__=='__main__':print(canonical(science()))
