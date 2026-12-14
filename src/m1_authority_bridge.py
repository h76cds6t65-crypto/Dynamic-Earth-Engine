"""Schema19-compatible, isolated natural-only authority candidate; not activated."""
import json, math, os, subprocess
from pathlib import Path
from src import m0_v19 as old, road_natural
from src.m0 import canonical, digest, Rejected, MAX
from src.m0_v2 import connect, tx

KG=10**12; RHO=1000; DX=.5; AREA=DX**2; N=10; PHI=(1-1600/2650,.4,.5)
PIN='7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53'
WORKER=Path(__file__).resolve().parents[1]/'tools/m1_authority_worker.cjs'
ZERO='0'*64


def need(ok,msg):
    if not ok: raise Rejected(msg)


def integer(x):
    need(type(x) is int and 0<=x<=MAX,'integer stock or clock'); return x


def finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def copy(x): return json.loads(canonical(x))


def identity(mode):
    need(mode in ('legacy','physical'),'solver mode')
    return dict(old.identity('natural'),branch='m1-authority-bridge-v1-'+mode,schema=20)


def command(mode,key,version,op,**args):
    return dict(identity(mode),key=key,expected_version=version,op=op,args=args)


def config():
    f=road_natural.fixture(2)
    material={'id':'quartz-0p8mm','diameter':.0008,'density':2650,'c1':18,'c2':1,'erosionShields':.045,'bedload':True}
    return dict(version='M1-closed-bridge-v1',kernel_sha256=PIN,frame='local-static',factor=2,side_mm=500,rows=N,cols=N,boundary='reflective',rain=False,stage_mm=5500,initial_velocity_m_s=[.3,.2],porosity=list(PHI),base_elevation_mm=f['elevation'],registry={k:{'owner':o,'unit':u,'frame':'local-static'} for k,o,u in [('water_ng','HYD','ng'),('pore_ng','HYD','ng'),('susp_ng','HYD','ng'),('q','HYD','m2/s'),('active','GEO','ng'),('substrate','GEO','ng'),('base_m','GEO','m'),('target_ng','GEO','ng'),('derived_elevation_m','GEO','m')]},material={'schema':1,'mode':'physical','fluid':{'density':RHO,'nu':1e-6},'settling':'FC-v1','bedload':'WP-v1','materials':[material]})


def ids(): return [f'r{r}c{c}' for r in range(N) for c in range(N)]


def geometry(c):
    solid=bulk=0.
    for p,m in c['active']+c['substrate']:
        v=(m/KG)/2650; solid+=v; bulk+=v/(1-PHI[p])
    return c['base_m']+bulk/AREA,bulk-solid


def initial_cells(rest=False):
    legacy=road_natural.genesis(2); cells=[]
    for k in ids():
        bed=legacy['bed_solid_ng'][k]; target=bed//3; z=legacy['elevation_mm'][k]
        c=dict(id=k,base_m=z/1000-.5,target_ng=target,active=[[0,target]],substrate=[[0,bed-target]],water_ng=(5500-z)*legacy['config']['area_mm2']*10**6,pore_ng=0,susp_ng=0,q=[0.,0.])
        _,void=geometry(c); c['pore_ng']=round(void*RHO*KG)
        h=c['water_ng']/(RHO*KG*AREA); c['q']=[0.,0.] if rest else [.3*h,.2*h]; cells.append(c)
    return cells


def totals(cells):
    return (sum(c['water_ng']+c['pore_ng'] for c in cells),sum(c['susp_ng']+sum(m for _,m in c['active']+c['substrate']) for c in cells))


def genesis(mode):
    s=old.genesis('natural')
    if mode=='physical':
        cells=initial_cells(); s['natural']=dict(config=config(),config_hash=digest(config()),solver_tick=0,cells=cells,initial_totals_ng=list(totals(cells)))
    else: identity(mode)
    return s


def verify_natural(x,tick):
    need(set(x)=={'config','config_hash','solver_tick','cells','initial_totals_ng'} and x['config']==config() and x['config_hash']==digest(config()),'candidate config')
    need(x['solver_tick']==tick and type(tick) is int,'physics clock')
    initial=initial_cells(); need(len(x['cells'])==len(initial),'cell count')
    for c,ref in zip(x['cells'],initial):
        need(set(c)==set(ref) and all(c[k]==ref[k] for k in ('id','base_m','target_ng')),'cell identity/geometry')
        for k in ('water_ng','pore_ng','susp_ng','target_ng'): integer(c[k])
        for k in ('active','substrate'):
            need(type(c[k]) is list,'packets')
            for p,m in c[k]: need(type(p) is int and 0<=p<3,'porosity'); integer(m)
        a=sum(m for _,m in c['active']); b=sum(m for _,m in c['substrate'])
        need(abs(a-min(c['target_ng'],a+b))<=100,'active target rounding')
        need(len(c['q'])==2 and all(finite(v) for v in c['q']),'momentum')
        need(c['water_ng']>0 or (c['susp_ng']==0 and c['q']==[0,0]),'dry state')
        z,pore=geometry(c); need(finite(z) and c['pore_ng']/(RHO*KG)<=pore+1e-10,'pore geometry')
    need(list(totals(initial))==x['initial_totals_ng']==list(totals(x['cells'])),'exact global mass')


