"""Shared lossless segment codec extracted unchanged from R02-13."""
from hashlib import sha256
import json
import zlib
from src.m0 import canonical

MAX_BYTES=8*1024*1024
MAX_ROWS=4


def encode(rows,level=6):
    raw=canonical(rows).encode('utf-8')
    if not 1<=len(rows)<=MAX_ROWS or len(raw)>MAX_BYTES:raise ValueError('segment bound')
    return len(raw),sha256(raw).hexdigest(),zlib.compress(raw,level)


def decode(record):
    lo,hi,n,pin,blob=record
    if not (0<=lo<=hi<lo+MAX_ROWS and 0<n<=MAX_BYTES and len(blob)<=MAX_BYTES+65536):raise ValueError('segment bound')
    d=zlib.decompressobj()
    try:raw=d.decompress(blob,n+1)
    except zlib.error as e:raise ValueError('segment compression') from e
    if len(raw)!=n or not d.eof or d.unconsumed_tail or d.unused_data or sha256(raw).hexdigest()!=pin:raise ValueError('segment integrity')
    rows=json.loads(raw)
    if canonical(rows).encode('utf-8')!=raw or len(rows)!=hi-lo+1 or any(type(r) is not list or len(r)!=3 or type(r[0]) is not int or r[0]!=lo+i for i,r in enumerate(rows)):raise ValueError('segment sequence')
    return tuple(tuple(r) for r in rows)
