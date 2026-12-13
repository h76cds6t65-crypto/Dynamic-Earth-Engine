"""Read-only, replay-bound synthetic deep-time export; never advances native time."""
import json
from src.m0 import canonical, digest
from src.m0_v2 import tx
from src.m0_v19 import replay
from src.deep_frame_reference import Stamp, EPOCH, MAX_NS
from src.spacetime import decode_tick, ns

REV='e283-native-receipt-clock-v1'

def require(ok,msg):
    if not ok: raise ValueError(msg)

def encode_ticks(offset,ticks,*,memo=False):
    ns(offset)
    result=[];cache={}
    for t in ticks:
        ns(t)
        if memo and t in cache: result.append(cache[t]);continue
        s=Stamp(EPOCH,offset+t).encode()[1]
        if memo: cache[t]=s
        result.append(s)
    return tuple(result)

def export(world, offset, local_max):
    ns(offset);ns(local_max);ns(offset+local_max)
    with tx(world.db):
        s,chain=replay(world.db,world.profile,partition=world.partition)
        raw,h,ident=world._row()
        require((raw,h)==(canonical(s),chain),'native head mismatch')
        require(s['tick']<=local_max,'head outside window')
        records=[]
        for v,receipt in world.db.execute('SELECT version,receipt FROM journal19 ORDER BY version'):
            r=json.loads(receipt);t=ns(r['tick'])
            require(t<=local_max and r['version']==v,'receipt range/version')
            records.append(dict(version=v,native_ns=str(t),receipt_sha256=digest(r)))
        ticks=encode_ticks(offset,[int(r['native_ns']) for r in records])
        for r,t in zip(records,ticks):r['deep_ns']=t
        body=dict(format=REV,manifest=dict(epoch=EPOCH,unit='ns',offset_ns=str(offset),local_max_ns=str(local_max),identity=json.loads(ident),head_version=s['version'],head_tick_ns=str(s['tick']),state_sha256=digest(s),chain_sha256=chain),records=records)
        return canonical(body),digest(body)

def load(raw,expected_pin):
    require(type(raw) is str and type(expected_pin) is str,'encoding/pin')
    b=json.loads(raw)
    require(canonical(b)==raw and digest(b)==expected_pin,'canonical or pin mismatch')
    require(type(b) is dict and set(b)=={'format','manifest','records'} and b['format']==REV,'format')
    m=b['manifest'];require(type(m) is dict and set(m)=={'epoch','unit','offset_ns','local_max_ns','identity','head_version','head_tick_ns','state_sha256','chain_sha256'},'manifest fields')
    require(m['epoch']==EPOCH and m['unit']=='ns','epoch/unit')
    a=decode_tick(m['offset_ns']);limit=decode_tick(m['local_max_ns']);ns(a+limit)
    end=decode_tick(m['head_tick_ns']);require(end<=limit,'head range')
    from src.m0_v19 import identity
    require(type(m['identity']) is dict and m['identity']==identity(m['identity'].get('profile')),'identity')
    def pin(x):return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
    require(pin(m['state_sha256']) and pin(m['chain_sha256']),'head pins')
    rows=b['records'];require(type(rows) is list and type(m['head_version']) is int and m['head_version']==len(rows),'length')
    last=0
    for v,r in enumerate(rows,1):
        require(type(r) is dict and set(r)=={'version','native_ns','deep_ns','receipt_sha256'} and type(r['version']) is int and r['version']==v and pin(r['receipt_sha256']),'record fields')
        t=decode_tick(r['native_ns']);d=Stamp.decode(EPOCH,r['deep_ns']).ns
        require(last<=t<=limit and d-a==t,'clock mapping/order');last=t
    require(last==end,'head tick')
    return b

def verify_against(world,raw,expected_pin):
    b=load(raw,expected_pin);m=b['manifest']
    require(export(world,int(m['offset_ns']),int(m['local_max_ns']))==(raw,expected_pin),'native source mismatch')
    return b
