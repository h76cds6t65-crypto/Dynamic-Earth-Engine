"""Same-host low-resource partition choice; process startup + fixture, not throughput."""
import argparse,json,statistics,sys,time
from experiment_m0r257_lc07 import invoke
p=argparse.ArgumentParser();p.add_argument('--python',default=sys.executable);a=p.parse_args()
rows={'serial':[],'2x2':[]};expected=None
for i in range(5):
    for mode in (('serial','2x2') if i%2==0 else ('2x2','serial')):
        start=time.perf_counter_ns();rc,d=invoke(a.python,'lc07_kernel_reproduce.py',['--low','--partition',mode]);elapsed=(time.perf_counter_ns()-start)/1e6
        assert rc==0 and d['cpu_count']==1 and d['kernel_socket_errno']==[1]*4
        if expected is None:expected=d['result']
        assert d['result']==expected;rows[mode].append(elapsed)
med={k:statistics.median(v) for k,v in rows.items()}
print(json.dumps(dict(samples_ms=rows,median_ms=med,serial_over_partition=med['serial']/med['2x2'],serial_wins=sum(a<b for a,b in zip(rows['serial'],rows['2x2'])),scope='same-host constrained launch plus fixture'),sort_keys=True))
