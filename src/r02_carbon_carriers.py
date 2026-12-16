"""R02-25 closed passive carbon tags on actual morphodynamic receipts.
Carbon is a constituent of dry solid, not extra sediment mass. No reactions.
"""
from fractions import Fraction as F
from src.r02_epoch_ledger import canonical,pin
from src.r02_epoch_physics import fraction
from src.r02_epoch_morph import MorphModel,unpack,support
from src.r02_amr_policy import AMRModel
from src.r02_epoch_remap import groups
from src.r02_joint_checkpoint import wire


def decode(rows):
    return tuple(tuple(fraction(v) for v in r) for r in rows)


def check(c,x,b,p):
    if len(c)!=len(x) or len(b)!=len(x) or len(p)!=len(x):raise ValueError('carbon shape')
    for r,u,s,w in zip(c,x,b,p,strict=True):
        if type(r) is not tuple or len(r)!=4 or any(type(v) is not F or v<0 for v in r):raise ValueError('carbon units')
        if (not u[0] and r[0]) or r[1]>u[3] or r[2]>s or (not w and r[3]):raise ValueError('carbon carrier capacity')


def receipt_fraction(v):
    # Original pore bookkeeping may return integer zero from max(0, ...).
    return F(0) if type(v) is int and v==0 else fraction(v)


def take(c,stock,amount):
    if not 0<=amount<=stock or c<0 or (not stock and c):raise ValueError('carbon donor budget')
    return amount*c/stock if amount else F(0)


def advect(c,log,b,p,*,cached=False,exterior=None):
    return _advect(c,log,b,p,cached=cached,exterior=exterior,typed=False)

def advect_exact(c,log,b,p,*,cached=False,exterior=None):
    return _advect(c,log,b,p,cached=cached,exterior=exterior,typed=True)

def _advect(c,log,b,p,*,cached,exterior,typed):
    """Simultaneous old-stock transport; signed face tags follow water and sediment."""
    history=[]
    for a,z,faces,_,_ in log:
        x,y=(a,z) if typed else (decode(a),decode(z));check(c,x,b,p)
        delta=[[F(0)]*2 for _ in c];used=[[F(0)]*2 for _ in c];flows=[];cache={}
        external=[F(0)]*2
        for face_id,(i,j,l,r) in enumerate(faces):
            row=[]
            for k,d in enumerate((0,3)):
                q=l[d] if typed else fraction(l[d])
                other=r[d] if typed else fraction(r[d])
                if type(q) is not F or type(other) is not F or q!=other:raise ValueError('sided carbon carrier')
                if not q:t=F(0)
                else:
                    if j is None and (exterior is None or face_id not in exterior):raise ValueError('closed carbon boundary')
                    if j is None and q<0:
                        t=q*exterior[face_id][k]
                    else:
                        donor=i if q>0 else j;stock=x[donor][d];amount=abs(q)
                        if not 0<amount<=stock:raise ValueError('face donor budget')
                        used[donor][k]+=amount
                        if cached:
                            key=(donor,k)
                            if key not in cache:cache[key]=c[donor][k]/stock
                            t=q*cache[key]
                        else:t=take(c[donor][k],stock,amount)*(1 if q>0 else -1)
                delta[i][k]-=t
                if j is not None:delta[j][k]+=t
                else:external[k]-=t
                row.append(t)
            flows.append((i,j,*row))
        if any(v[d]>u[k] for v,u in zip(used,x) for d,k in enumerate((0,3))):raise ValueError('aggregate donor budget')
        n=tuple((r[0]+v[0],r[1]+v[1],r[2],r[3]) for r,v in zip(c,delta))
        check(n,y,b,p)
        if tuple(v-u for u,v in zip(map(sum,zip(*c)),map(sum,zip(*n))))!=(*external,F(0),F(0)):raise ArithmeticError('transport carbon closure')
        history.append(tuple(flows));c=n
    return c,tuple(history)


def exchange(c,keys,b,p,physical):
    """Old bed/suspension erosion and deposition; old water release and fill.
    Dry settling follows the updated suspended pool; no second pore exchange.
    """
    y,bn,pn=decode(physical[0]),tuple(map(fraction,physical[1])),tuple(map(fraction,physical[2]))
    moved=decode(physical[3][-1][1]);rec,prs,dry=physical[4],physical[5],physical[11]
    return exchange_exact(c,keys,b,p,y,bn,pn,moved,rec,tuple(tuple(receipt_fraction(v) for v in row[:2]) for row in prs),tuple(map(fraction,dry)))

