"""Read-only local-static terrain projection; exact rational slope/LOD, no solver."""
from fractions import Fraction as F
from src.micro_world_map import checked, require
from src.m0 import digest

CUTS=(F(0),F(1,10),F(1,2),F(1),F(2))
def pair(x):
    x=F(x); return [str(x.numerator),str(x.denominator)]

def analyze(z, side):
    require(type(z) is list and 2<=len(z)<=64 and type(z[0]) is list, 'rows')
    rows,cols=len(z),len(z[0]); require(2<=cols<=64 and rows%2==cols%2==0,'even bounded grid')
    require(type(side) is int and side>0,'side')
    require(all(type(row) is list and len(row)==cols and all(type(v) is int for v in row) for row in z),'integer elevations')
    cells=[]; bins=[0]*6; blocks=[]; error=F(0)
    for r in range(rows):
        for c in range(cols):
            l,h=max(0,c-1),min(cols-1,c+1); u,d=max(0,r-1),min(rows-1,r+1)
            gx=F(z[r][h]-z[r][l],(h-l)*side); gy=F(z[d][c]-z[u][c],(d-u)*side)
            s2=gx*gx+gy*gy; b=sum(s2>k*k for k in CUTS); bins[b]+=1
            cells.append(dict(id=f'r{r}c{c}',elevation_mm=z[r][c],gradient_col=pair(gx),gradient_row=pair(gy),slope_squared=pair(s2),bin=b))
    for r in range(0,rows,2):
        for c in range(0,cols,2):
            child=[(i,j) for i in (r,r+1) for j in (c,c+1)]; vals=[z[i][j] for i,j in child]; m=F(sum(vals),4)
            error=max(error,*(abs(v-m) for v in vals)); blocks.append(dict(id=f'r{r//2}c{c//2}',children=[f'r{i}c{j}' for i,j in child],mean_mm=pair(m),min_mm=min(vals),max_mm=max(vals),area_mm2=4*side*side))
    vals=[v for row in z for v in row]; total=sum(vals)*side*side
    require(sum(F(*map(int,b['mean_mm']))*b['area_mm2'] for b in blocks)==total,'LOD integral')
    return dict(rows=rows,cols=cols,side_mm=side,cells=cells,blocks=blocks,bins=bins,area_mm2=rows*cols*side*side,min_mm=min(vals),max_mm=max(vals),mean_mm=pair(F(sum(vals),len(vals))),elevation_area_integral_mm3=str(total),max_lod_abs_error_mm=pair(error))

def project(state, identity, expected_hash, baseline=None, baseline_hash=None):
    n=checked(state,identity,expected_hash); f=n['config']; rows,cols=f['rows'],f['cols']
    def grid(n):return [[n['elevation_mm'][f'r{r}c{c}'] for c in range(cols)] for r in range(rows)]
    z=grid(n); out=analyze(z,f['side_mm']); out.update(source_hash=expected_hash,version=state['version'],tick_ns=str(state['tick']),frame='local-static; row down',synthetic=True,baseline_hash=baseline_hash)
    if baseline is not None:
        b=checked(baseline,identity,baseline_hash);require(b['config_hash']==n['config_hash'] and baseline['version']<=state['version'] and baseline['tick']<=state['tick'],'comparison grid/order'); old=grid(b)
        delta=[z[r][c]-old[r][c] for r in range(rows) for c in range(cols)];out['change']=dict(positive=sum(d>0 for d in delta),negative=sum(d<0 for d in delta),unchanged=sum(d==0 for d in delta),min_mm=min(delta),max_mm=max(delta),signed_elevation_area_integral_mm3=str(sum(delta)*f['area_mm2']))
        for c,d in zip(out['cells'],delta):c['delta_mm']=d
    else:require(baseline_hash is None,'baseline missing')
    require(digest(state)==expected_hash,'source mutation');return out
