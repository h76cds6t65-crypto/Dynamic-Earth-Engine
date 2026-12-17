"""Opt-in R02 integer solid carbon on actual physical receipts and remaps.

R02 physical stocks are exact kg fractions. Carbon is integer ng, not extra
sediment. Partition each opening donor across paid movements and retained
stock; fail closed if integer capacity cannot represent the partition.
No dissolved/pore carbon, reactions, feedback, or native I32 activation.
"""
from fractions import Fraction as F
from src.r02_epoch_morph import MorphModel,unpack
from src.r02_epoch_ledger import pin
from src.r02_carbon_carriers import decode, receipt_fraction, advect, exchange
from src.r02_epoch_physics import fraction
from src.r02_integer_solid_remap import NG,integer_partition,carrier_map,check,remap


def stage(mass,tags,moves):
    """Amounts exact ng; keys (cell, bed=0 or suspension=1)."""
    check(tags,mass); groups={};seen=set()
    for key,donor,receiver,amount in moves:
        if key in seen or key=='retain' or type(amount) is not F or amount<0 or donor[0] not in mass or receiver[0] not in mass or donor[1] not in (0,1) or receiver[1] not in (0,1) or donor==receiver:
            raise ValueError('solid movement identity')
        seen.add(key);groups.setdefault(donor,[]).append((key,receiver,amount))
    m={k:list(v) for k,v in mass.items()}; t={k:v[:] for k,v in tags.items()}; paid=[]
    for (k,j),rows in sorted(groups.items()):
        rest=mass[k][j]-sum((v[2] for v in rows),F(0))
        if rest<0:raise ValueError('opening donor budget')
        caps={key:a for key,_,a in rows};caps['retain']=rest
        q=integer_partition(tags[k][j],caps)
        for key,(l,h),a in rows:
            m[k][j]-=a;m[l][h]+=a;t[k][j]-=q[key];t[l][h]+=q[key]
            paid.append([key,q[key]])
    m={k:tuple(v) for k,v in m.items()};check(t,m)
    if sum(map(sum,tags.values()))!=sum(map(sum,t.values())):raise ArithmeticError('carbon closure')
    return m,t,sorted(paid)


def transport(old,new,tags,receipt):
    _,mesh,x,b,p,_=unpack(old);keys=mesh.keys;_,_,mass=carrier_map(old)
    raw=receipt['physical'];log=raw[3];check(tags,mass)
    # Reuse the original R02 audit of carrier faces and local exchange, with
    # zero tags to verify the paid physical identities independently of rounding.
    zero=tuple((F(0),)*4 for _ in keys)
    z,_=advect(zero,log,b,p);exchange(z,keys,b,p,raw)
    payments=[]
    for a,y,faces,_,_ in log:
        a,y=decode(a),decode(y)
        if mass!={k:(v*NG,u[3]*NG) for k,v,u in zip(keys,b,a,strict=True)}:raise ArithmeticError('face opening mass')
        moves=[]
        for i,j,l,r in faces:
            q=fraction(l[3])
            if not q:continue
            if j is None or q!=fraction(r[3]):raise ValueError('solid face closure')
            d,e=(i,j) if q>0 else (j,i)
            moves.append((f'face:{i}:{j}',(keys[d],1),(keys[e],1),abs(q)*NG))
        mass,tags,paid=stage(mass,tags,moves);payments.append(paid)
        if mass!={k:(v*NG,u[3]*NG) for k,v,u in zip(keys,b,y,strict=True)}:raise ArithmeticError('face closing mass')
    moves=[]
    for k in keys:
        r=raw[4][k]
        for name,d,e in [('eroded',0,1),('deposited',1,0)]:
            q=fraction(r[name])*NG
            if q:moves.append((f'{name}:{k}',(k,d),(k,e),q))
    mass,tags,paid=stage(mass,tags,moves);payments.append(paid)
    moves=[]
    for k,v in zip(keys,raw[11],strict=True):
        q=fraction(v)*NG
        if q:moves.append((f'dry:{k}',(k,1),(k,0),q))
    mass,tags,paid=stage(mass,tags,moves);payments.append(paid)
    if mass!=carrier_map(new)[2]:raise ArithmeticError('final carrier mismatch')
    return tags,payments


def initial(physical,tags):
    if (physical['epoch'],physical['tick'])!=(0,0):raise ValueError('genesis clock')
    check(tags,carrier_map(physical)[2]);return dict(model='i48-r02-solid-ng-v1',physical=physical,carbon={k:v[:] for k,v in tags.items()},initial_carbon_ng=sum(map(sum,tags.values())))


class IntegerSolidEpoch:
    def __call__(self,s,kind,request):
        if set(s)!={'model','physical','carbon','initial_carbon_ng'} or s['model']!='i48-r02-solid-ng-v1' or request.get('opening')!=pin(s):raise ValueError('stale or invalid integer epoch')
        old=s['physical'];tags=s['carbon'];check(tags,carrier_map(old)[2]);total=s['initial_carbon_ng']
        if type(total) is not int or total!=sum(map(sum,tags.values())):raise ValueError('opening inventory')
        q=dict(request,opening=pin(old))
        if kind=='advance':
            new,r=MorphModel()(old,kind,q);out,payments=transport(old,new,tags,r);carbon=dict(payments=payments)
        elif kind=='remap':
            new,out,rec=remap(old,tags,q);r=rec['physical'];carbon=dict(parents=rec['parents'])
        else:raise ValueError('unsupported integer epoch')
        if sum(map(sum,out.values()))!=total:raise ArithmeticError('closing inventory')
        return dict(s,physical=new,carbon=out),dict(physical=r,carbon=carbon)
