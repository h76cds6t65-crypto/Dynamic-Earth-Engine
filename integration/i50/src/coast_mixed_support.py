"""Read-only native I32/I46 to R02 exact geometric support and receipt adapter.
No new solver, no synthetic fine flux, no replacement world authority.
Coordinates twice mm: native column east, row south (R02 y north).
"""
from fractions import Fraction as F
from collections import defaultdict
from src.r02_independent_support import Patch, stitch
from src.mixed_mesh_candidate import _area2, edge_index
from src.m1_coast_solid_carbon import check_sources, verify_tags, carriers, account
from src import m1_coast_durable as durable
from src.r02_epoch_ledger import pin

NG=10**12
WATER=1000*NG


def require(ok, msg):
    if not ok: raise ValueError(msg)


def support(factor, mask):
    """Exact coverage of the native 5m square using two R02 patches.
    Mask is a set of native (row,col) parent indices. Child areas are exact.
    """
    require(type(factor) is int and factor in (1,2,4),'factor')
    n=5*factor;side=1000//factor;span=2*side;split=n//2
    require(type(mask) is frozenset and all(type(k) is tuple and len(k)==2 and all(type(v) is int and 0<=v<n for v in k) for k in mask),'mask')
    a=Patch('west',n,split,side,(0,0),frozenset((r,c) for r,c in mask if c<split))
    b=Patch('east',n,n-split,side,(span*split,0),frozenset((r,c-split) for r,c in mask if c>=split))
    polygons,seam,_=stitch(a,b)
    native=tuple(f'r{r}c{c}' for r in range(n) for c in range(n));idx={k:i for i,k in enumerate(native)}
    parents={};groups=defaultdict(list)
    for child,(owner,poly) in polygons.items():
        patch,local=owner.split(':');r,c=map(int,local[1:].split('c'));c+=split if patch=='east' else 0
        i=idx[f'r{r}c{c}'];area=F(_area2(poly),8_000_000)
        require(area>0 and all(c*span<=x<=(c+1)*span and -(r+1)*span<=y<=-r*span for x,y in poly),'child outside parent')
        parents[child]=(i,area);groups[i].append(child)
    area=F(side,1000)**2
    require(set(groups)==set(range(n*n)) and all(sum(parents[k][1] for k in ks)==area and len(ks)==(8 if divmod(i,n) in mask else 1) for i,ks in groups.items()),'native cell coverage')
    # Native face order follows actual coast faces: x faces, then south-going y.
    native_faces=[];byline={}
    for axis in (0,1):
        if axis==0:
            for r in range(n):
                for c in range(n+1):
                    byline[(0,c*span,-(r+1)*span)]=len(native_faces)
                    native_faces.append((0,r*n+c-1 if c else -1,r*n+c if c<n else -1))
        else:
            for c in range(n):
                for r in range(n+1):
                    byline[(1,-r*span,c*span)]=len(native_faces)
                    native_faces.append((1,(r-1)*n+c if r else -1,r*n+c if r<n else -1))
    require(native_faces==durable.c.faces(n),'native face ordering')
    strips=defaultdict(list);internal=0
    for e,owners in edge_index(polygons).items():
        p={parents[o[0]][0] for o in owners}
        if len(owners)==2 and len(p)==1:internal+=1;continue
        u,v=e
        axis=0 if u[0]==v[0] else 1 if u[1]==v[1] else None
        require(axis is not None,'parent face axis');lo,hi=sorted((u[1-axis],v[1-axis]));base=(lo//span)*span
        require(hi<=base+span and (axis,u[axis],base) in byline,'parent face bounds')
        fi=byline[axis,u[axis],base];_,i,j=native_faces[fi]
        require(p=={k for k in (i,j) if k>=0} and len(owners)==len(p),'face owner mapping')
        strips[fi].append((lo,hi,tuple(sorted(o[0] for o in owners))))
    require(set(strips)==set(range(len(native_faces))),'face coverage')
    for fi,rows in strips.items():
        rows.sort();require(sum(hi-lo for lo,hi,_ in rows)==span and all(rows[k][1]==rows[k+1][0] for k in range(len(rows)-1)),'face gaps/overlap')
    return dict(factor=factor,area=area,parents=parents,groups=dict(groups),faces=tuple(native_faces),strips=dict(strips),internal_child_faces=internal,seam_segments=len(seam))


def stocks(state):
    """Actual I46 state, in native parent units (ng), never mutated."""
    s=state['physical'];require(state['model']=='i46-solid-carbon-ng-v1','model');durable.verify(s,s['coast']['factor'])
    verify_tags(carriers(s),state['carbon'])
    require(sum(map(sum,state['carbon']))+state['exported_carbon_ng']==state['initial_carbon_ng'],'carbon inventory')
    return tuple((c['water_ng']+c['pore_ng'],sum(m for _,m in c['active']+c['substrate']),c['susp_ng'],*t) for c,t in zip(s['coast']['cells'],state['carbon'],strict=True))


def view(state,mapping):
    """Conservative uniform-parent diagnostic, NOT actual fine physics.
    Fractional ng tags/stocks are projections, not legal native integers.
    Native state remains authority for layer order, reservoir and rain debt.
    """
    stocks(state);s=state['physical']['coast'];require(s['factor']==mapping['factor'],'support factor')
    rows={};sea=set(s['sea']);area=mapping['area']
    for k,(i,a) in mapping['parents'].items():
        c=s['cells'][i];w=a/area;t=state['carbon'][i]
        rows[k]=dict(parent=i,area_m2=a,surface_m3=F(c['water_ng'],WATER)*w,pore_m3=F(c['pore_ng'],WATER)*w,suspended_kg=F(c['susp_ng'],NG)*w,
                     active_kg=tuple((p,F(m,NG)*w) for p,m in c['active']),substrate_kg=tuple((p,F(m,NG)*w) for p,m in c['substrate']),target_kg=F(c['target_ng'],NG)*w,
                     carbon_ng=tuple(F(v)*w for v in t),datum_m=F(c['base_m']),q_area_native=tuple(F(v)*a for v in c['q']),sea=c['id'] in sea)
    for i,keys in mapping['groups'].items():
        c=s['cells'][i];rs=[rows[k] for k in keys]
        for field,scale,native in [('surface_m3',WATER,'water_ng'),('pore_m3',WATER,'pore_ng'),('suspended_kg',NG,'susp_ng'),('target_kg',NG,'target_ng')]:
            require(sum(r[field] for r in rs)*scale==c[native],'projected stock closure')
        for field,native in [('active_kg','active'),('substrate_kg','substrate')]:
            require(all(tuple(p for p,_ in r[field])==tuple(p for p,_ in c[native]) for r in rs),'packet order')
            require(all(sum(r[field][j][1] for r in rs)*NG==m for j,(_,m) in enumerate(c[native])),'packet closure')
        require(tuple(sum(r['carbon_ng'][j] for r in rs) for j in range(2))==tuple(state['carbon'][i]),'carbon projection')
        require(tuple(sum(r['q_area_native'][j] for r in rs) for j in range(2))==tuple(F(q)*area for q in c['q']),'momentum projection')
    return dict(source_pin=pin(state),tick=s['tick'],epoch=s['epoch'],cells=rows,
                native_only=dict(level=s['level'],rain=s['rain'],sea_in=s['sea_in'],sea_out=s['sea_out'],solid_out=s['solid_out'],exported_carbon_ng=state['exported_carbon_ng'],rain_remainders=tuple(c['rain_rem'] for c in s['cells'])),
                activation='BLOCKED_NATIVE_OPEN_LAYERED_PHYSICS')


def audit_event(old,new,receipt,mapping):
    """Bind actual paid native receipts to R02 parent faces, never invent child flux.
    Independently reconstruct every parent mass balance, including carbon.
    I46 original account cross-check remains required. No child evolution.
    """
    before=stocks(old);after=stocks(new);n=len(before);physical=receipt['physical'];cr=receipt['carbon'];require(old['physical']['coast']['factor']==new['physical']['coast']['factor']==mapping['factor'],'support factor')
    got,carbon=account(old,new['physical'],physical)
    # Stored JSON turns receipt tuples into lists; canonical pin is invariant.
    require(pin(got)==pin(new) and pin(carbon)==pin(cr),'I46 receipt mismatch')
    result=[list(v) for v in before];cells=old['physical']['coast']['cells'];ids={c['id']:i for i,c in enumerate(cells)}
    fi={(axis,a,b):i for i,(axis,a,b) in enumerate(mapping['faces'])};seen_faces=0;mixed_nonzero=0;carbon_faces=0;micro=0;rain=0;ext_water=0;exports=0;cexports=0
    for effect,carbon_step in zip(physical['effects'],cr['microsteps'],strict=True):
        r=effect['receipt'];sea_only=effect.get('kind')=='sea_level'
        if not sea_only:
            micro+=1;require(len(r['water'])==len(fi),'water face count');seen=set()
            for row in r['water']:
                key=tuple(row[k] for k in ('axis','a','b'));require(key in fi and key not in seen,'water face identity');seen.add(key);axis,a,b=key;q=row['amount_ng'];k=fi[key];seen_faces+=1
                require(row['id']==f'{old["physical"]["coast"]["epoch"]+micro-1}:{k}','water face epoch')
                if a<0 or b<0:require(q==0,'wall water')
                else:
                    result[a][0]-=q;result[b][0]+=q;mixed_nonzero+=bool(q) and len(mapping['strips'][k])>1
            for id,q,_ in r['rain']:result[ids[id]][0]+=q;rain+=q
            for row in r['solid']:
                k,i,j,axis,q=(row[v] for v in ('kind','i','j','axis','amount_ng'))
                if k in ('B','T'):require((axis,i,j) in fi or (axis,j,i) in fi,'solid face identity')
                a,b={'E':(1,2),'D':(2,1),'dry':(2,1),'B':(1,1),'T':(2,2)}[k];result[i][a]-=q;result[j][b]+=q
        for key,q in carbon_step['payments']:
            k,i,*tail=key
            if k=='ocean':result[i][4]-=q;cexports+=q;continue
            j,axis=tail;a,b={'E':(3,4),'D':(4,3),'dry':(4,3),'B':(3,3),'T':(4,4)}[k]
            if k in ('B','T'):
                require((axis,i,j) in fi or (axis,j,i) in fi,'carbon face identity');carbon_faces+=bool(q)
            result[i][a]-=q;result[j][b]+=q
        coast=r if sea_only else r['coast']
        for row in coast['rows']:
            i=ids[row['id']];q=row['surface_ng']+row['pore_ng'];result[i][0]+=q;ext_water+=q;result[i][2]-=row['solid_out_ng'];exports+=row['solid_out_ng']
    require(tuple(map(tuple,result))==after,'parent mass divergence mismatch')
    require(sum(v[0] for v in after)-sum(v[0] for v in before)==rain+ext_water,'water closure')
    require(sum(v[1]+v[2] for v in before)-sum(v[1]+v[2] for v in after)==exports,'solid closure')
    require(new['exported_carbon_ng']-old['exported_carbon_ng']==cexports,'carbon export closure')
    return dict(parent_scalar_checks=n*5,microsteps=micro,water_face_receipts=seen_faces,nonzero_split_face_water=mixed_nonzero,nonzero_carbon_faces=carbon_faces,rain_ng=rain,external_water_ng=ext_water,solid_export_ng=exports,carbon_export_ng=cexports)
