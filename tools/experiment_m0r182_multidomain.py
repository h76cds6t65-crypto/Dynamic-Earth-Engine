"""Independent support/stock checks over actual committed M172 synthetic domains."""
import copy,json,random,statistics,time,tempfile,sys
from dataclasses import replace
from fractions import Fraction as F
from src.m0 import canonical,digest
from src.physical_durable_candidate import World,clock
from src.multi_domain_geometry_candidate import layout,views,overlap
from tools.experiment_m0r172_geometry import setup,oracle_view,reject,dump,independent_totals

def fixture(d):
    data=[setup(d,i) for i in range(4)];members=[];sources={}
    # Touching footprints 0 and 1; gaps between other domains, nonzero vertical offsets.
    for i,(c,s,g,decl,path,rows,ident,head,cap,states,before) in enumerate(data):
        x,y,w,h=g['rect'];target=[(0,0),(w,0),(3*w,-h),(5*w,h)][i]
        members.append(dict(identity=ident,domain=json.loads(decl.payload)['domain'],declaration_pin=decl.pin,capture_pin=cap.pin,head=head,offset_nm=[target[0]-x,target[1]-y,i*1000]))
        sources[ident]=(decl,cap)
    l=layout('m182-explicit-shared-frame',members)
    return data,members,sources,l

def requests(data,members):
    rects=([0,0,2*10**7,10**7],[10**7,0,1,1],[-1,-10**7,10**8,3*10**7],[2*10**7,0,10**7,10**7],[-10**8,-10**8,10,10],[3*10**7,-10**7,10**7,10**7])
    return tuple((clock(data[0][9][seq])[1],{m['identity']:seq for m in members},list(r)) for seq in range(3) for r in rects)

def oracle(data,members,req,v):
    tick,seqs,rect=req;vis={};stocks={};edges=[];assert v['tick']==tick and v['physical_contact'] is None and not v['atomic_multidomain']
    for m,(c,s,g,decl,path,rows,ident,head,cap,states,before),pin in zip(members,data,v['pins']):
        seq=seqs[ident];st=states[seq];dx,dy,dz=m['offset_nm'];x,y,w,h=rect
        expect,unknown,allstocks=oracle_view(g,st,[x-dx,y-dy,w,h]);assert sum(allstocks.values())==independent_totals(st['state'])['water']
        assert pin['state_pin']==digest(st) and (pin['version'],tick)==clock(st) and pin['capture_pin']==cap.pin and pin['head']==head
        for k,n in allstocks.items():stocks[(ident,k)]=(n,None if k in unknown else 'declared',k in expect)
        for k,n in expect.items():
            shape=g['points'].get(k);vis[(ident,k)]=([a+b for a,b in zip(shape,(dx,dy,dz))] if shape else [g['rect'][0]+dx,g['rect'][1]+dy,*g['rect'][2:]])
        edges.extend((ident,tuple(e)) for e in json.loads(cap.payload)['edges'])
    assert len(v['stocks'])==len(stocks) and {(r['domain_identity'],r['id']):(r['water_ng'],r['spatial_support'],r['visible']) for r in v['stocks']}==stocks
    assert all('water_ng' not in r for r in v['visible_rows'])
    assert len(v['visible_rows'])==len(vis) and {(r['domain_identity'],r['id']):r['geometry'].get('point_nm',r['geometry'].get('rect')) for r in v['visible_rows']}==vis
    assert [(e['domain_identity'],tuple(e['edge'])) for e in v['edges']]==edges
    for r in v['visible_rows']:
        if r['id'] in ('land/surface','land/soil'):
            i=next(i for i,m in enumerate(members) if m['identity']==r['domain_identity']);z=data[i][2]['surface_z']+members[i]['offset_nm'][2]
            assert (r['geometry']['z_nm']==z if r['id']=='land/surface' else r['geometry']['vertical_nm']==[z-10**8,z])

