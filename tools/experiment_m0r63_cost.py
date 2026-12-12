import json,sys,time,resource,platform,subprocess,statistics,hashlib,os
from src.swe_2d_candidate import step
from src.swe_stage_retry import retry_pair
from math import fsum


def fixture(name):
    nx,ny=32,16
    z=tuple(0. if name=='slab' else .001*(i%5) for i in range(nx*ny))
    u=tuple((.05 if 14<=i%nx<18 else 0.,0.,0.) if name=='slab' else (1.-v,.01,.005) for i,v in enumerate(z))
    return z,u


def io():
    try:
        with open('/proc/self/io', encoding='ascii') as stats:
            return {k:int(v) for k,v in (line.split(':') for line in stats) if k in ('read_bytes','write_bytes')}
    except OSError: return None


def execute(name,optimized=False):
    z,u=fixture(name); initial=u; logs=[]; traces=[]; audits=[]; impulses=[]; ticks=[]; skipped=0
    start=time.perf_counter_ns(); cpu=time.process_time_ns(); before=io()
    def stage(s,d,a,cs):
        nonlocal skipped
        # Identical instrumentation in both modes, outside physical computation.
        skipped+=sum(min(s[i][0],s[(i//32)*32+(i+1)%32][0],s[(i//32)*32+(i-1)%32][0])<=0 for i in range(512))
        skipped+=sum(min(s[i][0],s[(i+32)%512][0],s[(i-32)%512][0])<=0 for i in range(512))
        kw={'skip_dry':True} if optimized else {}
        return step(32,16,z,s,.5,.5,d,9.81,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs,face_log=traces,**kw)
    for _ in range(8):
        t=time.perf_counter_ns(); u,b,d,a,m=retry_pair(u,.01,stage,logs); ticks.append(time.perf_counter_ns()-t)
        if d!=.01: raise ArithmeticError('fixed step rejected')
        impulses.append(b); audits.extend(a)
    elapsed=time.perf_counter_ns()-start; cpu=time.process_time_ns()-cpu; after=io()
    residual=tuple(.25*fsum(v[k]-w[k] for v,w in zip(u,initial))-(fsum(b[k-1] for b in impulses) if k else 0.) for k in range(3))
    data=dict(states=u,logs=logs,traces=traces,audits=audits,impulses=impulses,residual=residual,newly_wet=sum(v[0]==0 and w[0]>0 for v,w in zip(initial,u)),dry_stencils=skipped)
    digest=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    assert max(map(abs,residual))<=1e-10 and min(v[0] for v in u)>=0 and (name!='slab' or data['newly_wet']>0)
    return dict(digest=digest,residual=residual,newly_wet=data['newly_wet'],dry_stencils=skipped,wall_ns=elapsed,cpu_ns=cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,io=None if before is None or after is None else {k:after[k]-before[k] for k in before},tick_ns=ticks,world_s_per_wall_s=.08/(elapsed*1e-9))


def experiment():
    out={}
    for name in ('slab','wet'):
        b=execute(name); c=execute(name,True); assert b['digest']==c['digest']
        modes={}
        for phase in ('warm','cold'):
            rows={'base':[],'candidate':[]}
            for i in range(5):
                for m in (('base','candidate') if i%2==0 else ('candidate','base')):
                    opt=m=='candidate'
                    if phase=='warm': r=execute(name,opt)
                    else:
                        t=time.perf_counter_ns(); r=json.loads(subprocess.check_output([sys.executable,'-m','tools.experiment_m0r63_cost','--one',name,m])); r['process_wall_ns']=time.perf_counter_ns()-t
                    assert r['digest']==b['digest']; rows[m].append(r)
            modes[phase]=rows
        out[name]=dict(digest=b['digest'],dry_stencils=b['dry_stencils'],newly_wet=b['newly_wet'],residual=b['residual'],samples=modes)
    return dict(cases=out,host=dict(python=sys.version,platform=platform.platform(),cpu=next((x.split(':',1)[1].strip() for x in open('/proc/cpuinfo') if x.startswith('model name')),None),cpu_max=open('/sys/fs/cgroup/cpu.max').read().strip(),threads=1),limits='local only; process cold, OS cache uncontrolled; warm RSS cumulative; GPU/network/runtime events N/A; no save or full engine test')

if __name__=='__main__':
    if '--one' in sys.argv: print(json.dumps(execute(sys.argv[2],sys.argv[3]=='candidate'),sort_keys=True,separators=(',',':')))
    else: print(json.dumps(experiment(),sort_keys=True,separators=(',',':')))
