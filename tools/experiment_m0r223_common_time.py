import copy,json,statistics,subprocess,sys,tempfile,time,tracemalloc
from contextlib import ExitStack,closing
from pathlib import Path
from src.m0 import canonical,digest,Rejected
from src.physical_durable_candidate import World,command
from src.common_time_publication_candidate import Coordinator
from tools.experiment_m0r166_physical_durable import case,dump
from tools.experiment_m0r163_aquifer_river import forcing,check
from tools.experiment_m0r164_biomass import independent_totals

N=3

def setup(root,n):
    stack=ExitStack();worlds={};states={};data={}
    try:
        for i in range(n):
            k=f'd{i}';c,s,df=case(i);worlds[k]=stack.enter_context(closing(World(root/f'{k}.db',c,s)));states[k]=s;data[k]=(c,df,independent_totals(s['state']))
        plan=[];refs=[]
        for t in range(N):
            p={};rr={}
            for i,k in enumerate(worlds):
                c,df,totals=data[k];s=states[k];f=forcing(c,s,df,q=100 if i>=2 and t==0 else 0,a=50 if i>=2 and t==0 else 0)
                p[k]=command(worlds[k],s,t,f'{k}-{t}','water',f);ref=check(c,s,f);states[k]=ref['state'];assert independent_totals(states[k]['state'])==totals;rr[k]=ref
            plan.append(p);refs.append(rr)
        return stack,worlds,plan,refs
    except BaseException:stack.close();raise

def opened(root,n):
    s,w,p,r=setup(root,n)
    try:c=s.enter_context(closing(Coordinator(root/'coord.db',w,p)));return s,w,p,r,c
    except BaseException:s.close();raise

def validate(a,refs):
    assert a['published']==len(a['ledger'])
    for i,row in enumerate(a['ledger']):
        assert set(row)==set(refs[i])
        for k,r in row.items():assert json.loads(r)['native']==json.loads(canonical(refs[i][k]))
        assert len({(json.loads(r)['start_tick'],json.loads(r)['end_tick']) for r in row.values()})==1

def reject(fn):
    try:fn()
    except Rejected as e:return str(e)
    raise AssertionError('accepted bad input')

def science():
    results=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for n in (2,4):
            p=root/f'base{n}';p.mkdir();s,w,plan,refs,c=opened(p,n)
            with s:
                for i in range(N):a=c.advance();validate(a,refs);assert a['published']==i+1
                expected=a;expected_rows={k:dump(x) for k,x in w.items()};assert c.audit(batched=True)==a
                bad=copy.deepcopy(plan);bad[0].pop('d0');rejects=[reject(lambda:Coordinator(p/'bad1.db',w,bad))]
                bad=copy.deepcopy(plan);bad[0]['d0']=None;rejects.append(reject(lambda:Coordinator(p/'bad2.db',w,bad)))
                bad=copy.deepcopy(plan);bad[0]['d0']['tick']+=1;rejects.append(reject(lambda:Coordinator(p/'bad3.db',w,bad)))
                bad=copy.deepcopy(plan);bad[0]['d0']['id']='conflict';rejects.append(reject(lambda:Coordinator(p/'coord.db',w,bad)))
                bad=copy.deepcopy(plan);bad[0]['extra']=bad[0]['d0'];rejects.append(reject(lambda:Coordinator(p/'bad4.db',w,bad)))
                bad=copy.deepcopy(plan[:1]);bad[0]['d0']['forcing']['end']+=1;rejects.append(reject(lambda:Coordinator(p/'bad5.db',w,bad)));assert rejects[-1]=='common time mismatch'
                bad=copy.deepcopy(plan);bad[1]['d0']['id']=bad[0]['d0']['id'];rejects.append(reject(lambda:Coordinator(p/'bad6.db',w,bad)));assert rejects[-1]=='duplicate native command id'
                alias=dict(w);alias['d1']=w['d0'];rejects.append(reject(lambda:Coordinator(p/'bad7.db',alias,plan)))
                assert c.audit()==expected and {k:dump(x) for k,x in w.items()}==expected_rows
                c.db.execute("UPDATE barrier SET published='{}' WHERE seq=1");rejects.append(reject(c.audit));c.db.execute('UPDATE barrier SET published=? WHERE seq=1',(canonical(expected['ledger'][0]),));assert c.audit()==expected
            faults=[]
            for moment,code in [('intent',81),('first',82),('all',83),('publish',84)]:
                q=root/f'{n}-{moment}';q.mkdir();s,w,_,_,c=opened(q,n)
                with s:assert c.advance()['published']==1
                child=subprocess.run([sys.executable,'-B','-m','tools.experiment_m0r223_common_time','child',str(q),str(n),moment],capture_output=True,text=True)
                assert child.returncode==code,(child.returncode,child.stderr)
                s,w,_,r,c=opened(q,n)
                with s:
                    a=c.audit();validate(a,r);assert a['published']==(2 if moment=='publish' else 1)
                    assert a['pending']==(moment!='publish')
                    counts=sorted(a['counts'].values());assert counts==({'intent':[1]*n,'first':[1]*(n-1)+[2],'all':[2]*n,'publish':[2]*n}[moment])
                    while a['published']<N:a=c.advance();validate(a,r)
                    assert a==expected and {k:dump(x) for k,x in w.items()}==expected_rows
                    assert c.advance()==expected
                faults.append(dict(moment=moment,exit=code,counts=counts))
            results.append(dict(domains=n,barriers=N,commits=n*N,stages=6*n*N,ledger_pin=digest(expected),full_published_ledger=expected['ledger'],native_journals={k:rows['journal'] for k,rows in expected_rows.items()},faults=faults,rejections=rejects))
    return results

def cost():
    with tempfile.TemporaryDirectory() as d:
        s,w,p,r,c=opened(Path(d),4)
        with s:
            for _ in range(N):a=c.advance()
            pairs=[];peaks=[]
            for i in range(5):
                row={}
                for b in ([False,True] if i%2==0 else [True,False]):
                    t=time.perf_counter_ns();assert c.audit(batched=b)==a;row[str(b)]=time.perf_counter_ns()-t
                pairs.append(row)
            for b in (False,True):
                tracemalloc.start();assert c.audit(batched=b)==a;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
            ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
            return dict(pairs_ns=pairs,median_ratio=med,wins=wins,peak_bytes=peaks,adopted=med<=.95 and wins>=4 and peaks[1]<=1.1*peaks[0])

if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    if sys.argv[1:2]==['child']:
        _,_,p,n,m=sys.argv;s,w,_,_,c=opened(Path(p),int(n))
        with s:c.advance(crash=m)
        raise AssertionError('no exit')
    print(canonical(cost() if sys.argv[1:]==['cost'] else science()))
