"""Isolated coastal state/receipt adapter; no durable authority activation."""
import json, math, subprocess
from pathlib import Path
from src import m1_authority_bridge as b, road_natural, spatial
from src.m0 import canonical, digest, Rejected

KG,RHO,PHI=b.KG,b.RHO,b.PHI
WORKER=Path(__file__).resolve().parents[1]/'tools/m1_authority_coast_worker.cjs'
need=b.need


def geom(c,area):
    solid=bulk=0.
    for p,m in c['active']+c['substrate']:
        v=m/KG/2650; solid+=v; bulk+=v/(1-PHI[p])
    return c['base_m']+bulk/area,bulk-solid


def mask(cells,factor,level):
    n=5*factor; side=1000//factor; g=spatial.cached_geometry(n,n,side)
    e={c['id']:math.floor(geom(c,(side/1000)**2)[0]*1000+1e-9) for c in cells}
    return spatial.ocean_mask(e,level,g)


def genesis(factor):
    old=road_natural.genesis(factor); f=old['config']; area=(f['side_mm']/1000)**2; cells=[]
    for k,z in f['elevation'].items():
        bed=old['bed_solid_ng'][k]; target=bed//3
        c=dict(id=k,base_m=z/1000-.5,target_ng=target,active=[[0,target]],substrate=[[0,bed-target]],water_ng=old['water_ng'][k],pore_ng=0,susp_ng=0,q=[0.,0.],rain_rem=0)
        if k in old['sea']:c['pore_ng']=round(geom(c,area)[1]*RHO*KG)
        cells.append(c)
    s=dict(factor=factor,cells=cells,level=0,sea=old['sea'],tick=0,initial=list(b.totals(cells)),rain=0,sea_in=0,sea_out=0,solid_out=0,epoch=0)
    verify(s);return s


