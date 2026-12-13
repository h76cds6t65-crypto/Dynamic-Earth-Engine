"""LC07 local Linux kernel socket denial; not a hostile-code sandbox."""
import argparse
import ctypes as C
import errno
import importlib.abc
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys

DENY = ('socket','socketpair','connect','bind','listen','accept','accept4',
        'sendto','sendmsg','sendmmsg','recvfrom','recvmsg','recvmmsg',
        'shutdown','setsockopt','getsockopt','getpeername','getsockname','io_uring_setup')

def emit(code, repair):
    print(json.dumps({'status':'BLOCKED','code':code,'repair':repair},sort_keys=True))
    return 3

def install_filter():
    lib=C.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[C.c_uint32];lib.seccomp_init.restype=C.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[C.c_char_p];lib.seccomp_syscall_resolve_name.restype=C.c_int
    lib.seccomp_rule_add.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_uint];lib.seccomp_rule_add.restype=C.c_int
    lib.seccomp_load.argtypes=[C.c_void_p];lib.seccomp_load.restype=C.c_int
    lib.seccomp_release.argtypes=[C.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000)
    if not ctx: raise RuntimeError('init')
    try:
        for name in DENY:
            nr=lib.seccomp_syscall_resolve_name(name.encode())
            if nr<0 or lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0): raise RuntimeError('rule')
        if lib.seccomp_load(ctx): raise RuntimeError('load')
    finally: lib.seccomp_release(ctx)

def probes():
    libc=C.CDLL(None,use_errno=True)
    out=[]
    for family in (2,10,1):
        C.set_errno(0);fd=libc.socket(family,1,0);err=C.get_errno()
        if fd>=0:os.close(fd)
        if (fd,err)!=(-1,errno.EPERM):raise RuntimeError('socket allowed or unexpected errno')
        out.append(err)
    fds=(C.c_int*2)();C.set_errno(0);ret=libc.socketpair(1,1,0,fds);err=C.get_errno()
    if ret==0:
        for fd in fds:os.close(fd)
    if (ret,err)!=(-1,errno.EPERM):raise RuntimeError('socketpair allowed')
    return out+[err]

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--partition',choices=['serial','2x2'],default='serial');p.add_argument('--low',action='store_true');p.add_argument('--simulate-missing-sqlite',action='store_true');p.add_argument('--simulate-missing-seccomp',action='store_true');a=p.parse_args()
    if sys.platform!='linux' or os.uname().machine!='x86_64':return emit('KERNEL_PROFILE_UNAVAILABLE','Use supported Linux x86-64 host')
    # No inherited socket descriptors, including stdio. /proc list may include a transient fd.
    try:
        for fd in os.listdir('/proc/self/fd'):
            try: mode=os.fstat(int(fd)).st_mode
            except OSError as exc:
                if exc.errno==errno.EBADF:continue
                raise
            if stat.S_ISSOCK(mode):return emit('INHERITED_SOCKET','Launch with closed extra descriptors and local stdio')
        if a.low:
            allowed=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(allowed)})
            cap=128*1024*1024;soft,hard=resource.getrlimit(resource.RLIMIT_AS)
            if soft!=resource.RLIM_INFINITY:cap=min(cap,soft)
            resource.setrlimit(resource.RLIMIT_AS,(cap,hard))
            if len(os.sched_getaffinity(0))!=1 or resource.getrlimit(resource.RLIMIT_AS)[0]>128*1024*1024:raise RuntimeError('limits')
    except (OSError,ValueError,RuntimeError):return emit('RESOURCE_PROFILE_UNAVAILABLE','Check procfs, CPU affinity and memory limit permissions')
    try:
        if a.simulate_missing_seccomp:raise OSError('injected library absence')
        install_filter();local=probes()
        child_code='import ctypes as c,json; l=c.CDLL(None,use_errno=True); print(json.dumps([(l.socket(f,1,0),c.get_errno()) for f in (2,10,1)]))'
        child=subprocess.run([sys.executable,'-I','-S','-B','-c',child_code],env={'PATH':os.defpath,'LC_ALL':'C'},capture_output=True,text=True,timeout=10,close_fds=True)
        if child.returncode or child.stderr or json.loads(child.stdout)!=[[-1,errno.EPERM]]*3:raise RuntimeError('child probe')
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):return emit('KERNEL_FILTER_UNAVAILABLE','Install libseccomp.so.2 and allow filter loading; do not bypass')
    # Existing runner's own audit hook remains in force; wrap only its structured output.
    import contextlib,io
    sys.path.insert(0,str(Path(__file__).resolve().parent));import lc07_reproduce as base
    if a.simulate_missing_sqlite:
        class MissingSQLite(importlib.abc.MetaPathFinder):
            def find_spec(self,fullname,path=None,target=None):
                if fullname=='sqlite3':raise ModuleNotFoundError('injected sqlite import absence')
        sys.modules.pop('sqlite3',None);sys.meta_path.insert(0,MissingSQLite())
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        rc=base.run(a.root,None if a.partition=='serial' else (2,2))
    d=json.loads(out.getvalue());d['kernel_guard']='libseccomp_socket_syscalls';d['kernel_socket_errno']=local;d['child_socket_errno']=[errno.EPERM]*3;d['low_profile']=a.low
    d['cpu_count']=len(os.sched_getaffinity(0));d['as_limit_bytes']=resource.getrlimit(resource.RLIMIT_AS)[0]
    print(json.dumps(d,sort_keys=True));return rc

if __name__=='__main__':sys.exit(main())
