"""E047 same native world, independent per-transition reconciliation."""
import json,tempfile,pathlib
from unittest.mock import patch
from src import m0_v19 as r,cycle_envelope as cycle,core_recovery_audit as audit
from src.m0 import Rejected,digest
C=250_000_000

def sequence():
    return [('alice','build',dict(project_id='house',village='A',plot='r3c4',kind='house')),
            ('coordinator','step',dict(to=C)),
            ('coordinator','migrate',dict(village='B',destination='A',count=1,cohort='adult',level=4)),
            ('coordinator','birth',dict(village='A',count=1)),
            ('coordinator','mature',dict(village='A',count=1,cohort='dependent',level=2)),
            ('coordinator','death',dict(village='A',count=1,cohort='adult',level=2)),
            ('alice','offer',dict(contract_id='e047',seller='A',buyer='B',grain_g=2,price=3,expiry=4*C)),
            ('bob','accept',dict(contract_id='e047')),
            ('alice','dispatch',dict(contract_id='e047')),
            ('coordinator','step',dict(to=2*C)),
            ('coordinator','step',dict(to=3*C))]

def cargo(s):
    return sum(x['grain_g'] for x in s['trade']['contracts'].values() if x['status'] in ('IN_TRANSIT','HELD'))

def stocks(n):
    return sum(n['water_ng'].values()),sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())

def check(before,after,op,args,receipt):
    # Independent reconciliation: no calls to production ledger invariant helpers.
    old=before['civil']['villages']; new=after['civil']['villages']; a,b=before['natural'],after['natural']
    residual={}; delta={}; dispatch=2 if op=='dispatch' else 0
    delivered=2 if op=='step' and args['to']==3*C else 0
    food=[x for x in receipt['effects'] if x.get('module')=='C01/C03/C04/C05/C06:demography-cycle-v1']
    trade=[x for x in receipt['effects'] if x.get('module')=='C09/C10:delivery-v1']
    assert len(food)==int(op=='step')
    if dispatch or delivered:
        assert len(trade)==1 and trade[0]['grain_g']==2 and trade[0]['contract_id']=='e047'
        assert trade[0]['status']==('IN_TRANSIT' if dispatch else 'DELIVERED')
    for k in ('A','B'):
        p,q=old[k],new[k]; pd=0; changes={f:0 for f in ('births','deaths','inbound','outbound')}
        if op=='birth' and k==args['village']:pd=args['count'];changes['births']=pd
        if op=='death' and k==args['village']:pd=-args['count'];changes['deaths']=-pd
        if op=='migrate':
            if k==args['village']:pd=-args['count'];changes['outbound']=-pd
            elif k==args['destination']:pd=args['count'];changes['inbound']=pd
        residual[k+'.population']=q['population']-p['population']-pd
        for f,x in changes.items():residual[k+'.'+f]=q['demography'][f]-p['demography'][f]-x
        h=q['harvest_g']-p['harvest_g'];c=q['consumed_g']-p['consumed_g'];sh=q['shortage_g']-p['shortage_g'];irr=q['irrigation_ng']-p['irrigation_ng']
        person=q['demography']['person_cycles']-p['demography']['person_cycles']
        residual[k+'.person_cycles']=person-(p['population'] if food else 0)
        residual[k+'.food_demand']=c+sh-person
        residual[k+'.grain']=q['grain_g']-p['grain_g']-h+c+(dispatch if k=='A' else -delivered)
        residual[k+'.irrigation_recipe']=irr-2_000_000_000*h
        if food:
            for f,x in [('harvest_g',h),('consumed_g',c),('shortage_g',sh),('irrigation_ng',irr)]:residual[k+'.receipt.'+f]=food[0]['villages'][k][f]-x
        else:
            residual[k+'.no_cycle']=abs(h)+abs(c)+abs(sh)+abs(irr)
        residual[k+'.tokens']=after['trade']['tokens'][k]-before['trade']['tokens'][k]-(3 if k=='A' else -3)*int(bool(delivered))
        delta[k]=dict(population=pd,harvest_g=h,consumed_g=c,shortage_g=sh,irrigation_ng=irr,grain_g=q['grain_g']-p['grain_g'])
    residual['cargo']=cargo(after)-cargo(before)-dispatch+delivered
    residual['migration']=sum(delta[k]['population'] for k in delta)-(args['count'] if op=='birth' else -args['count'] if op=='death' else 0)
    w0,s0=stocks(a);w1,s1=stocks(b)
    boundary=lambda f:b[f]-a[f]
    irrigation=sum(v['irrigation_ng'] for v in delta.values())
    residual['water']=w1-w0-boundary('rain_in_ng')-boundary('sea_in_ng')+boundary('sea_out_ng')+boundary('irrigation_out_ng')
    residual['solid']=s1-s0+boundary('sediment_out_ng')
    residual['irrigation_cross']=boundary('irrigation_out_ng')-irrigation
    residual['grain_global']=sum(v['grain_g']-v['harvest_g']+v['consumed_g'] for v in delta.values())+cargo(after)-cargo(before)
    if food:
        residual['receipt_water']=food[0]['water_sink_ng']-irrigation
        residual['receipt_food_source']=food[0]['dry_biomass_source_g']-sum(v['harvest_g'] for v in delta.values())
        residual['receipt_food_sink']=food[0]['food_sink_g']-sum(v['consumed_g'] for v in delta.values())
    assert all(x==0 for x in residual.values()),residual
    return dict(residual=residual,delta=delta,cargo_g=cargo(after),water_ng=w1,solid_ng=s1,tokens=after['trade']['tokens'],population={k:v['population'] for k,v in new.items()})

