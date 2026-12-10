"""Lossless offline canonical JSONL ledger with optional incremental gzip."""
import gzip, hashlib, io, json
from dataclasses import asdict, is_dataclass
from fractions import Fraction


def encode(value):
    if isinstance(value, Fraction):
        return {'$fraction':[hex(value.numerator),hex(value.denominator)]}
    if is_dataclass(value):
        return asdict(value)
    raise TypeError(type(value).__name__)


def decode(value):
    if set(value)=={'$fraction'}:
        n,d=value['$fraction']
        return Fraction(int(n,16),int(d,16))
    return value


def line(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False,default=encode)+'\n').encode('utf-8')


class Ledger:
    def __init__(self, streaming):
        if type(streaming) is not bool: raise ValueError('streaming')
        self.streaming=streaming; self.buffer=io.BytesIO(); self.pending=[]
        self.writer=gzip.GzipFile(fileobj=self.buffer,mode='wb',mtime=0,compresslevel=6)
        self.hash=hashlib.sha256(); self.size=0; self.closed=False
        self.max_pending=0
    def append(self,value):
        if self.closed:raise ValueError('closed')
        raw=line(value);self.hash.update(raw);self.size+=len(raw)
        if self.streaming:
            self.writer.write(raw); self.max_pending=max(self.max_pending,len(raw))
        else:
            self.pending.append(raw);self.max_pending=self.size
        return len(raw)
    def finish(self):
        if self.closed:raise ValueError('closed')
        if not self.streaming:
            self.writer.write(b''.join(self.pending));self.pending.clear()
        self.writer.close();self.closed=True
        return self.buffer.getvalue(),self.hash.hexdigest(),self.size
