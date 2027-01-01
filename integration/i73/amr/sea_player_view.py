# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Offline, engine-side allowlist for committed I73 water observations.

A local operator supplies the actor, location and delivery ledger. A player may
only ask for an observed event. Never serialize input records or a raw history.
No authentication service, changes to the world, or authority over commands.
"""
from contextlib import closing
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import json
import struct
from pathlib import Path

from basin_accounts import q
from parallel_replay import ro
from restore_sea import coverage
from run_basin import LOCAL, MS, LocalBasin, bound, need
from sea_sections import BULK

KINDS = ('L1', 'L2')
SCHEMA = 'shanhe.water/1'


@dataclass(frozen=True)
class Seat:
    actor: str
    role: str
    location: int
    world: str
    now_ns: int
    writer: str


@dataclass(frozen=True)
class Notice:
    actor: str
    role: str
    location: int
    world: str
    seq: int
    cell: int
    arrival_ns: int
    writer: str


def allowed(seat, ledger, world, seq, n, trust):
    # Ledger belongs to one authenticated restore. Bind each grant to an event.
    if (type(trust) is not str or not trust or seat.writer != trust
        or world not in KINDS or seat.world != world
        or type(n) is not int or n!=5*int(world[1])
        or type(seat.actor) is not str or not seat.actor.strip()
        or seat.role not in ('resident','observer')
        or type(seat.location) is not int or not 0 <= seat.location < n*n
        or type(seq) is not int or not 1 <= seq <= 1000
        or type(seat.now_ns) is not int or not seq*MS <= seat.now_ns):
        raise PermissionError('observation unavailable')
    cells = {row.cell for row in ledger
             if row.writer == trust and (row.actor,row.role,row.world,row.location)==
                (seat.actor,seat.role,seat.world,seat.location)
             and type(row.location) is type(row.cell) is type(row.seq) is int
             and row.seq==seq and 0<=row.cell<n*n and type(row.arrival_ns) is int
             and seq*MS<=row.arrival_ns<=seat.now_ns}
    if not cells:
        raise PermissionError('observation unavailable')
    return cells


def project(core, event, visible, factor):
    """Project only visible cells and internal faces with two visible owners."""
    n=5*factor
    parents=core.surface.mapping['parents']
    ids=[parents[k][0] for k in core.keys]
    need(sorted(ids)==list(range(n*n)) and visible<=set(ids), 'grid support')
    state=event['state']['core']
    cells=[]
    for i,cid in enumerate(ids):
        if cid not in visible:
            continue
        area=core.area[i]
        need(area==parents[core.keys[i]][1]==F(1,factor**2), 'cell area')
        active,sub,_=state['layers'][i]
        bulk=F()
        for mat,amount in active+sub:
            need(type(mat) is int and 0<=mat<len(BULK),'material')
            bulk+=BULK[mat]*q(amount)
        depth=q(state['stocks'][i][0])/area
        need(depth>=0,'water depth')
        cells.append(dict(id=cid,area_m2=float(area),bed_m=float(core.datum[i]+bulk/area),
                          depth_m=float(depth)))
    rates=[]
    tr=event['receipt']['transport']
    for fi,(edge,paid) in enumerate(zip(core.surface.mesh.faces,tr['faces'],strict=True)):
        i,j,left,right=paid
        need(edge[:2]==(i,j) and left[0]==right[0],'shared face')
        if j is None or ids[i] not in visible or ids[j] not in visible:
            continue
        a,b=ids[i],ids[j]
        frame=edge[3]
        need((b%n-a%n,a//n-b//n)==(frame.nx,frame.ny),'normal')
        # The receipt stores paid volume, NOT velocity or suspended mass.
        rates.append(dict(id=fi,a=a,b=b,m3_s=float(q(left[0])*10**9/MS)))
    return sorted(cells,key=lambda c:c['id']),rates


class WaterReader:
    def __init__(self,base,manifest,manifest_pin,world):
        raw=Path(manifest).read_bytes()
        need(world in KINDS and sha256(raw).hexdigest()==manifest_pin,'source')
        doc=json.loads(raw)
        coverage(doc)
        rec=doc['worlds'][world]
        self.directory=Path(base).resolve()/world/'world'
        self.trust=rec['writer']['sha256']
        self.path,self.w=bound(self.directory,self.trust)
        self.f=int(world[1])
        self.world=world
        self.origin=LocalBasin(Path(base).resolve()/'root',self.f)
        need(self.w==rec['world'] and self.w['steps']==1000 and self.w['factor']==self.f
             and self.w['model']==LOCAL and self.w['context']==self.origin.context
             and rec['proof']['head']==self.w['head'] and rec['proof']['full_chain']=='PASS',
             'wrong model, branch or replay')

    def read(self,seat,ledger,seq):
        cells=allowed(seat,ledger,self.world,seq,self.f*5,self.trust)
        need(bound(self.directory,self.trust)==(self.path,self.w),'source changed')
        with closing(ro(self.path)) as db:
            prior,digest,body=db.execute(
                'select prev.hash,e.hash,e.body from epoch_events e join epoch_events prev '
                'on prev.seq=e.seq-1 where e.seq=?',(seq,)).fetchone()
        event=json.loads(body)
        s=event['state']
        need(sha256(body.encode()).hexdigest()==digest and event['prior']==prior
             and event['kind']=='advance' and event['request']['dt_ns']==MS
             and event['seq']==seq and event['epoch']==0
             and event['tick']==s['tick']==s['core']['tick']==seq*MS
             and s['context']==self.w['context'] and s['model']==LOCAL,'event')
        data,faces=project(self.origin.compact.core,event,cells,self.f)
        need(bound(self.directory,self.trust)==(self.path,self.w),'source changed')
        # Keep history and the unfiltered event digest on the operator side.
        view=dict(schema=SCHEMA,world=self.world,model=LOCAL,generation=0,seq=seq,
                  tick_ns=seq*MS,dt_ns=MS,n=self.f*5,side_m=5,cells=data,faces=faces)
        def fp(x):
            return struct.pack('>d',x).hex()
        fields=[SCHEMA,self.world,LOCAL,0,seq,seq*MS,MS,self.f*5,5,
                [[c['id'],fp(c['area_m2']),fp(c['bed_m']),fp(c['depth_m'])] for c in data],
                [[p['id'],p['a'],p['b'],fp(p['m3_s'])] for p in faces]]
        raw=json.dumps(fields,separators=(',',':')).encode()
        view['view_sha256']=sha256(raw).hexdigest()
        return view,dict(view_sha256=view['view_sha256'],event_sha256=digest,writer=self.trust)
