"""Opt-in I32 coast solid-carbon accounting adapter, not an authority activation.

Uses the same paid integer sediment receipts, never recomputes hydraulic flux.
Carbon is an integer ng constituent of suspended and *well-mixed total bed*
solid. Active/substrate stratification, dissolved/pore carbon, reactions and
AMR are deliberately outside this contract. No physical feedback. Round each
opening-donor group once (floor), allocate its remainder by stable receipt key;
retained fractional carbon stays in the donor's integer stock. Ocean exports
are an explicit cumulative sink; no carbon enters with rain or seawater.
"""
from fractions import Fraction as F
from src import m1_coast_durable as coast
from pathlib import Path
import hashlib
from src.r02_carbon_carriers import take
from src.r02_epoch_ledger import Ledger, canonical, pin
import json


# Source identity, not a migration to the older public branch's physics.
SOURCE_PINS = {
    'src/m1_coast_durable.py':'049bc4b53c9f5f72f9a1d943105e001ef76c109f',
    'src/m1_authority_coast.py':'1967400cc3177375a32c4e1d5b25ca55a2704c98',
    'src/r02_carbon_carriers.py':'c4b954560703687ffe4a5591bb3a2b0c4386a2fa',
    'src/r02_epoch_ledger.py':'707383b2c0a535679ec15f6f7e893884afc998a1',
    'tools/m1_coast_transport.py':'add29e6692614934d97bf14db60822f589c2b759',
}


def check_sources():
    root=Path(coast.__file__).resolve().parents[1]
    for name,want in SOURCE_PINS.items():
        raw=(root/name).read_bytes()
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==want,'I36 dependency mismatch: '+name)
    coast.check_sources()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(v):
    require(type(v) is int and v >= 0, 'nonnegative integer ng')
    return v


def carriers(s):
    return [[sum(m for _, m in c['active']+c['substrate']), c['susp_ng']]
            for c in s['coast']['cells']]


def verify_tags(mass, carbon):
    require(type(carbon) is list and len(mass)==len(carbon), 'carbon shape')
    for m,c in zip(mass,carbon,strict=True):
        require(type(c) is list and len(c)==2, 'carbon pool shape')
        require(all(integer(v)<=k for v,k in zip(c,m,strict=True)), 'carrier capacity')


def initial(s, carbon):
    check_sources()
    coast.verify(s,s['coast']['factor'])
    require(s['version']==0 and s['tick']==0, 'genesis only')
    verify_tags(carriers(s),carbon)
    return dict(model='i46-solid-carbon-ng-v1',physical=s,carbon=[c[:] for c in carbon],
                initial_carbon_ng=sum(map(sum,carbon)),exported_carbon_ng=0)


def allocate(stock, tag, moves):
    """One deterministic opening donor budget. Moves are (stable key, amount)."""
    integer(stock);integer(tag)
    require(tag<=stock and len({k for k,_ in moves})==len(moves), 'donor identity/capacity')
    amounts=[integer(a) for _,a in moves]
    require(sum(amounts)<=stock, 'aggregate donor budget')
    raw=[take(F(tag),F(stock),F(a)) for a in amounts]
    out=[int(v) for v in raw]
    left=int(sum(raw))-sum(out)
    order=sorted(range(len(raw)),key=lambda i:(-(raw[i]-out[i]),moves[i][0]))
    for i in order[:left]:out[i]+=1
    require(sum(out)==int(sum(raw)) and all(0<=v<=a for v,a in zip(out,amounts)), 'allocation closure')
    return out


def stage(mass,tags,rows):
    """Atomic simultaneous old-stock payments; do not spend incoming credit."""
    verify_tags(mass,tags)
    groups={};seen=set()
    for key,i,k,j,l,a in rows:
        require(key not in seen, 'duplicate receipt');seen.add(key)
        require(type(i) is int and 0<=i<len(mass) and k in (0,1), 'donor pool')
        require(j is None or (type(j) is int and 0<=j<len(mass) and l in (0,1)), 'receiver pool')
        integer(a);groups.setdefault((i,k),[]).append((key,j,l,a))
    nm=[v[:] for v in mass];nt=[v[:] for v in tags];export=0;paid=[]
    for (i,k),group in sorted(groups.items()):
        q=allocate(mass[i][k],tags[i][k],[(v[0],v[3]) for v in group])
        for (key,j,l,a),c in zip(group,q,strict=True):
            nm[i][k]-=a;nt[i][k]-=c
            if j is None:export+=c
            else:nm[j][l]+=a;nt[j][l]+=c
            paid.append((key,c))
    require(all(v>=0 for r in nm for v in r),'negative carrier')
    verify_tags(nm,nt)
    require(sum(map(sum,tags))==sum(map(sum,nt))+export,'carbon closure')
    return nm,nt,export,sorted(paid)