def verify(s,mode):
    if mode=='legacy': old.invariant(s); return
    ref=old.genesis('natural'); need(set(s)==set(ref),'state fields')
    for k in ('profile','stock','pending','boundary','civil','trade','land','permissions','delegations'): need(s[k]==ref[k],'natural-only state')
    for k in ('version','tick','generation'): integer(s[k])
    need(s['generation']>0,'lease'); verify_natural(s['natural'],s['tick'])


def si(c):
    z,_=geometry(c)
    return dict(h=c['water_ng']/(RHO*KG*AREA),q=c['q'],z=z,A=[[p,[m/KG]] for p,m in c['active']],B=[[p,[m/KG]] for p,m in c['substrate']],S=[c['susp_ng']/KG],p=c['pore_ng']/(RHO*KG),base=c['base_m'],target=c['target_ng']/KG)


def faces():
    return [(0,-1 if x==0 else y*N+x-1,-1 if x==N else y*N+x) for y in range(N) for x in range(N+1)]+[(1,-1 if y==0 else (y-1)*N+x,-1 if y==N else y*N+x) for x in range(N) for y in range(N+1)]


def worker(cells,dt,epoch,*,cached=True,inject=False):
    inp=dict(config=config()['material'],n=N,dx=DX,initialPorosity=PHI[0],dt_ns=dt,epoch=epoch,cached=cached,inject=inject,cells=[si(c) for c in cells])
    try:
        p=subprocess.run(['node',str(WORKER)],input=canonical(inp),text=True,capture_output=True,timeout=15)
        need(p.returncode==0,'worker rejected: '+next((v[:160] for v in p.stderr.splitlines() if v.startswith('Error:')),p.stderr.splitlines()[-1][:120]) if p.stderr else 'worker rejected')
        return json.loads(p.stdout)
    except (OSError,subprocess.TimeoutExpired,json.JSONDecodeError) as e: raise Rejected('worker unavailable') from e


def allocate(raw,target):
    """Deterministic integer reconciliation, bounded by 64 ng per packet."""
    integer(target); need(all(finite(v) and v>=0 for v in raw),'packet projection')
    a=[math.floor(v) for v in raw]; delta=target-sum(a)
    need(abs(delta)<=64*len(raw),'packet correction budget')
    order=sorted(range(len(a)),key=lambda i:(-(raw[i]-a[i]),i)) if delta>=0 else sorted(range(len(a)),key=lambda i:(raw[i]-a[i],i))
    while delta:
        progress=False
        for i in order:
            sign=1 if delta>0 else -1
            if a[i]+sign>=0 and abs(a[i]+sign-raw[i])<=64:
                a[i]+=sign; delta-=sign; progress=True
                if not delta: break
        need(progress,'packet rounding unresolved')
    need(sum(a)==target and all(abs(a[i]-v)<=64 for i,v in enumerate(raw)),'packet rounding bound')
    return a


