"""Committed-world exact authority lookup comparison and intent lifecycle."""
import json,tempfile,time,statistics
from pathlib import Path
from src import player_intents as pi,player_roles as roles
from src.m0 import digest

def run():
    with tempfile.TemporaryDirectory() as d:
        w=pi.World(Path(d)/'bench.db');h=pi.Gateway(w);a=roles.Session('alice','person');b=roles.Session('bob','person');ga=h.issue(a);gb=h.issue(b)
        try:
            def send(s,g,key,op,**args):
                ready,t=h.preview(s,g,key,op,args);assert ready=={'status':'READY'},(op,ready)
                r=h.submit(s,g,t);assert r['status']!='UNAVAILABLE',r;assert r==h.submit(s,g,t);return r
            for sess,g,k,other,plot in [(a,ga,'A','B','r3c2'),(b,gb,'B','A','r3c3')]:
                for i in range(32):
                    p=f'{k}-p{i}';c=f'{k}-c{i}'
                    send(sess,g,'build-'+p,'build',project_id=p,plot=plot,kind='farm');send(sess,g,'cancel-'+p,'cancel_build',project_id=p)
                    send(sess,g,'offer-'+c,'offer',contract_id=c,buyer=other,grain_g=1,price=1,expiry=500_000_000);send(sess,g,'withdraw-'+c,'withdraw',contract_id=c)
            s=w.verify();before=digest(s);cases=[]
            for i in range(1000):
                op=list(pi.FIELDS)[i%6];k='A' if i%2 else 'B';j=i%32
                t={'build':'r3c2' if k=='A' else 'r3c3','cancel_build':f'{k}-p{j}','offer':k,'accept':f'{k}-c{j}','withdraw':f'{k}-c{j}','dispatch':f'{k}-c{j}'}[op]
                cases.append((op,t if i%7 else 'absent'))
            def trial(ref):
                start=time.perf_counter_ns();out=[t in h._authority._targets(s,a,ga).get(op,()) if ref else pi.target_allowed(s,a,ga,h._authority,op,t) for op,t in cases];return {'ms':(time.perf_counter_ns()-start)/1e6,'digest':digest(out)}
            assert trial(True)['digest']==trial(False)['digest'];rows=[]
            for i in range(5):
                if i%2: opt=trial(False);ref=trial(True)
                else:ref=trial(True);opt=trial(False)
                assert ref['digest']==opt['digest'];rows.append({'reference':ref,'direct':opt})
            assert len({x[m]['digest'] for x in rows for m in ('reference','direct')})==1
            rm=statistics.median(x['reference']['ms'] for x in rows);om=statistics.median(x['direct']['ms'] for x in rows);assert digest(w.verify())==before
            return {'committed_events':s['version'],'projects':len(s['land']['projects']),'contracts':len(s['trade']['contracts']),'duplicate_submissions':256,'checks_per_trial':len(cases),'pairs':rows,'reference_median_ms':rm,'direct_median_ms':om,'reduction_pct':100*(1-om/rm),'world_digest_before_after':before,'limitations':'trusted local single host; same committed snapshot warm authority check only; excludes owner apply, database reads, memory and network'}
        finally:w.close()
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