def microstep(mass,tags,receipt,ids):
    """Reconcile actual I32 E/D/B/T, dry settlement, then ocean export."""
    face=[];dry=[];seen=set()
    for r in receipt['solid']:
        kind,i,j,axis,a=(r[k] for k in ('kind','i','j','axis','amount_ng'))
        key=(kind,i,j,axis)
        require(key not in seen,'duplicate solid receipt');seen.add(key)
        require(kind in ('E','D','B','T','dry'),'unknown solid receipt')
        if kind in ('E','D','dry'):require(i==j and axis==-1,'local receipt')
        else:require(i!=j and axis in (0,1),'face receipt')
        k,l={'E':(0,1),'D':(1,0),'B':(0,0),'T':(1,1),'dry':(1,0)}[kind]
        (dry if kind=='dry' else face).append((key,i,k,j,l,a))
    mass,tags,e,p1=stage(mass,tags,face);require(e==0,'internal export')
    for _,i,_,_,_,a in dry:require(a==mass[i][1],'dry carrier must settle entirely')
    mass,tags,e,p2=stage(mass,tags,dry);require(e==0,'dry export')
    external=[]
    for r in receipt['coast']['rows']:
        require(r['id'] in ids,'coast support');i=ids[r['id']];a=r['solid_out_ng']
        require(a==mass[i][1],'coast must export entire suspension')
        external.append((('ocean',i),i,1,None,None,a))
    mass,tags,e,p3=stage(mass,tags,external)
    counts={k:0 for k in ('E','D','B','T','dry','ocean')}
    for key,q in p1+p2+p3:counts[key[0]]+=bool(q)
    return mass,tags,e,dict(payments=p1+p2+p3,exported_ng=e,nonzero_carbon_payments=counts)


def account(s,new,receipt):
    """Pure receipt projection. Caller must obtain receipt through pinned apply."""
    old=s['physical'];mass=carriers(old);tags=s['carbon'];verify_tags(mass,tags)
    require(s['model']=='i46-solid-carbon-ng-v1' and sum(map(sum,tags))+integer(s['exported_carbon_ng'])==integer(s['initial_carbon_ng']),'opening carbon ledger')
    ids={c['id']:i for i,c in enumerate(old['coast']['cells'])}
    require(list(ids)==[c['id'] for c in new['coast']['cells']],'fixed support only')
    require(receipt['state_hash']==coast.digest(new) and receipt['version']==new['version']==old['version']+1 and receipt['tick']==new['tick'],'physical receipt identity')
    tick=old['tick'];export=0;logs=[]
    for row in receipt['effects']:
        if row.get('kind')=='sea_level':
            require(len(receipt['effects'])==1 and tick==new['tick'],'sea level clock')
            rr=dict(solid=[],coast=row['receipt'])
        else:
            require(row['start']==tick and row['end']>tick,'microstep time')
            tick=row['end'];rr=row['receipt']
        mass,tags,e,r=microstep(mass,tags,rr,ids);export+=e;logs.append(r)
    require(tick==new['tick'] and mass==carriers(new),'final carrier/clock mismatch')
    require(new['coast']['solid_out']-old['coast']['solid_out']==sum(map(sum,carriers(old)))-sum(map(sum,mass)),'solid export closure')
    verify_tags(mass,tags);total=s['exported_carbon_ng']+export
    require(sum(map(sum,tags))+total==s['initial_carbon_ng'],'world carbon closure')
    return dict(s,physical=new,carbon=tags,exported_carbon_ng=total),dict(microsteps=logs,exported_ng=export)


class SolidCarbonModel:
    """Fixed support, step and prescribed sea-level operations only."""
    def __init__(self):check_sources()

    def __call__(self,s,kind,request):
        require(request.get('opening')==pin(s),'stale request')
        old=s['physical'];factor=old['coast']['factor'];key=f'i46-carbon-{old["version"]+1}'
        if kind=='advance' and set(request)=={'opening','dt_ns'}:
            dt=integer(request['dt_ns']);require(0<dt<=coast.MAX_COMMAND,'command duration')
            p=coast.command(factor,key,old['version'],'step',to=old['tick']+dt)
        elif kind=='sea_level' and set(request)=={'opening','level_mm'}:
            p=coast.command(factor,key,old['version'],'sea_level',level_mm=request['level_mm'])
        else:raise ValueError('unsupported request')
        new,receipt=coast.apply('coordinator',p,old,factor)
        out,carbon=account(s,new,receipt)
        return out,dict(physical=receipt,carbon=carbon)


class SolidCarbonLedger(Ledger):
    """Reuse R02 atomic/replay ledger, add zero-duration sea-level event.
    Distinct candidate DB, never open I36 as writable. No remap activation.
    """
    def next(self,old,kind,request):
        if kind=='advance':return super().next(old,kind,request)
        require(kind=='sea_level' and type(request) is dict,'unsupported event')
        request=json.loads(canonical(request))
        state,receipt=self.model(json.loads(canonical(old['state'])),kind,json.loads(canonical(request)))
        require(state['physical']['tick']==old['tick'],'sea level event clock')
        return dict(seq=old['seq']+1,epoch=old['epoch'],tick=old['tick'],prior=pin(old),kind=kind,
                    request=request,state=json.loads(canonical(state)),receipt=json.loads(canonical(receipt)))