def project(cells,raw,epoch):
    n=len(cells); dw=[0]*n; db=[0]*n; ds=[0]*n; wo=[0]*n; bo=[0]*n; so=[0]*n; water=[]; solid=[]; directions={}; seen=set(); errors=[]
    F=raw['F']; need(len(F)==len(faces()),'face count')
    expected={(i,i,0,k,-1) for i,c in enumerate(cells) if c['water_ng'] for k in ('E','D')}
    tau=[]
    for c in cells:
        h=c['water_ng']/(RHO*KG*AREA); u=[v/h for v in c['q']] if h else [0.,0.]
        scale=RHO*9.81*.025**2*math.hypot(*u)/h**(1/3) if h else 0.
        tau.append([v*scale for v in u])
    for index,(r,(axis,i,j)) in enumerate(zip(F,faces())):
        need((r['id'],r['axis'],r['a'],r['b'])==(f'{epoch}:{index}',axis,i,j) and finite(r['w']),'face identity')
        need(all(len(r[k])==2 and all(finite(v) for v in r[k]) for k in ('L','R')),'face momentum')
        q=round(r['w']*RHO*KG)
        if i<0 or j<0: need(r['w']==0,'closed boundary')
        else:
            dw[i]-=q; dw[j]+=q; wo[i]+=max(q,0); wo[j]+=max(-q,0)
            directions[(i,j,axis)]=q; directions[(j,i,axis)]=-q
            if r['w']:
                a,b=(i,j) if r['w']>0 else (j,i); expected.add((a,b,0,'T',axis))
            t=[(a+b)*.5 for a,b in zip(tau[i],tau[j])]; a,b=(i,j) if t[axis]>=0 else (j,i)
            if math.hypot(*t)>0 and cells[a]['water_ng'] and sum(m for _,m in cells[a]['active']): expected.add((a,b,0,'B',axis))
        water.append(dict(id=r['id'],axis=axis,a=i,b=j,amount_ng=q))
    for r in raw['rows']:
        i,j,k,kind,axis=r['i'],r['j'],r['k'],r['kind'],r['axis']; key=(i,j,k,kind,axis)
        need(type(i) is type(j) is int and 0<=i<n and 0<=j<n and type(k) is int and k==0 and kind in ('E','D','B','T') and key not in seen,'solid receipt identity'); seen.add(key)
        need(finite(r['paid']) and finite(r['v']) and 0<=r['paid']<=r['v']+1e-13,'solid payment')
        if kind in ('E','D'): need(i==j and axis==-1,'local receipt')
        else: need((i,j,axis) in directions and (kind!='T' or directions[i,j,axis]>=0),'transport face')
        q=round(r['paid']*KG)
        if kind in ('E','B'): bo[i]+=q; db[i]-=q
        else: so[i]+=q; ds[i]-=q
        if kind in ('D','B'): db[j]+=q
        else: ds[j]+=q
        solid.append(dict(kind=kind,source=i,destination=j,material='quartz-0p8mm',axis=axis,amount_ng=q))
    need(seen==expected,'solid receipt membership')
    out=[]; need(len(raw['next'])==n,'next shape')
    for i,(c,o) in enumerate(zip(cells,raw['next'])):
        active=sum(v for _,v in c['active']); bed=active+sum(v for _,v in c['substrate'])
        need(wo[i]<=c['water_ng'] and bo[i]<=active and so[i]<=c['susp_ng'],'opening donor budget')
        w=c['water_ng']+c['pore_ng']+dw[i]; pore=round(o['p']*RHO*KG); surface=w-pore
        integer(surface); integer(pore); susp=c['susp_ng']+ds[i]; integer(susp)
        need(abs(surface-o['h']*AREA*RHO*KG)<=64 and abs(susp-o['S'][0]*KG)<=64,'surface/suspension projection')
        packets=o['A']+o['B']; raw_ng=[l[1][0]*KG for l in packets]; masses=allocate(raw_ng,bed+db[i]); split=len(o['A'])
        errors.extend([abs(surface-o['h']*AREA*RHO*KG),abs(pore-o['p']*RHO*KG),abs(susp-o['S'][0]*KG),*[abs(a-b) for a,b in zip(masses,raw_ng)]])
        p=[ [l[0],m] for l,m in zip(packets,masses)]
        z=dict(c,water_ng=surface,pore_ng=pore,susp_ng=susp,active=p[:split],substrate=p[split:],q=o['q']); need(abs(geometry(z)[0]-o['z'])<=1e-9,'bed projection'); out.append(z)
    imp=raw['imp']; need(len(imp)==4 and all(len(v)==2 and all(finite(q) for q in v) for v in imp),'impulse shape')
    mom=[abs(math.fsum((b['q'][k]-a['q'][k])*AREA for a,b in zip(cells,out))-math.fsum(v[k] for v in imp)) for k in range(2)]
    need(max(mom)<=1e-10,'vector momentum')
    need(totals(out)==totals(cells),'exact integer water/solid')
    return out,dict(water=water,solid=solid,impulses=imp,momentum_residual=mom,max_projection_ng=max(errors),raw_hash=digest({k:v for k,v in raw.items() if k!='calls'}),water_residual_ng=0,solid_residual_ng=0)


def physical_step(x,start,end,epoch,*,cached=True,inject=False):
    verify_natural(x,start); need(type(end) is int and 0<end-start<=5_000_000,'candidate step bound')
    raw=worker(x['cells'],end-start,epoch,cached=cached,inject=inject); cells,r=project(x['cells'],raw['result'],epoch)
    out=dict(x,cells=cells,solver_tick=end); verify_natural(out,end)
    return out,dict(status='APPLIED',module='HYD+GEO:closed-material-bridge-v1',start=start,end=end,**r),raw['propertyCalls']


def validate(actor,p,mode):
    need(type(p) is dict and all(type(p.get(k)) is type(v) and p[k]==v for k,v in identity(mode).items()),'candidate identity')
    old.validate(actor,dict(p,**old.identity('natural')),'natural')
    need(p['op'] in (('step','sea_level','rotate') if mode=='legacy' else ('step','rotate')),'candidate operation')


