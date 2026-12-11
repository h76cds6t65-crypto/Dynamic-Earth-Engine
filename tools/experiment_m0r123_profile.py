"""Independent representative offline workload profiling, no runtime modifications."""
import argparse,gzip,hashlib,io,json,math,platform,random,resource,statistics,subprocess,sys,time,tracemalloc,zlib
from pathlib import Path
from src.mixed_ledger_candidate import Ledger,line
from src.evolution_view_candidate import pack,seek
from src.m0 import digest
from tools import experiment_m0r119_exchange as ex,experiment_m0r122_chemistry as chem
from src.cross_owner_exchange_candidate import compile_batch
from src.chemistry_candidate import step
NAMES=('exchange','chemistry','view')
PIN='b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf'
def prepare(name):
    r=random.Random(123)
    if name=='exchange':return [ex.fixture(r,16) for _ in range(32)]
    if name=='chemistry':return [chem.fixture(r,8) for _ in range(32)]
    if name=='view':
        raw=Path('evidence/M0R114-evolution.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('view pin')
        return {k:v['frames'] for k,v in json.loads(raw)['streams'].items()}
    raise ValueError(name)
def receipts(name,data):
    if name=='exchange':return [compile_batch(*a) for a in data]
    if name=='chemistry':return [step(*a) for a in data]
    return [{'stream':k,'records':pack(v)} for k,v in sorted(data.items())]
def verify(name,data,rows):
    if name=='exchange':
        assert rows==[ex.oracle(a) for a in data]
    elif name=='chemistry':
        for a,r in zip(data,rows):chem.oracle(a,r)
    else:
        for row in rows:
            fs=data[row['stream']];h=[digest(f) for f in fs]
            assert [seek(row['records'],j,h) for j in range(len(fs))]==fs

def measure(name,level,data=None,heap=False):
    phase={k:0 for k in ('prepare','receipt','encode_hash','compress','decompress','decode')}
    def timed(k,f,*a,**kw):
        t=time.perf_counter_ns();v=f(*a,**kw);phase[k]+=time.perf_counter_ns()-t;return v
    if heap:tracemalloc.start()
    start=time.perf_counter_ns();cpu=time.process_time_ns()
    if data is None:data=timed('prepare',prepare,name)
    rows=timed('receipt',receipts,name,data)
    buf=io.BytesIO();writer=gzip.GzipFile(fileobj=buf,mode='wb',mtime=0,compresslevel=level);h=hashlib.sha256();raws=[]
    def encode(row):
        raw=line(row);h.update(raw);return raw
    for row in rows:
        raw=timed('encode_hash',encode,row);raws.append(raw);timed('compress',writer.write,raw)
    timed('compress',writer.close);blob=buf.getvalue()
    decoded=timed('decompress',gzip.decompress,blob)
    obj=timed('decode',lambda: [json.loads(x) for x in decoded.splitlines()]);wall=time.perf_counter_ns()-start;cpu=time.process_time_ns()-cpu
    peak=tracemalloc.get_traced_memory()[1] if heap else None
    if heap:tracemalloc.stop()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert decoded==b''.join(raws) and hashlib.sha256(decoded).hexdigest()==h.hexdigest() and obj==json.loads(json.dumps(rows))
    verify(name,data,rows)
    ref=Ledger(True)
    for row in rows:ref.append(row)
    refblob,refhash,refsize=ref.finish()
    assert decoded==gzip.decompress(refblob) and h.hexdigest()==refhash and len(decoded)==refsize
    if level==6:assert blob==refblob
    return dict(name=name,level=level,rows=len(rows),sha256=h.hexdigest(),gzip_sha256=hashlib.sha256(blob).hexdigest(),raw_bytes=len(decoded),gzip_bytes=len(blob),wall_ns=wall,cpu_ns=cpu,phase_ns=phase,peak_rss_kib=rss,heap_peak_bytes=peak)

def summarize(pairs):
    out={}
    for key,ps in pairs.items():
        a=[p['6'] for p in ps];b=[p['3'] for p in ps];ratios=[y['wall_ns']/x['wall_ns'] for x,y in zip(a,b)]
        for x,y in zip(a,b):assert (x['sha256'],x['raw_bytes'],x['rows'])==(y['sha256'],y['raw_bytes'],y['rows'])
        out[key]=dict(median_ratio=statistics.median(ratios),faster_pairs=sum(v<1 for v in ratios),median_wall_ns=[statistics.median(v['wall_ns'] for v in q) for q in (a,b)],p95_wall_ns=[max(v['wall_ns'] for v in q) for q in (a,b)],gzip_ratio=max(y['gzip_bytes']/x['gzip_bytes'] for x,y in zip(a,b)),rss_ratio=statistics.median(v['peak_rss_kib'] for v in b)/statistics.median(v['peak_rss_kib'] for v in a),baseline_compression_fraction=statistics.median(v['phase_ns']['compress']/v['wall_ns'] for v in a),raw_bytes=a[0]['raw_bytes'],gzip_bytes=[a[0]['gzip_bytes'],b[0]['gzip_bytes']],sha256=a[0]['sha256'])
    return out

def child(name,level,heap=False):
    args=[sys.executable,'-m','tools.experiment_m0r123_profile','one',name,str(level)]
    if heap:args+=['--heap']
    return json.loads(subprocess.check_output(args))
def run(names=NAMES):
    pairs={};heaps={}
    for name in names:
        for scope in ('cold','warm'):
            data=prepare(name) if scope=='warm' else None
            if scope=='warm':measure(name,6,data);measure(name,3,data)
            ps=[]
            for i in range(5):
                row={}
                for level in ((6,3) if i%2==0 else (3,6)):
                    row[str(level)]=child(name,level) if scope=='cold' else measure(name,level,data)
                ps.append(row)
            pairs[name+'/'+scope]=ps
        heaps[name]={str(level):child(name,level,True) for level in (6,3)}
    summary=summarize(pairs);trigger=any(v['baseline_compression_fraction']>=.05 for k,v in summary.items() if k.endswith('/warm'))
    adopted=trigger and all(v['median_ratio']<=.9 and v['faster_pairs']>=4 and v['gzip_ratio']<=1.02 and v['rss_ratio']<=1.1 for v in summary.values())
    return dict(parent='b978257da737ef3953f5ff8d024d221b61258290',environment=dict(python=sys.version,platform=platform.platform(),zlib=zlib.ZLIB_RUNTIME_VERSION,cpu=Path('/proc/cpuinfo').read_text().split('model name')[1].splitlines()[0].strip(': \t') if Path('/proc/cpuinfo').exists() else None),pairs=pairs,heap_samples=heaps,summary=summary,trigger=trigger,adoption_screen_pass=adopted,scope='offline in-memory independent workloads; warm RSS process cumulative; no formal W27, global or disk performance')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['one','run']);p.add_argument('name',nargs='?',choices=NAMES);p.add_argument('level',nargs='?',type=int,choices=[3,6]);p.add_argument('--heap',action='store_true');a=p.parse_args()
    print(json.dumps(run((a.name,) if a.name else NAMES) if a.mode=='run' else measure(a.name,a.level,heap=a.heap),sort_keys=True,separators=(',',':'),allow_nan=False))