def exchange_exact(c,keys,b,p,y,bn,pn,moved,rec,prs,dry):
    check(c,moved,b,p);out=[];rows=[]
    for i,k in enumerate(keys):
        a,s,t,w=c[i];v=moved[i];r=rec[k]
        e,d=fraction(r['eroded']),fraction(r['deposited'])
        ec,dc=take(t,b[i],e),take(s,v[3],d)
        s,t=s+ec-dc,t-ec+dc
        release,fill=prs[i][:2];rc,fc=take(w,p[i],release),take(a,v[0],fill)
        drymass=dry[i];sc=take(s,v[3]+e-d,drymass)
        n=(a+rc-fc,s-sc,t+sc,w-rc+fc)
        if sum(n)!=sum(c[i]):raise ArithmeticError('source carbon closure')
        if (y[i][0],y[i][3],bn[i],pn[i])!=(v[0]+release-fill,v[3]+e-d-drymass,b[i]-e+d+drymass,p[i]-release+fill):raise ArithmeticError('carrier source closure')
        rows.append((k,ec,dc,rc,fc,sc));out.append(n)
    out=tuple(out);check(out,y,bn,pn);return out,tuple(rows)


def remap_tags(old,new,c,*,indexed=True):
    pair,m,x,b,p,_=unpack(old);dest,n,y,bn,pn,_=unpack(new);check(c,x,b,p)
    a=groups(support(pair)[0],indexed);z=groups(support(dest)[0],indexed)
    if a.keys()!=z.keys():raise ValueError('carbon support')
    source=dict(zip(m.keys,c,strict=True));area=dict(zip(n.keys,map(F,n.areas),strict=True));out={};rows=[]
    for o,keys in a.items():
        target=z[o]
        if keys==target:
            for k in keys:out[k]=source[k]
            continue
        total=tuple(map(sum,zip(*(source[k] for k in keys))));size=sum(area[k] for k in target)
        for k in target:out[k]=tuple(v*area[k]/size for v in total)
        if tuple(map(sum,zip(*(out[k] for k in target))))!=total:raise ArithmeticError('parent carbon closure')
        rows.append((o,keys,target,total))
    result=tuple(out[k] for k in n.keys);check(result,y,bn,pn)
    if tuple(map(sum,zip(*c)))!=tuple(map(sum,zip(*result))):raise ArithmeticError('remap carbon closure')
    return result,tuple(rows)


def physical(base,mode):return base['physical'] if mode=='amr' else base


def initial(base,c,*,mode='morph'):
    if mode not in ('morph','amr'):raise ValueError('carbon mode')
    s=physical(base,mode);_,_,x,b,p,_=unpack(s);check(c,x,b,p)
    if (s['epoch'],s['tick'])!=(0,0):raise ValueError('carbon genesis clock')
    return dict(model='r02-25-passive-carbon-v1',mode=mode,base=base,carbon=wire(c))


class CarbonModel:
    def __init__(self,*,cached=False,ratio=1):
        if type(ratio) is not int or ratio not in (1,2):raise ValueError('regional ratio')
        self.cached=cached;self.ratio=ratio;self.models={'morph':MorphModel(ratio=ratio),'amr':AMRModel(ratio=ratio)}

    def prepare(self,s,req):
        if set(s)!={'model','mode','base','carbon'} or s['model']!='r02-25-passive-carbon-v1' or s['mode'] not in self.models:raise ValueError('carbon model')
        if req.get('opening')!=pin(s):raise ValueError('stale carbon opening')
        mode=s['mode'];base=s['base'];old=physical(base,mode);pair,m,x,b,p,d=unpack(old);c=decode(s['carbon']);check(c,x,b,p)
        if canonical(wire(c))!=canonical(s['carbon']):raise ValueError('carbon wire')
        return mode,base,old,pair,m,x,b,p,d,c

    def __call__(self,s,kind,req):
        prepared=self.prepare(s,req)
        mode,base=prepared[:2]
        new,r=self.models[mode](base,kind,dict(req,opening=pin(base)))
        return self.finish(s,kind,new,r,prepared)

    def finish(self,s,kind,new,r,prepared):
        mode,base,old,pair,m,x,b,p,d,c=prepared
        n=physical(new,mode)
        if kind=='advance':
            a,faces=advect(c,r['physical'][3],b,p,cached=self.cached);out,local=exchange(a,m.keys,b,p,r['physical']);receipt=dict(faces=wire(faces),local=wire(local))
        else:
            out,rows=remap_tags(old,n,c);receipt=dict(parents=wire(rows))
        _,_,y,bn,pn,_=unpack(n);check(out,y,bn,pn)
        if sum(map(sum,c))!=sum(map(sum,out)):raise ArithmeticError('total carbon closure')
        return dict(s,base=new,carbon=wire(out)),dict(base=r,carbon=receipt)
