import copy,json,random,statistics,tempfile,time,sys
from fractions import Fraction as F
from src.m0 import canonical
from src.multi_domain_geometry_candidate import layout
from src.multi_domain_raster_candidate import rasters
from src.physical_durable_candidate import World
from tools.experiment_m0r182_multidomain import fixture,requests,oracle as stock_oracle,dump,reject

def oracle(data,members,req,v):
    tick,seq,rect,n,m=req;x,y,w,h=rect;den=w*h
    stock_oracle(data,members,(tick,seq,rect),v)
    sums=[[F(0) for _ in range(n)] for _ in range(m)]
    for member,d,layer in zip(members,data,v['layers']):
        g=d[2];dx,dy,dz=member['offset_nm'];a,b,u,z=g['rect'];a+=dx;b+=dy
        assert layer['domain_identity']==member['identity'];anchors={k:None for k in g['points']};edges=[]
        for j in range(m):
            Y=F(y)+F(j*h,m);Y1=F(y)+F((j+1)*h,m)
            for i in range(n):
                X=F(x)+F(i*w,n);X1=F(x)+F((i+1)*w,n)
                # Independent exact interval intersection and pixel area.
                area=max(F(0),min(X1,a+u)-max(X,a))*max(F(0),min(Y1,b+z)-max(Y,b))
                fraction=area/F(w*h,n*m);sums[j][i]+=fraction
                assert F(layer['land_overlap_numerators'][j][i],den)==fraction
                for k,(px,py,_) in g['points'].items():
                    if X<=px+dx<X1 and Y<=py+dy<Y1:
                        assert anchors[k] is None;anchors[k]=[j,i]
        assert layer['anchor_pixels']==anchors
        # Independent parametric clipping of the four finite segments.
        for side,P,Q in [('south',(a,b),(a+u,b)),('north',(a,b+z),(a+u,b+z)),('west',(a,b),(a,b+z)),('east',(a+u,b),(a+u,b+z))]:
            lo,hi=F(0),F(1)
            for A,B,L,H in zip(P,Q,(x,y),(x+w,y+h)):
                if A==B:
                    if not L<=A<=H:lo,hi=F(1),F(0);break
                else:lo=max(lo,F(L-A,B-A));hi=min(hi,F(H-A,B-A))
            if lo<hi:edges.append(dict(side=side,segment_nm=[[int(A+(B-A)*t) for A,B in zip(P,Q)] for t in (lo,hi)]))
        assert layer['boundary_segments']==edges
    for j in range(m):
        for i in range(n):assert F(v['unknown_numerators'][j][i],den)==1-sums[j][i]>=0

def science():
    with tempfile.TemporaryDirectory() as d:
        data,mem,s,l=fixture(d);base=requests(data,mem);rng=random.Random(186)
        req=tuple((*r,3+i%5,2+i%4) for i,r in enumerate(base))+tuple((base[i%len(base)][0],base[i%len(base)][1],[rng.randrange(-10**7,5*10**7),rng.randrange(-2*10**7,2*10**7),rng.randrange(1,6*10**7),rng.randrange(1,4*10**7)],rng.randrange(1,9),rng.randrange(1,9)) for i in range(30))
        out=rasters(l,l.pin,s,req);assert out==rasters(l,l.pin,s,req,separable=False)
        for r,v in zip(req,out):oracle(data,mem,r,v)
        subcount=0
        for n in (2,3):
            mm=mem[:n];ll=layout('m182-m186-subset',mm);ss={a['identity']:s[a['identity']] for a in mm};rr=tuple((*r,3,5) for r in requests(data[:n],mm));vv=rasters(ll,ll.pin,ss,rr)
            for r,v in zip(rr,vv):oracle(data[:n],mm,r,v)
            subcount+=len(vv)
        r=req[0];a=mem[0]['identity'];bad=copy.deepcopy(mem);bad[1]['offset_nm'][0]-=1;bl=layout('m182-overlap',bad)
        foreign=dict(s);foreign[a]=s[mem[1]['identity']];wrong=dict(r[1]);wrong[a]=1
        controls=[lambda:rasters(bl,bl.pin,s,(r,)),lambda:rasters(l,'0'*64,s,(r,)),lambda:rasters(l,l.pin,foreign,(r,)),lambda:rasters(l,l.pin,s,((r[0]+1,*r[1:]),)),lambda:rasters(l,l.pin,s,((r[0],wrong,*r[2:]),)),lambda:rasters(l,l.pin,s,((*r[:3],65,1),)),lambda:rasters(l,l.pin,s,((*r[:3],True,1),)),lambda:rasters(l,l.pin,s,((r[0],r[1],[0,0,0,1],1,1),)),lambda:rasters(l,l.pin,s,()),lambda:rasters(l,l.pin,s,(r,)*65),lambda:rasters(l,l.pin,s,((r[0],{},*r[2:]),)),lambda:rasters(l,l.pin,s,((r[0],r[1],r[2]),))]
        rejected=sum(reject(f) for f in controls);assert rejected==len(controls)
        v=rasters(l,l.pin,s,(r,r));v[0]['layers'][0]['land_overlap_numerators'][0][0]=-1;v[0]['stocks'][0]['water_ng']=-1;assert v[1]==out[0]
        for c,gen,g,decl,path,rows,ident,head,cap,states,before in data:
            assert path.read_bytes()==before;world=World(path,c,gen)
            try:assert dump(world)==rows
            finally:world.close()
            assert path.read_bytes()==before
        return dict(domains=4,commits=8,native_stages=56,snapshots=12,views=len(out),subset_views=subcount,pixels=sum(v['cols']*v['rows'] for v in out),random_cases=30,rejected=rejected,db_unchanged=4,outputs=out)

def cost():
    with tempfile.TemporaryDirectory() as d:
        data,mem,s,l=fixture(d);req=tuple((*r,32,32) for r in requests(data,mem)[:6]);ref=rasters(l,l.pin,s,req,separable=False);pairs=[]
        for i in range(5):
            p={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(3):assert rasters(l,l.pin,s,req,separable=mode)==ref
                p[str(mode)]=time.perf_counter_ns()-t
            pairs.append(p)
        ratios=[p['True']/p['False'] for p in pairs];median=statistics.median(ratios);faster=sum(x<1 for x in ratios)
        return dict(pairs_ns=pairs,median_ratio=median,faster_pairs=faster,adopted=median<=.95 and faster>=4,calls_per_side=3,requests_per_call=6)
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
