"""Compare actual clean-process LC07 outcomes. Pass --python for no-pip venv executable."""
import argparse, ctypes, json, os, socket, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SENTINEL='LC07_SYNTHETIC_PRIVATE_VALUE_DO_NOT_EXPORT'

def invoke(python, script, args=(), extra_fds=()):
    env={'PATH':os.defpath,'LC_ALL':'C','LC07_SECRET_SENTINEL':SENTINEL}
    with tempfile.TemporaryDirectory(prefix='lc07-home-') as home:
        env['HOME']=home
        p=subprocess.run([python,'-I','-S','-B',str(ROOT/'tools'/script),*args],env=env,capture_output=True,text=True,timeout=30,close_fds=True,pass_fds=extra_fds)
        assert not p.stderr and SENTINEL not in p.stdout and str(ROOT) not in p.stdout and home not in p.stdout
        return p.returncode,json.loads(p.stdout)

def run(python):
    # No connection or external network request: demonstrate bare socket creation before filter.
    libc=ctypes.CDLL(None,use_errno=True);before=[]
    for f in (2,10,1):
        ctypes.set_errno(0);fd=libc.socket(f,1,0);before.append({'created':fd>=0,'errno':ctypes.get_errno()})
        if fd>=0:os.close(fd)
    rows={}
    rc,base=invoke(python,'lc07_reproduce.py');assert rc==0 and base['status']=='PASS'
    for name,args in [('normal_serial',[]),('normal_partition',['--partition','2x2']),('low_serial',['--low']),('low_partition',['--low','--partition','2x2'])]:
        rc,d=invoke(python,'lc07_kernel_reproduce.py',args);assert rc==0 and d['result']==base['result'];assert d['kernel_socket_errno']==[1]*4 and d['child_socket_errno']==[1]*3
        if name.startswith('low'):assert d['cpu_count']==1 and 0<d['as_limit_bytes']<=134217728
        rows[name]=d
    rejected={}
    with tempfile.TemporaryDirectory() as d:
        for name,args,code in [('missing_source',['--root',d],'SOURCE_MISSING'),('simulated_sqlite',['--simulate-missing-sqlite'],'SQLITE_UNAVAILABLE'),('simulated_seccomp',['--simulate-missing-seccomp'],'KERNEL_FILTER_UNAVAILABLE')]:
            rc,r=invoke(python,'lc07_kernel_reproduce.py',args);assert rc==3 and r['code']==code and r['repair'];rejected[name]=r
    return before,base,rows,rejected

def main():
    p=argparse.ArgumentParser();p.add_argument('--python',default=sys.executable);a=p.parse_args()
    before,base,rows,rejected=run(a.python)
    a_sock,b_sock=socket.socketpair()
    try:
        rc,r=invoke(a.python,'lc07_kernel_reproduce.py',extra_fds=(a_sock.fileno(),));assert rc==3 and r['code']=='INHERITED_SOCKET';rejected['inherited_socket']=r
    finally:a_sock.close();b_sock.close()
    print(json.dumps(dict(before_filter=before,baseline=base,profiles=rows,rejected=rejected,scope='same host, kernel socket syscall denial only'),sort_keys=True))
if __name__=='__main__':main()