def apply(actor,p,s,mode):
    validate(actor,p,mode); verify(s,mode); need(p['expected_version']==s['version']<MAX,'stale version')
    if mode=='legacy':
        after,r=old.apply(actor,dict(p,**old.identity('natural')),s); effects=r['effects']
    else:
        after=copy(s); a=p['args']
        if p['op']=='rotate':
            need(actor=='admin' and not a and after['generation']<MAX,'lease rotation'); after['generation']+=1; effects=[]
        else:
            need(actor=='coordinator' and set(a)=={'to'},'step owner/fields'); end=integer(a['to'])
            after['natural'],r,_=physical_step(s['natural'],s['tick'],end,s['version']); after['tick']=end; effects=[r]
        after['version']+=1
    verify(after,mode)
    return after,dict(identity(mode),actor=actor,key=p['key'],payload_hash=digest(p),version=after['version'],tick=after['tick'],effects=effects,state_hash=digest(after))


class World:
    """Separate schema and durable journal/outbox; original runtime untouched."""
    def __init__(self,path,mode='physical'):
        self.mode=mode; self.identity=identity(mode); self.db=connect(path)
        try:
            with tx(self.db):
                existing={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                need(not existing or existing=={'state20','journal20','outbox20','checkpoint20'},'foreign schema')
                self.db.execute('CREATE TABLE IF NOT EXISTS state20(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,chain TEXT NOT NULL,identity TEXT NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS journal20(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))')
                self.db.execute('CREATE TABLE IF NOT EXISTS outbox20(version INTEGER PRIMARY KEY REFERENCES journal20(version),receipt TEXT NOT NULL)')
                self.db.execute('CREATE TABLE IF NOT EXISTS checkpoint20(version INTEGER PRIMARY KEY,state TEXT NOT NULL,chain TEXT NOT NULL,hash TEXT NOT NULL)')
                if not existing: self.db.execute('INSERT INTO state20 VALUES(1,?,?,?)',(canonical(genesis(mode)),ZERO,canonical(self.identity)))
            self.verify()
        except BaseException: self.db.close(); raise
    def close(self): self.db.close()
    def row(self):
        r=self.db.execute('SELECT state,chain,identity FROM state20 WHERE id=1').fetchone(); need(r and r[2]==canonical(self.identity),'database identity'); return r
    def snapshot(self):
        with tx(self.db): return json.loads(self.row()[0])
    def _replay(self):
        s=genesis(self.mode); prev=ZERO; cps={v:(raw,h,d) for v,raw,h,d in self.db.execute('SELECT version,state,chain,hash FROM checkpoint20')}
        def check():
            if s['version'] in cps: need(cps.pop(s['version'])==(canonical(s),prev,digest([s,prev])),'checkpoint mismatch')
        check()
        for v,a,k,p,r,h in self.db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal20 ORDER BY version'):
            cmd=json.loads(p); s,receipt=apply(a,cmd,s,self.mode); prev=digest([prev,a,cmd,receipt]); need((v,k,p,r,h)==(s['version'],cmd['key'],canonical(cmd),canonical(receipt),prev),'journal mismatch'); check()
        need(not cps,'checkpoint version'); need(list(self.db.execute('SELECT version,receipt FROM journal20 ORDER BY version'))==list(self.db.execute('SELECT version,receipt FROM outbox20 ORDER BY version')),'outbox mismatch')
        raw,h,_=self.row(); need((raw,h)==(canonical(s),prev),'state mismatch'); return s,prev
    def verify(self):
        with tx(self.db): return self._replay()[0]
    def checkpoint(self):
        with tx(self.db):
            s,h=self._replay(); v=s['version']; d=digest([s,h]); self.db.execute('INSERT OR IGNORE INTO checkpoint20 VALUES(?,?,?,?)',(v,canonical(s),h,d)); return d
    def execute(self,actor,p,generation,*,_crash=None):
        validate(actor,p,self.mode)
        with tx(self.db):
            raw,h,_=self.row(); s=json.loads(raw); need(type(generation) is int and generation==s['generation'],'stale lease')
            row=self.db.execute('SELECT payload,receipt FROM journal20 WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if row: need(row[0]==canonical(p),'idempotency conflict'); return json.loads(row[1])
            s,r=apply(actor,p,s,self.mode); h=digest([h,actor,p,r]); rr=canonical(r); v=s['version']
            self.db.execute('INSERT INTO journal20 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h)); self.db.execute('UPDATE state20 SET state=?,chain=? WHERE id=1',(canonical(s),h)); self.db.execute('INSERT INTO outbox20 VALUES(?,?)',(v,rr))
            if _crash=='before': os._exit(81)
        if _crash=='after': os._exit(82)
        return r
