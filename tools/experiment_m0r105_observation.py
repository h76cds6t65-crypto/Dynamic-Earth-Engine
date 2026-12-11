import hashlib,json,statistics,sys,time
from pathlib import Path
from src.integrated_hydrology_observation import integrate
from tools.experiment_m0r103_transect import run as run103
from tools.experiment_m0r104_wet import run as run104
PINS={'M0R30-source':'62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0','M0R103-transect':'6b4b4c9d2e303b0820b180cb708ae88631f9556eebcd8063fb7b66494adc4617','M0R104-wet':'db4060ad2ed8a6ba275f9bd10a2e7e1fe88f1220312529f41df924fda03254ce'}
def load(root=Path('evidence')):
    result=[]
    for name,sha in PINS.items():
        raw=(root/(name+'.json')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('artifact digest '+name)
        result.append(json.loads(raw))
    return result

def run():
    s,t,w=load(); p=Path('evidence/M0R30-source.json')
    assert json.loads(json.dumps(run103(p)))==t
    assert json.loads(json.dumps(run104(p)[0]))==w
    a=integrate(s,t,w,indexed=False); b=integrate(s,t,w,indexed=True); assert a==b
    return dict(artifact_sha256=PINS,parent_replays_equal=True,join_equal=True,**a)

def benchmark():
    args=load(); assert integrate(*args,indexed=False)==integrate(*args,indexed=True)
    pairs=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            begin=time.perf_counter_ns()
            for _ in range(20): integrate(*args,indexed=mode)
            row['indexed' if mode else 'linear']=time.perf_counter_ns()-begin
        pairs.append(row)
    ratios=[p['indexed']/p['linear'] for p in pairs]; median=statistics.median(ratios); faster=sum(r<1 for r in ratios)
    return dict(scope='20 repeats per arm, full integration and validation on prepared artifacts; excludes file load and independent parent replays',python=sys.version,pairs_ns=pairs,median_ratio=median,faster=faster,adopt=median<=.9 and faster>=4)
if __name__=='__main__': print(json.dumps(benchmark() if '--benchmark' in sys.argv else run(),sort_keys=True,indent=2))