def science():
    with tempfile.TemporaryDirectory() as d:
        data,m,s,l=fixture(d);req=requests(data,m);out=views(l,l.pin,s,req,batched=False);assert out==views(l,l.pin,s,req)
        for r,v in zip(req,out):oracle(data,m,r,v)
        def modified(i,k,v):
            a=copy.deepcopy(m);a[i][k]=v;return layout('m182-explicit-shared-frame',a)
        def check(lay,source=s,requests=req):return views(lay,lay.pin,source,requests)
        a=m[0]['identity'];b=m[1]['identity'];bad=copy.deepcopy(m);bad[1]['domain']=m[0]['domain'];badid=copy.deepcopy(m);badid[1]['identity']=a
        wrong=copy.deepcopy(req[0][1]);wrong[a]=1;missing=copy.deepcopy(req[0][1]);missing[a]=99;short=copy.deepcopy(req[0][1]);del short[a]
        foreign=copy.copy(s);foreign[a]=s[b];truncated=copy.copy(s);del truncated[a]
        controls=[lambda:check(modified(1,'offset_nm',[m[1]['offset_nm'][0]-1,*m[1]['offset_nm'][1:]])),lambda:layout('m182-dup',bad),lambda:layout('m182-dup',badid),lambda:check(modified(0,'domain',['m172-foreign',*m[0]['domain'][1:]])),lambda:check(modified(0,'head','0'*64)),lambda:check(modified(0,'capture_pin','0'*64)),lambda:check(modified(0,'declaration_pin','0'*64)),lambda:views(l,'0'*64,s,req),lambda:check(replace(l,payload=l.payload+' ')),lambda:check(l,foreign),lambda:check(l,truncated),lambda:check(l,requests=((0,wrong,req[0][2]),)),lambda:check(l,requests=((0,missing,req[0][2]),)),lambda:check(l,requests=((0,short,req[0][2]),)),lambda:check(l,requests=((1,req[0][1],req[0][2]),)),lambda:check(l,requests=((0,req[0][1],[0,0,0,1]),)),lambda:check(l,requests=((0,req[0][1],[0,0,True,1]),)),lambda:layout('not-shared',m),lambda:check(modified(0,'offset_nm',[10**15,0,0])),lambda:check(l,requests=((False,req[0][1],req[0][2]),))]
        # Last offset control chosen to force an out-of-range translated endpoint: domain 3 starts positive.
        controls[-2]=lambda:check(modified(3,'offset_nm',[10**15,0,0]))
        controls.extend([lambda:check(replace(l,payload='!')),lambda:check(l,{**s,a:None}),lambda:check(replace(l,payload='{}'))])
        rejected=sum(reject(f) for f in controls);assert rejected==len(controls)
        subset_views=0
        for n in (2,3):
            sub=m[:n];sl=layout('m182-subset',sub);ss={z['identity']:s[z['identity']] for z in sub};sr=requests(data[:n],sub)
            sv=views(sl,sl.pin,ss,sr);assert sv==views(sl,sl.pin,ss,sr,batched=False)
            for r,v in zip(sr,sv):oracle(data[:n],sub,r,v)
            subset_views+=len(sv)
        mutable=views(l,l.pin,s,req);mutable[0]['pins'][0]['domain'][0]='bad';mutable[0]['edges'][0]['edge'][0]='bad';mutable[0]['rect'][0]=999;assert views(l,l.pin,s,req)==out
        for c,gen,g,decl,path,rows,ident,head,cap,states,before in data:
            assert path.read_bytes()==before;w=World(path,c,gen);assert dump(w)==rows;w.close();assert path.read_bytes()==before
    rng=random.Random(182);samples=[]
    for _ in range(500):
        a=[rng.randrange(-20,20),rng.randrange(-20,20),rng.randrange(1,20),rng.randrange(1,20)];b=[rng.randrange(-20,20),rng.randrange(-20,20),rng.randrange(1,20),rng.randrange(1,20)]
        x,y,w,h=a;u,v,r,s=b;ref=bool(set(range(x,x+w))&set(range(u,u+r)) and set(range(y,y+h))&set(range(v,v+s)));assert overlap(a,b)==ref;samples.append([a,b,ref])
    return dict(domains=4,commits=8,stages=56,snapshots=12,views=len(out),subset_views=subset_views,stock_rows=sum(len(v['stocks']) for v in out),rejected=rejected,db_unchanged=4,random_overlap_cases=len(samples),outputs=out,samples=samples)

def cost():
    with tempfile.TemporaryDirectory() as d:
        data,m,s,l=fixture(d);req=requests(data,m);ref=views(l,l.pin,s,req,batched=False);pairs=[]
        for i in range(5):
            p={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(5):assert views(l,l.pin,s,req,batched=mode)==ref
                p[str(mode)]=time.perf_counter_ns()-t
            pairs.append(p)
        ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);n=sum(x<1 for x in ratios)
        return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=n,calls_per_side=5,requests_per_call=len(req),adopted=med<=.95 and n>=4,thresholds={'median_ratio':.95,'faster_pairs':4})
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
