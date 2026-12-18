"""Single-process, fail-closed Node bridge. Only the pinned I62 calls are routed."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import selectors
import subprocess
import threading
import time

CAP = 16*1024*1024


class Bridge:
    def __init__(self, root, *, check=False):
        self.directory = root/'I62/overlay'
        self.registry = root/'I33/positive/tools/m0r268_material_registry.js'
        self.check = check
        self.process = None
        self.seq = 0
        self.checked = 0

    def close(self):
        p, self.process = self.process, None
        if p is not None:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()

    def exchange(self, name, payload, timeout):
        if self.process is None:
            self.process = subprocess.Popen(['node',Path(__file__).with_suffix('.cjs'),
                                             self.directory,self.registry],
                                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
            self.seq = 0
            os.set_blocking(self.process.stdin.fileno(), False)
            os.set_blocking(self.process.stdout.fileno(), False)
        p = self.process
        self.seq += 1
        message = memoryview((json.dumps([self.seq,name,payload])+'\n').encode())
        if len(message)>CAP:
            raise ValueError('worker input cap')
        deadline = time.monotonic()+timeout
        buf = bytearray()
        with selectors.DefaultSelector() as selector:
            selector.register(p.stdin,selectors.EVENT_WRITE)
            while message:
                if not selector.select(max(0,deadline-time.monotonic())):
                    raise TimeoutError('worker write')
                message = message[os.write(p.stdin.fileno(),message):]
            selector.unregister(p.stdin)
            selector.register(p.stdout,selectors.EVENT_READ)
            while not buf.endswith(b'\n'):
                if not selector.select(max(0,deadline-time.monotonic())):
                    raise TimeoutError('worker read')
                chunk = os.read(p.stdout.fileno(),65536)
                if not chunk or len(buf)+len(chunk)>CAP:
                    raise RuntimeError('truncated or oversized worker reply')
                buf.extend(chunk)
        n,out = json.loads(buf)
        if type(n) is not int or n!=self.seq or type(out) is not str:
            raise RuntimeError('foreign worker reply')
        return out

    def run(self,args,*,input,text,capture_output,check,timeout):
        if not (len(args)==3 and args[0]=='node' and Path(args[1]).parent==self.directory
                and Path(args[1]).name in {'native_b.cjs','native_local.cjs','native_friction.cjs'}
                and Path(args[2])==self.registry and text and capture_output and check
                and type(input) is str and timeout==15):
            raise ValueError('unexpected worker call')
        try:
            output = self.exchange(Path(args[1]).name,input,timeout)
            if self.check:
                original = subprocess.run(args,input=input,text=True,capture_output=True,
                                          check=True,timeout=timeout)
                if original.stdout!=output:
                    raise ValueError('Node output differs from standalone')
                self.checked += 1
            return subprocess.CompletedProcess(args,0,stdout=output,stderr='')
        except BaseException:
            self.close()
            raise

    @contextmanager
    def installed(self):
        import layered, coupled, friction
        modules = layered,coupled,friction
        if threading.active_count()!=1 or any(mod.subprocess is not subprocess for mod in modules):
            raise RuntimeError('isolated process required')
        try:
            for mod in modules:
                mod.subprocess = self
            yield self
        finally:
            for mod in modules:
                mod.subprocess = subprocess
            self.close()
