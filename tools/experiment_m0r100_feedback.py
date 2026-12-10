"""Long synthetic diagnostic; exact reference in integer subunits."""
import json,hashlib,time,statistics
from fractions import Fraction as F
from src.mixed_quantum_candidate import local,apportion
from src.mixed_quantum_feedback_candidate import integer_proposals,fraction_proposals,cancel
S=1000;N=10000;INITIAL=50000

def demands(case,t):
    if case=='local_constant':return (370,130)
    if case=='local_variable':return ((t*137+19)%999,(t*313+7)%999)
    if case=='faces_tie':return (500,500)
    if case=='faces_variable':return ((t*43+3)%999,(t*79+9)%999)
    raise ValueError(case)

def run(case, feedback, steps=N, record=True):
    islocal=case.startswith('local'); stocks=[INITIAL,INITIAL] if islocal else [INITIAL,0,0]
    total=sum(stocks);debt={0:0,1:0}; exact=[v*S for v in stocks];cum=[0,0];target=[0,0];maxerr=[0,0];maxl1=0;checkpoints=[];digest=hashlib.sha256();last=None
    for t in range(steps):
        a,b=demands(case,t);target[0]+=a;target[1]+=b
        if islocal:
            assert exact[0]>=a and exact[1]>=b and stocks[0]*S>=a and stocks[1]*S>=b
            if feedback:
                x,d0=feedback(stocks[0],{0:a},{0:debt[0]},S);y,d1=feedback(stocks[1],{1:b},{1:debt[1]},S);e,d=x[0],y[1];debt={0:d0[0],1:d1[1]}
            else:
                _,_,e,d,*_=local(*stocks,F(a,S),F(b,S*stocks[1]))
            stocks[0]+=d-e;stocks[1]+=e-d;exact[0]+=b-a;exact[1]+=a-b
        else:
            assert exact[0]>=a+b and stocks[0]*S>=a+b
            if feedback:
                x,debt=feedback(stocks[0],{0:a,1:b},debt,S)
            else:x=apportion(stocks[0],[(0,F(a,S)),(1,F(b,S))])
            e,d=x[0],x[1];stocks[0]-=e+d;stocks[1]+=e;stocks[2]+=d;exact[0]-=a+b;exact[1]+=a;exact[2]+=b
        cum[0]+=e;cum[1]+=d;err=[cum[i]*S-target[i] for i in (0,1)]
        assert min(stocks)>=0 and sum(stocks)==total and sum(exact)==total*S
        if feedback:assert all(-S<z<=0 for z in err) and all(err[i]==-debt[i] for i in (0,1))
        maxerr=[max(x,abs(y)) for x,y in zip(maxerr,err)];maxl1=max(maxl1,sum(abs(s*S-v) for s,v in zip(stocks,exact)))
        last=[t+1,list(stocks),list(exact),list(cum),list(target),list(debt.values())]
        if record:digest.update((json.dumps(last,separators=(',',':'))+'\n').encode())
        if t+1 in (1,10,100,1000,steps):checkpoints.append(last)
    return dict(case=case,steps=steps,stock=stocks,exact_subunits=exact,transfers=cum,target_subunits=target,max_error_subunits=maxerr,max_stock_l1_subunits=maxl1,final_error_subunits=err,integer_residual=sum(stocks)-total,remainder=debt,checkpoints=checkpoints,trace_sha256=digest.hexdigest())

def science():
    cases=[]
    for case in ('local_constant','local_variable','faces_tie','faces_variable'):
        a=run(case,None);b=run(case,fraction_proposals);c=run(case,integer_proposals);assert b==c
        assert max(c['max_error_subunits'])<S and c['integer_residual']==0
        cases.append({'baseline':a,'feedback':c})
    assert cases[2]['feedback']['transfers'][0]==cases[2]['feedback']['transfers'][1]
    assert cases[0]['baseline']['max_error_subunits'][0]>cases[0]['feedback']['max_error_subunits'][0]
    # Explicit adversarial reset / refusal, independent of ample-stock trace.
    old={0:900,1:900};dem={0:500,1:500}
    try:integer_proposals(1,dem,old,S)
    except ValueError as e:refusal=str(e)
    else:raise AssertionError('budget refusal required')
    assert old=={0:900,1:900}
    resets=[cancel({0:370,1:130},[0,1],r)[1] for r in ('dry','exhausted','reversal')]
    return {'screen':'PASS_BOUNDED','scale':S,'cases':cases,'refusal':refusal,'reset_receipts':resets}

def benchmark():
    samples=[]
    for i in range(5):
        order=[fraction_proposals,integer_proposals] if i%2==0 else [integer_proposals,fraction_proposals];r={}
        for f in order:
            start=time.perf_counter_ns();run('faces_variable',f,record=False);r[f.__name__]=time.perf_counter_ns()-start
        samples.append(r)
    return {'samples_ns':samples,'medians_ns':{k:statistics.median(r[k] for r in samples) for k in samples[0]},'scope':'same prescribed face workload, no trace serialization; local wall clock only'}

if __name__=='__main__':
    import sys
    print(json.dumps(benchmark() if '--benchmark' in sys.argv else science(),indent=2,sort_keys=True))
