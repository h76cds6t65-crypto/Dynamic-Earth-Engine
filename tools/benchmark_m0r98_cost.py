"""Fresh-process scaling, cold/warm pairs, and isolated Python heap probes."""
import json,os,subprocess,sys


def call(n,mask,steps,cache,stream,*args):
    cmd=[sys.executable,'-m','tools.experiment_m0r98_cost',str(n),mask,str(steps),str(cache),str(stream),*args]
    return json.loads(subprocess.check_output(cmd,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},timeout=120))


def compare(a,b):
    assert a['science']==b['science']


def benchmark():
    scaling=[]
    for n in (4,6,8):
        for mask in ('coarse','checker'):
            a=call(n,mask,4,0,0); b=call(n,mask,4,1,1);compare(a,b)
            scaling.append({'baseline':a,'combined':b});print('scale',n,mask,file=sys.stderr,flush=True)
    growth=call(6,'checker',8,1,1)
    assert growth['science']['stats'][:4]==scaling[3]['combined']['science']['stats']
    print('growth',file=sys.stderr,flush=True)
    cold=[]
    for i in range(5):
        p={}
        for mode in ((0,1) if i%2==0 else (1,0)):p[str(mode)]=call(6,'checker',4,mode,mode)
        compare(p['0'],p['1']);cold.append(p);print('cold',i,file=sys.stderr,flush=True)
    warm=call(6,'checker',4,0,0,'--warm')
    for p in warm:compare(p['0'],p['1'])
    arms={f'{c}{s}':call(6,'checker',4,c,s) for c,s in ((0,0),(1,0),(0,1),(1,1))}
    for v in arms.values():compare(v,arms['00'])
    heap={str(s):call(6,'checker',4,1,s,'--heap') for s in (0,1)};compare(heap['0'],heap['1'])
    print('heap',file=sys.stderr,flush=True)
    return dict(scaling=scaling,growth=growth,cold=cold,warm=warm,arms=arms,heap=heap,platform=sys.platform,python=sys.version,screen='BOUNDED_DIAGNOSTIC_NOT_FORMAL_PERFORMANCE')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True,indent=2))
