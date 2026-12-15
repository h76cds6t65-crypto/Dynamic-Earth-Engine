"""I17 exact native-coast/AMR support contract. No cross-solver flux applied.

Native rows increase south; T01 y increases north. Keep original native packets,
including porosity classes and active/substrate ordering. No duplicated authority.
"""
from fractions import Fraction as F
from src import m1_authority_coast as native
from src.r02_independent_support import Patch,stitch,adjacency
from src.r02_epoch_morph import support,unpack
from src.mixed_mesh_candidate import edge_index,_area2
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import pin

# Packet classes are porosities of the same grain material, not distinct grains.
PHI=(1-F(1600,2650),F(2,5),F(1,2))
KG=native.KG
RHO=native.RHO

def cell_view(c,area):
    def packets(rows):
        return tuple((p,F(m,KG)) for p,m in rows)
    active,substrate=packets(c['active']),packets(c['substrate'])
    solid=sum((m/F(2650) for p,m in active+substrate),F(0))
    bulk=sum((m/(2650*(1-PHI[p])) for p,m in active+substrate),F(0))
    datum=F(c['base_m']);pore=F(c['pore_ng'],RHO*KG)
    # Native integer ng rounding plus its existing verification tolerance.
    if pore>bulk-solid+F(1,10**10):raise ValueError('native packet pore capacity')
    qx,qy=(F(q)*area for q in c['q'])
    return dict(area=wire(area),datum=wire(datum),active=wire(active),substrate=wire(substrate),
        target=wire(F(c['target_ng'],KG)),water=wire(F(c['water_ng'],RHO*KG)),pore=wire(pore),
        suspended=wire(F(c['susp_ng'],KG)),momentum=wire((qx,-qy)),
        height=wire(datum+bulk/area),capacity=wire(bulk-solid))

def geometry(factor,pair,config):
    if type(config) is not dict or set(config)!={'patch','frame'} or config['frame']!='local-static-north-up-v1':
        raise ValueError('native interface frame')
    if type(factor) is not int or factor not in (1,2,4):raise ValueError('native factor')
    n=5*factor;side=1000//factor
    N=Patch('native',n,n,side,(0,0),frozenset())
    if any(p.name=='native' for p in pair):raise ValueError('reserved native owner')
    targets=[p for p in pair if p.name==config['patch']]
    if len(targets)!=1:raise ValueError('native interface patch')
    A=targets[0]
    # Only one full-side attachment; reject positive-area overlap and other
    # edge contacts, which would otherwise create unaccounted physical faces.
    for p in pair:
        ax,AX,ay,AY=N.bounds();bx,BX,by,BY=p.bounds()
        dx=min(AX,BX)-max(ax,bx);dy=min(AY,BY)-max(ay,by)
        if dx>0 and dy>0:raise ValueError('native support overlap')
        if p!=A and ((dx==0 and dy>0) or (dy==0 and dx>0)):raise ValueError('unmapped native contact')
    axis,line,lo,hi,left,right=adjacency(N,A)
    _,seams,_=stitch(N,A)
    p,m=support(pair);edges=edge_index(p)
    # Native face IDs are the original row-major vertical, then column-major
    # horizontal faces, oriented east or south in the native kernel.
    ix={}
    for i,(ax,a,b) in enumerate(native.faces(n)):
        if a>=0 and b>=0:continue
        k=max(a,b);r,c=divmod(k,n)
        if ax==0:
            x=2*side*(c+(b<0));e=((x,-2*side*(r+1)),(x,-2*side*r))
        else:
            y=-2*side*(r+(b<0));e=((2*side*c,y),(2*side*(c+1),y))
        ix.setdefault(k,[]).append((i,e,ax,a,b))
    rows=[];regional=set();length=F(0)
    for e,k,l in seams:
        nk,rk=(k,l) if k.startswith('native:') else (l,k)
        row,col=map(int,nk[8:].replace('c',' ').split())
        cell=row*n+col
        def inside(s,t):
            return all(s0<=v<=t0 for point in e for v,s0,t0 in zip(point,s,t))
        candidates=[(i,ax,a,b) for i,(s,t),ax,a,b in ix[cell] if inside(s,t) and ax==axis]
        if len(candidates)!=1:raise ValueError('native face mapping')
        i,ax,a,b=candidates[0]
        # A coarse regional boundary may be divided by native support. Bind
        # each strip to its containing existing regional outer face.
        matches=[f for f,(edge,owners) in enumerate(edges.items()) if len(owners)==1 and owners[0][0]==rk and all(edge[0][d]<=v[d]<=edge[1][d] for v in e for d in (0,1))]
        if len(matches)!=1:raise ValueError('regional face mapping')
        f=matches[0];regional.add(f)
        assert m.faces[f][1] is None
        span=F(e[1][1-axis]-e[0][1-axis],2000);length+=span
        # Normal is native -> region in north-up coordinates.
        normal=(1 if left==N else -1) if axis==0 else (1 if left==N else -1)
        rows.append(dict(edge=e,native_face=i,native_cell=cell,regional_face=f,regional_cell=rk,
            length=wire(span),normal=[normal,0] if axis==0 else [0,normal],native_sign=1 if b<0 else -1))
    if length!=F(hi-lo,2000):raise ArithmeticError('native seam coverage')
    return dict(frame=config['frame'],patch=A.name,axis=axis,rows=rows,regional_faces=sorted(regional),length=wire(length))

def inspect(s,config,*,regional_open=None):
    from src.m1_open_region import boundary
    c=s['coast']['coast'];phys=s['closed']['base']['physical'];pair,m,*_=unpack(phys)
    g=geometry(c['factor'],pair,config)
    if regional_open is not None and set(g['regional_faces'])&set(boundary(pair,m,regional_open)[0]):
        raise ValueError('native seam also exterior boundary')
    area=F(1,c['factor']**2)
    view=[cell_view(v,area) for v in c['cells']]
    # Derived immutable projection only; source native inventory remains owner.
    return dict(support=pin(g),native_projection=pin(view),native_tick=c['tick'],regional_epoch=phys['epoch'],
        strips=len(g['rows']),length=g['length'],status='MATCHED_SUPPORT_NO_EXCHANGE')