def verify(s):
    f=road_natural.fixture(s['factor']); area=(f['side_mm']/1000)**2; cells=s['cells']; need([c['id'] for c in cells]==list(f['elevation']),'cell support')
    for c in cells:
        for k in ('water_ng','pore_ng','susp_ng','target_ng'):b.integer(c[k])
        need(c['base_m']==f['elevation'][c['id']]/1000-.5 and c['target_ng']==500*f['area_mm2']*10**6*8//5//3,'fixed base/target')
        for p,m in c['active']+c['substrate']:need(type(p) is int and 0<=p<3,'packet');b.integer(m)
        a=sum(m for _,m in c['active']); bed=a+sum(m for _,m in c['substrate']);need(abs(a-min(c['target_ng'],bed))<=100,'active target')
        z,v=geom(c,area);need(c['pore_ng']/(RHO*KG)<=v+1e-10,'pore cap');need(len(c['q'])==2 and all(b.finite(q) for q in c['q']),'q')
        need(c['water_ng'] or (not c['susp_ng'] and c['q']==[0,0]),'dry state')
        need(type(c['rain_rem']) is int and 0<=c['rain_rem']<10**6,'rain remainder')
        if c['id'] in s['sea']:
            need(c['water_ng']==max(0,round((s['level']/1000-z)*area*RHO*KG)) and c['q']==[0,0] and not c['susp_ng'],'ocean target')
    need(s['sea']==mask(cells,s['factor'],s['level']),'ocean topology')
    for k in ('rain','sea_in','sea_out','solid_out','tick','epoch'):b.integer(s[k])
    w,m=b.totals(cells);need(w==s['initial'][0]+s['rain']+s['sea_in']-s['sea_out'] and m+s['solid_out']==s['initial'][1],'external balance')


def coast(s,level):
    need(type(level) is int and spatial.LOW<=level<=spatial.HIGH,'level'); area=(1/s['factor'])**2; new=mask(s['cells'],s['factor'],level); chosen=set(new); rows=[]
    for c in s['cells']:
        if c['id'] not in chosen:continue
        z,v=geom(c,area); w=max(0,round((level/1000-z)*area*RHO*KG)); p=round(v*RHO*KG); d=w+p-c['water_ng']-c['pore_ng']; m=c['susp_ng']; q=[-v*area for v in c['q']]
        s['sea_in']+=max(d,0);s['sea_out']+=max(-d,0);s['solid_out']+=m
        rows.append(dict(id=c['id'],surface_ng=w-c['water_ng'],pore_ng=p-c['pore_ng'],solid_out_ng=m,impulse=q));c.update(water_ng=w,pore_ng=p,susp_ng=0,q=[0.,0.])
    old=set(s['sea']);s.update(sea=new,level=level);return dict(level=level,connected=sorted(chosen-old),disconnected=sorted(old-chosen),rows=rows)


def change(s,level):
    verify(s);x=b.copy(s);r=coast(x,level);verify(x);return x,r


def faces(n):
    return [(0,-1 if x==0 else y*n+x-1,-1 if x==n else y*n+x) for y in range(n) for x in range(n+1)]+[(1,-1 if y==0 else (y-1)*n+x,-1 if y==n else y*n+x) for x in range(n) for y in range(n+1)]


def worker(s,dt,cached=True,inject=False):
    area=(1/s['factor'])**2; cells=[];chosen=set(s['sea'])
    for c in s['cells']:
        z,_=geom(c,area);cells.append(dict(h=c['water_ng']/(RHO*KG*area),q=c['q'],z=z,A=[[p,[m/KG]] for p,m in c['active']],B=[[p,[m/KG]] for p,m in c['substrate']],S=[c['susp_ng']/KG],p=c['pore_ng']/(RHO*KG),base=c['base_m'],target=c['target_ng']/KG))
    inp=dict(config=b.config()['material'],n=5*s['factor'],dx=1/s['factor'],initialPorosity=PHI[0],dt_ns=dt,epoch=s['epoch'],cached=cached,inject=inject,cells=cells,ocean=[c['id'] in chosen for c in s['cells']])
    p=subprocess.run(['node',str(WORKER)],input=canonical(inp),text=True,capture_output=True,timeout=20)
    need(p.returncode==0,'worker rejected: '+p.stderr[:500]);return json.loads(p.stdout)


def project(s,r):
    cells=s['cells']; n=len(cells); area=(1/s['factor'])**2; epoch=s['epoch']; sea={i for i,c in enumerate(cells) if c['id'] in s['sea']}; dw=[0]*n; db=[0]*n; ds=[0]*n; wo=[0]*n; bo=[0]*n; so=[0]*n; expected=set(); directions={}; seen=set(); water=[]; solid=[]; errors=[]; tau=[]
    for i,c in enumerate(cells):
        h=c['water_ng']/(RHO*KG*area);u=[q/h for q in c['q']] if h else [0.,0.]; scale=RHO*9.81*.025**2*math.hypot(*u)/h**(1/3) if h else 0.;tau.append([v*scale for v in u])
        if h and i not in sea:expected.update((i,i,k,-1) for k in 'ED')
    need(len(r['F'])==len(faces(5*s['factor'])),'face count')
    for index,(v,(axis,i,j)) in enumerate(zip(r['F'],faces(5*s['factor']))):
        need((v['id'],v['axis'],v['a'],v['b'])==(f'{epoch}:{index}',axis,i,j) and b.finite(v['w']),'face identity');need(all(len(v[k])==2 and all(b.finite(x) for x in v[k]) for k in ('L','R')),'face impulse');q=round(v['w']*RHO*KG)
        if i<0 or j<0:need(v['w']==0,'wall flux')
        else:
            dw[i]-=q;dw[j]+=q;wo[i]+=max(q,0);wo[j]+=max(-q,0);directions[i,j,axis]=q;directions[j,i,axis]=-q
            if v['w']:a,b1=(i,j) if v['w']>0 else (j,i);expected.add((a,b1,'T',axis))
            t=[(a+b1)*.5 for a,b1 in zip(tau[i],tau[j])];a,b1=(i,j) if t[axis]>=0 else (j,i)
            if i not in sea and j not in sea and math.hypot(*t)>0 and cells[a]['water_ng'] and sum(m for _,m in cells[a]['active']):expected.add((a,b1,'B',axis))
        water.append(dict(id=v['id'],axis=axis,a=i,b=j,amount_ng=q))
    for v in r['rows']:
        i,j,k,axis=v['i'],v['j'],v['kind'],v['axis']; key=(i,j,k,axis);need(v['k']==0 and key in expected and key not in seen,'solid membership');seen.add(key)
        need(b.finite(v['paid']) and b.finite(v['v']) and 0<=v['paid']<=v['v']+1e-13,'solid payment');q=round(v['paid']*KG)
        if k in 'EB':bo[i]+=q;db[i]-=q
        else:so[i]+=q;ds[i]-=q
        if k in 'DB':db[j]+=q
        else:ds[j]+=q
        solid.append(dict(kind=k,i=i,j=j,axis=axis,amount_ng=q))
    need(seen==expected,'missing solid receipt');dry=set()
    for v in r['dry']:
        i=v['i'];need(type(i) is int and 0<=i<n and i not in dry and r['next'][i]['h']==0,'dry receipt');dry.add(i);q=cells[i]['susp_ng']+ds[i];need(q>=0 and abs(q-v['S'][0]*KG)<=64,'dry payment');ds[i]-=q;db[i]+=q;solid.append(dict(kind='dry',i=i,j=i,axis=-1,amount_ng=q))
    out=[];need(len(r['next'])==n,'next shape')
    for i,(c,o) in enumerate(zip(cells,r['next'])):
        active=sum(v for _,v in c['active']);bed=active+sum(v for _,v in c['substrate']);need(wo[i]<=c['water_ng'] and bo[i]<=active and so[i]<=c['susp_ng'],'opening budget')
        p=round(o['p']*RHO*KG);w=c['water_ng']+c['pore_ng']+dw[i]-p;susp=c['susp_ng']+ds[i]
        # At exact dry transition, roundoff belongs to pore stock rather than creating carrier water.
        if o['h']==0:p+=w;w=0
        for q in (p,w,susp):b.integer(q)
        packets=o['A']+o['B'];raw=[l[1][0]*KG for l in packets];masses=b.allocate(raw,bed+db[i]);split=len(o['A']);pp=[[l[0],m] for l,m in zip(packets,masses)]
        e=[abs(w-o['h']*area*RHO*KG),abs(p-o['p']*RHO*KG),abs(susp-o['S'][0]*KG),*[abs(m-v) for m,v in zip(masses,raw)]];need(max(e)<=64,'projection');errors.extend(e)
        z=dict(c,water_ng=w,pore_ng=p,susp_ng=susp,active=pp[:split],substrate=pp[split:],q=o['q']);need(abs(geom(z,area)[0]-o['z'])<=1e-9,'bed projection');out.append(z)
    mom=[abs(math.fsum((v['q'][k]-c['q'][k])*area for c,v in zip(cells,out))-math.fsum(q[k] for q in r['imp'])) for k in range(2)];need(max(mom)<=1e-10 and b.totals(cells)==b.totals(out),'closed payment ledger')
    return out,dict(water=water,solid=solid,imp=r['imp'],max_projection_ng=max(errors),momentum_residual=mom,raw_hash=digest({k:v for k,v in r.items() if k!='calls'}))


def step(s,dt,cached=True,inject=False):
    verify(s);need(type(dt) is int and 0<dt<=1_000_000,'step cap');x=b.copy(s);area=(1/x['factor'])**2; chosen=set(x['sea']); rain=[]
    for c in x['cells']:
        if c['id'] in chosen:continue
        q,rem=divmod(c['rain_rem']+10*dt*(1000//x['factor'])**2,10**6);c['rain_rem']=rem;c['water_ng']+=q;x['rain']+=q;rain.append([c['id'],q,rem])
    raw=worker(x,dt,cached,inject);x['cells'],r=project(x,raw['result']);wet=sum(a['water_ng']==0 and c['water_ng']>0 for a,c in zip(s['cells'],x['cells']));dry=sum(a['water_ng']>0 and c['water_ng']==0 for a,c in zip(s['cells'],x['cells']));ext=coast(x,x['level']);x['tick']+=dt;x['epoch']+=1;verify(x)
    mom=[abs(math.fsum((v['q'][k]-c['q'][k])*area for c,v in zip(s['cells'],x['cells']))-math.fsum([*[p[k] for p in r['imp']],*[p['impulse'][k] for p in ext['rows']]])) for k in range(2)];need(max(mom)<=1e-10,'external momentum ledger')
    return x,dict(r,rain=rain,coast=ext,wet=wet,dry=dry,external_momentum_residual=mom),raw['propertyCalls']
