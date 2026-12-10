"""Read-only fallback instrumentation, original solver unchanged."""
import json
from math import fsum
from pathlib import Path
from src.swe_2d_candidate import step,mc
from src.swe_stage_retry import retry_pair
from tools.experiment_m0r80_wetdry import fixture,metrics,valid
from tools.experiment_m0r59_shore import PERIOD,A,OMEGA
N=32; T=PERIOD/4; DX=4/N; DY=.5; H=.1

def masks(u,z,n=N):
    size=len(u); fields=tuple((v[0]+b,v[1],v[2],b) for v,b in zip(u,z)); result=[]
    for axis in (0,1):
        dry=ratio=0
        for i,v in enumerate(fields):
            p=(i//n)*n+(i+1)%n if axis==0 else (i+n)%size
            m=(i//n)*n+(i-1)%n if axis==0 else (i-n)%size
            if min(u[i][0],u[p][0],u[m][0])<=0: dry|=1<<i;continue
            e=mc(v[0]-fields[m][0],fields[p][0]-v[0]); b=mc(v[3]-fields[m][3],fields[p][3]-v[3])
            h1=(v[0]+.5*e)-(v[3]+.5*b);h2=(v[0]-.5*e)-(v[3]-.5*b)
            if min(h1,h2)<.5*u[i][0]:ratio|=1<<i
        result.extend((dry,ratio))
    return tuple(result)

def trial(count):
    z,u=fixture('thacker',N,0.);initial=u;dt=T/count;scale=fsum(v[0] for v in u);qscale=scale*A*OMEGA
    log=[];rows=[];history=[];imp=[];low=min(v[0] for v in u)
    def stage(s,d,a,cs):
        ms=masks(s,z);out,b=step(N,2,z,s,DX,DY,d,9.81,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs)
        assert sum(v.bit_count() for v in ms)==a[-1][0], 'mask audit mismatch'
        history.append(dict(masks=[hex(v) for v in ms],wet=sum(v[0]>0 for v in s),audit=a[-1]))
        return out,b
    for k in range(1,count+1):
        u,b,d,a,m=retry_pair(u,dt,stage,log)
        if d!=dt or log[-1][0]!='accept' or len(history)!=2*k:raise ArithmeticError('fixed step rejected')
        imp.append(b);low=min(low,m)
        if k in (count//2,count):
            t=T*k/count;_,ref=fixture('thacker',N,t)
            res=tuple((fsum(v[j] for v in u)-fsum(v[j] for v in initial))*DX*DY-(fsum(v[j-1] for v in imp) if j else 0.) for j in range(3))
            rows.append(dict(t=t,states=u,scale=scale,qscale=qscale,min_h=low,residual=res,**metrics(u,ref,scale,qscale,DX,H)))
    r=dict(steps=count,dt=dt,log=log,rows=rows,history=history)
    assert valid(r);return r

def compare(a,b):
    return [metrics(x['states'],y['states'],y['scale'],y['qscale'],DX,H) for x,y in zip(a['rows'],b['rows'])]

def branch_compare(a,b):
    stride=b['steps']//a['steps'];assert stride*a['steps']==b['steps']
    diffs=[];reason_diffs=[]
    for k in range(a['steps']):
        x=[int(v,16) for v in a['history'][2*k]['masks']];y=[int(v,16) for v in b['history'][2*k*stride]['masks']]
        diffs.append(sum(((x[i]|x[i+1])^(y[i]|y[i+1])).bit_count() for i in (0,2)))
        reason_diffs.append(sum((v^w).bit_count() for v,w in zip(x,y)))
    return dict(common_starts=len(diffs),different_starts=sum(v>0 for v in diffs),cell_axis_differences=sum(diffs),reason_bit_differences=sum(reason_diffs),max_cell_axis=max(diffs),first_different=next((i for i,v in enumerate(diffs) if v),None))

def assess(runs,old):
    def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'))
    frozen=all(canon([x['states'] for x in runs[r['steps']]['rows']])==canon([x['states'] for x in r['rows']]) for r in old['temporal']+[old['temporal_reference']]);assert frozen
    refs={}
    for ref in (512,1024,2048):
        vals=[compare(runs[n],runs[ref]) for n in (64,128,256)]
        passed=all(vals[0][i][k]>vals[1][i][k]>vals[2][i][k] and vals[2][i][k]<=cap for i in (0,1) for k,cap in [('depth_l1',.01),('vector_l1',.02)])
        refs[str(ref)]=dict(metrics=vals,pass_original_gate=passed)
    return dict(frozen_checkpoint_exact=frozen,reference_tests=refs,adjacent={str(n):compare(runs[n],runs[n*2]) for n in (64,128,256,512,1024)},branch_comparison={str(n):branch_compare(runs[n],runs[n*2]) for n in (64,128,256,512,1024)},stage_counts={str(n):len(r['history']) for n,r in runs.items()},max_residual=max(abs(x) for r in runs.values() for row in r['rows'] for x in row['residual']),max_courant=max(max(x[2]) for r in runs.values() for x in r['log']),caps=sum(x['audit'][1] for r in runs.values() for x in r['history']),min_h=min(row['min_h'] for r in runs.values() for row in r['rows']),screen='DIAGNOSTIC_ONLY_NOT_ACTIVATED')

if __name__=='__main__':
    import sys
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True);runs={}
    for n in (64,128,256,512,1024,2048):
        r=trial(n);runs[n]=r;(dest/f'{n}.json').write_text(json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n');print(n,flush=True)
    old=json.loads(Path('evidence/m0r80_raw/thacker.json').read_text());summary=assess(runs,old);(dest/'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2,allow_nan=False)+'\n')
