"""Offline opt-in exact Fraction GCD experiment, Linux GMP ABI only."""
import ctypes as C
import ctypes.util
import math
from contextlib import contextmanager

ORIGINAL = math.gcd
MIN_BITS = 4096

class MPZ(C.Structure):
    _fields_ = [('alloc', C.c_int), ('size', C.c_int), ('limbs', C.POINTER(C.c_ulong))]

class Backend:
    def __init__(self):
        name = ctypes.util.find_library('gmp')
        if not name:
            raise OSError('libgmp unavailable')
        lib = C.CDLL(name)
        p = C.POINTER(MPZ)
        def bind(name, args, result=None):
            f = getattr(lib, '__gmpz_'+name)
            f.argtypes, f.restype = args, result
            return f
        self.init = bind('init',[p]); self.clear = bind('clear',[p])
        self.load = bind('import',[p,C.c_size_t,C.c_int,C.c_size_t,C.c_int,C.c_size_t,C.c_void_p])
        self.export = bind('export',[C.c_void_p,C.POINTER(C.c_size_t),C.c_int,C.c_size_t,C.c_int,C.c_size_t,p],C.c_void_p)
        self.gcd = bind('gcd',[p,p,p]); self.calls = 0

    def __call__(self,*args):
        if len(args)!=2 or any(type(v) is not int for v in args):
            return ORIGINAL(*args)
        a,b = args
        if min(a.bit_length(),b.bit_length()) < MIN_BITS:
            return ORIGINAL(a,b)
        self.calls += 1
        x,y,z = MPZ(),MPZ(),MPZ()
        for v in (x,y,z): self.init(C.byref(v))
        try:
            for v,n in ((x,a),(y,b)):
                raw = abs(n).to_bytes((n.bit_length()+7)//8,'big')
                self.load(C.byref(v),len(raw),1,1,1,0,raw)
            self.gcd(C.byref(z),C.byref(x),C.byref(y))
            buf = C.create_string_buffer((min(a.bit_length(),b.bit_length())+7)//8)
            count = C.c_size_t()
            self.export(buf,C.byref(count),1,1,1,0,C.byref(z))
            return int.from_bytes(buf.raw[:count.value],'big')
        finally:
            for v in (x,y,z): self.clear(C.byref(v))

@contextmanager
def scoped(gcd):
    """Single-threaded diagnostic only: math.gcd is process-global."""
    old = math.gcd
    math.gcd = gcd
    try:
        yield
    finally:
        math.gcd = old