def raw(w):
    return {t:list(w.db.execute('SELECT * FROM '+t+' ORDER BY 1')) for t in ('state19','journal19','outbox19','checkpoint19')}

def rejected(w,fn):
    prior=raw(w)
    try:fn()
    except Rejected as e:reason=str(e)
    else:raise AssertionError('expected rejection')
    assert raw(w)==prior
    return reason

def exercise(root,with_faults):
    path=pathlib.Path(root)/('fault.db' if with_faults else 'control.db');w=r.World(path);rows=[];rejects=[];cmds=[]
    try:
        for i,(actor,op,args) in enumerate(sequence()):
            p=r.command('e047-'+str(i),i,op,**args);cmds.append((actor,p));before=w.snapshot()
            if with_faults and i==2:
                bad=r.command('invalid-migration',i,'migrate',village='B',destination='A',count=99,cohort='adult',level=4)
                rejects.append(rejected(w,lambda:w.execute(actor,bad,1)))
            if with_faults and i==8:
                bad=r.command('invalid-dispatch',i,'dispatch',contract_id='missing')
                rejects.append(rejected(w,lambda:w.execute(actor,bad,1)))
            if with_faults and i==10:
                original=cycle.publish
                def fail(*a,**kw):
                    original(*a,**kw);raise Rejected('injected after cycle and cargo settlement')
                with patch.object(cycle,'publish',side_effect=fail):rejects.append(rejected(w,lambda:w.execute(actor,p,1)))
            receipt=w.execute(actor,p,1);after=w.snapshot();record=check(before,after,op,args,receipt)
            prior=raw(w);assert w.execute(actor,p,1)==receipt and raw(w)==prior
            if with_faults:rejects.append(rejected(w,lambda:w.execute(actor,dict(p,expected_version=999),1)))
            rows.append(dict(index=i,op=op,receipt=receipt,state_hash=digest(after),**record))
        assert [x['cargo_g'] for x in rows]==[0]*8+[2,2,0]
        assert [x['population'] for x in rows]==[{'A':3,'B':4}]*2+[{'A':4,'B':3},{'A':5,'B':3},{'A':5,'B':3}]+[{'A':4,'B':3}]*6
        assert rows[-1]['tokens']=={'A':23,'B':17}
        assert sum(x['delta']['A']['irrigation_ng']+x['delta']['B']['irrigation_ng'] for x in rows)>0
        assert sum(x['delta']['A']['consumed_g']+x['delta']['B']['consumed_g'] for x in rows)>0
        w.checkpoint();fp=audit.fingerprints(w);s=w.verify();assert s['trade']['contracts']['e047']['status']=='DELIVERED'
    finally:w.close()
    w=r.World(path)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    dst=path.with_suffix('.recovered.db');assert r.recover_copy(path,dst)==s
    w=r.World(dst)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(rows=rows,final=fp,rejections=rejects,retries=len(rows))

def main():
    with tempfile.TemporaryDirectory() as root:
        a=exercise(root,False);b=exercise(root,True)
        assert a['rows']==b['rows'] and a['final']==b['final']
        print(json.dumps(dict(control=a,fault=b,formal='NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()
