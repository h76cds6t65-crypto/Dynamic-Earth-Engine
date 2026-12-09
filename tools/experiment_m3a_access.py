"""Reproduce committed-world scoped lookup benchmark; no owner state mutation from access."""
import json,tempfile,time,statistics
from pathlib import Path
from src import m0_v18 as rt, player_roles as roles, player_access as access
from src.m0 import digest

def run():
    with tempfile.TemporaryDirectory() as d:
        w=rt.World(Path(d)/'fixture.db')
        def cmd(actor,key,op,**args):
            s=w.snapshot();return w.execute(actor,rt.command(key,s['version'],op,**args),s['generation'])
        try:
            for k,actor,other,plot in [('A','alice','B','r3c2'),('B','bob','A','r3c3')]:
                for i in range(32):
                    p=f'{k}-p{i}';c=f'{k}-c{i}'
                    cmd(actor,'build-'+p,'build',project_id=p,village=k,plot=plot,kind='farm')
                    cmd(actor,'cancel-'+p,'cancel_build',project_id=p)
                    cmd(actor,'offer-'+c,'offer',contract_id=c,seller=k,buyer=other,grain_g=1,price=1,expiry=500_000_000)
                    cmd(actor,'withdraw-'+c,'withdraw',contract_id=c)
            s=w.verify();h=digest(s);a=roles.Session('alice','person');host=access.Authority(w);g=host.issue(a,'local-operator')
            cases=[('project',f'A-p{i%32}') if i%4==0 else ('project',f'B-p{i%32}') if i%4==1 else ('contract',f'B-c{i%32}') if i%4==2 else ('contract','absent') for i in range(1000)]
            def trial(ref):
                t=time.perf_counter_ns();out=[access.detail(s,a,k,key,reference=ref) for k,key in cases];elapsed=time.perf_counter_ns()-t;return {'ms':elapsed/1e6,'digest':digest(out)}
            assert trial(True)['digest']==trial(False)['digest']
            rows=[]
            for i in range(5):
                if i%2: opt=trial(False);ref=trial(True)
                else: ref=trial(True);opt=trial(False)
                assert ref['digest']==opt['digest'];rows.append({'reference':ref,'direct':opt})
            assert len({x[m]['digest'] for x in rows for m in ('reference','direct')})==1
            rm=statistics.median(x['reference']['ms'] for x in rows);om=statistics.median(x['direct']['ms'] for x in rows)
            receipt=host.receipt(a,'build-A-p0');denied=host.receipt(a,'build-B-p0');assert denied is None
            assert host.permits(a,g,'build','r3c2');host.revoke('alice');assert not host.permits(a,g,'build','r3c2')
            assert digest(w.verify())==h
            return {'projects':len(s['land']['projects']),'contracts':len(s['trade']['contracts']),'committed_events':s['version'],'lookups_per_trial':len(cases),'pairs':rows,'reference_median_ms':rm,'direct_median_ms':om,'reduction_pct':100*(1-om/rm),'world_digest_before_after':h,'own_receipt':receipt,'foreign_receipt':denied,'revocation_denied':True,'limitations':'same host, warm snapshot only; no DB or network timing; local fixture not general game security'}
        finally:w.close()
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
