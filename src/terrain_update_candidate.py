"""GEO06 exact local display update and versioned block overlay cache. Offline only."""
from copy import deepcopy
from fractions import Fraction as F
from src.m0 import digest
from src.terrain_diagnostic import require,pair
from src.terrain_mesh_candidate import mesh
from src.terrain_lod_candidate import xyz,plan
from src.terrain_block_lod_candidate import prepare
from src.micro_world_map import checked

CACHE_VERSION='m0r73-block-v1'
def weights(i,n):
    if i==0:return ((0,F(3,2)),(1,F(-1,2)))
    if i==n:return ((n-1,F(3,2)),(n-2,F(-1,2)))
    return ((i-1,F(1,2)),(i,F(1,2)))

def update_mesh(old,z0,z):
    nr,nc=old['rows'],old['cols'];s=old['side_mm'];k=(nr+1)*(nc+1)
    require(type(z) is list and len(z)==nr and all(type(row) is list and len(row)==nc and all(type(h) is int for h in row) for row in z),'grid change')
    dirty={(r,c) for r in range(nr) for c in range(nc) if z0[r][c]!=z[r][c]}
    corners={(r,c) for r in range(nr+1) for c in range(nc+1) if any((i,j) in dirty for i,_ in weights(r,nr) for j,_ in weights(c,nc))}
    owners=dirty|{(i,j) for r,c in corners for i in (r-1,r) for j in (c-1,c) if 0<=i<nr and 0<=j<nc}
    v=old['vertices'][:];ints=old['cell_integral_mm3'][:]
    for r,c in corners:
        h=sum(z[i][j]*a*b for i,a in weights(r,nr) for j,b in weights(c,nc));idx=r*(nc+1)+c;v[idx]=v[idx][:2]+[pair(h)]
    for r,c in owners:
        a=r*(nc+1)+c;idx=k+r*nc+c;h=3*z[r][c]-sum(xyz(v[i])[2] for i in (a,a+nc+1,a+nc+2,a+1))/2
        v[idx]=v[idx][:2]+[pair(h)];ints[r*nc+c]=pair(s*s*z[r][c])
    vals=[x for row in z for x in row];lo,hi=min(vals),max(vals);zs=[xyz(q)[2] for q in v];a,b=min(zs),max(zs)
    m=dict(old,vertices=v,cell_integral_mm3=ints,integral_mm3=str(sum(vals)*s*s),source_min_mm=lo,source_max_mm=hi,mesh_min_mm=pair(a),mesh_max_mm=pair(b),overshoot_mm=pair(max(F(0),lo-a,b-hi)))
    return m,dict(changed_cells=len(dirty),recomputed_corners=len(corners),recomputed_centers=len(owners),changed_owners=[f'r{r}c{c}' for r,c in sorted(owners)])

class DisplayCache:
    """Private previous state; one cache per fixed grid. Inputs copied, results detached."""
    def __init__(self,z,side):
        self._z=deepcopy(z);self._mesh=mesh(z,side);self._blocks={}
    def advance(self,z):
        self._mesh,stats=update_mesh(self._mesh,self._z,z);self._z=deepcopy(z)
        return deepcopy(self._mesh),stats
    def current(self):return deepcopy(self._mesh)
    def block_plan(self,evidence):
        m=self._mesh;p=plan(m);v=p['vertices'];nr,nc=p['rows'],p['cols'];s=m['side_mm'];k=(nr+1)*(nc+1)
        require(evidence.get('source')==p['source'],'stale evidence');tags=evidence.get('cells',{});require(set(tags)<={e[0] for e in p['entries']},'unknown owner')
        blocks=[];newcache={};hits=0
        for r in range(0,nr,2):
            for c in range(0,nc,2):
                ids=[(r+i)*(nc+1)+c+j for i in range(3) for j in range(3)]+[k+(r+i)*nc+c+j for i in range(2) for j in range(2)]
                names=[f'r{r+i}c{c+j}' for i in range(2) for j in range(2)]; localnames=['r0c0','r0c1','r1c0','r1c1'];key=digest([CACHE_VERSION,s,[m['vertices'][i] for i in ids],[tags.get(o) for o in names]])
                if (r,c) in self._blocks and self._blocks[r,c][0]==key:
                    block=self._blocks[r,c][1];hits+=1
                else:
                    local=mesh([row[c:c+2] for row in self._z[r:r+2]],s,corner_heights=[v[i][2] for i in ids[:9]])
                    lp=prepare(local,dict(source=digest(local),cells={l:tags[o] for l,o in zip(localnames,names) if o in tags}));b=lp['blocks'][0];mp=dict(zip(localnames,names));index=ids+[len(v)]
                    def face(f):return tuple(index[i] for i in f)
                    def mapping(d):return {mp[o]:x for o,x in d.items()}
                    opts=[]
                    for q in b['options']:
                        new=q['new'];new=None if new is None else (new[0]+c*s,new[1]-r*s,new[2]);opts.append(dict(q,faces=tuple(face(f) for f in q['faces']),new=new,delta=mapping(q['delta']),mapping=[mapping(a) for a in q['mapping']]))
                    block=dict(owners=names,fine=[(mp[o],face(f)) for o,f in b['fine']],reason=b['reason'],options=opts)
                blocks.append(block);newcache[r,c]=(key,block)
        self._blocks=newcache
        return deepcopy(dict(source=p['source'],vertices=v,blocks=blocks,side=s,rows=nr,cols=nc)),dict(reused_blocks=hits,recomputed_blocks=len(blocks)-hits)

class SnapshotDisplay:
    def __init__(self,state,identity,h):
        n=checked(state,identity,h);self._identity=deepcopy(identity);self._state=deepcopy(state);self._hash=h;self._config=n['config_hash'];self._cache=DisplayCache(self._grid(n),n['config']['side_mm'])
    @staticmethod
    def _grid(n):return [[n['elevation_mm'][f'r{r}c{c}'] for c in range(n['config']['cols'])] for r in range(n['config']['rows'])]
    def advance(self,state,h):
        n=checked(state,self._identity,h);old=self._state;previous=old['natural']
        require(n['config_hash']==self._config and state['version']>=old['version'] and state['tick']>=old['tick'] and state['generation']==old['generation'],'snapshot order/grid/generation')
        require(state['version']!=old['version'] or h==self._hash,'same version conflict')
        m,stats=self._cache.advance(self._grid(n));changed_water=[o for o in n['water_ng'] if n['water_ng'][o]!=previous['water_ng'][o]]
        stats.update(water_stock_changed=sorted(changed_water),sea_level_changed=n['sea_level_mm']!=previous['sea_level_mm'],water_body_cache='INVALIDATE_ALL' if h!=self._hash else 'NO_NEW_SNAPSHOT',material_cache='INVALIDATE_ALL' if h!=self._hash else 'NO_NEW_SNAPSHOT')
        self._state=deepcopy(state);self._hash=h
        return dict(m,source_hash=h,version=state['version'],tick_ns=str(state['tick']),synthetic=True),stats
    def block_plan(self):return self._cache.block_plan(dict(source=digest(self._cache.current()),cells={}))
