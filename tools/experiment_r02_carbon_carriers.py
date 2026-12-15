"""Actual closed morph windows and AMR transitions with passive carbon tags."""
import json,tempfile
from pathlib import Path
from fractions import Fraction as F
from src.r02_epoch_ledger import Ledger,canonical,pin,token
from src.r02_epoch_morph import MorphModel,state_for,unpack,encode
from src.r02_amr_policy import AMRModel,initial as amr_initial
from src.r02_carbon_carriers import CarbonModel,initial,decode,check,advect,exchange,physical,take
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_nonflat_feedback import advance_wetdry
from tools.experiment_r02_epoch_morph import fixtures,refine,request,DT,reject
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config,req as amr_req
from tools.experiment_r02_wetdry_closed import fixtures as dry_fixtures


def tags(x,b,p):
    return tuple((u[0]*F(i%5+1,100),u[3]*F(i%3+1,100),v*F(i%7+1,100),w*F(i%4+1,100)) for i,(u,v,w) in enumerate(zip(x,b,p)))


def science(limit=None):
    counts=dict(morph_cases=0,amr_cases=0,advances=0,refines=0,coarsens=0,reopens=0,stale=0,forgeries=0,reference=0,dissolved_faces=0,suspended_faces=0,erosion=0,deposition=0,release=0,fill=0,dry_settle=0,dry_controls=0,domain_rejects=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp:
        for mode,fs in (('morph',fixtures()),('amr',compatible())):
            for i,(pair,m,x,b,p,d) in enumerate(fs):
                if limit is not None and i>=limit:break
                phys=state_for(pair,0,0,x,b,p,d);base=phys if mode=='morph' else amr_initial(phys,config(pair,m));c=tags(x,b,p);init=initial(base,c,mode=mode);total=sum(map(sum,c))
                path=Path(tmp)/f'{mode}{i}.db';l=Ledger(path,init,CarbonModel());h=token(l.genesis());ref=MorphModel() if mode=='morph' else AMRModel()
                kinds=('advance','remap','advance') if mode=='morph' else ('advance','remap','advance','remap')
                for kind in kinds:
                    old=l.verify(h);s=old['state'];base=s['base'];r=request(base,kind,refine(pair)) if mode=='morph' else amr_req(base,kind)
                    want,rr=ref(base,kind,r);r['opening']=pin(s);h=l.commit(h,kind,r);body=l.verify(h);t=body['state'];counts['reference']+=1
                    assert t['base']==want and canonical(body['receipt']['base'])==canonical(rr) and sum(map(sum,decode(t['carbon'])))==total
                    ps=physical(t['base'],mode);_,_,y,bn,pn,_=unpack(ps);check(decode(t['carbon']),y,bn,pn);assert h[1:3]==(ps['epoch'],ps['tick'])
                    receipt=body['receipt']['carbon']
                    if kind=='advance':
                        counts['advances']+=1
                        for step in receipt['faces']:
                            for _,_,a,z in step:
                                counts['dissolved_faces']+=bool(fraction(a));counts['suspended_faces']+=bool(fraction(z))
                        for row in receipt['local']:
                            for k,v in zip(('erosion','deposition','release','fill','dry_settle'),row[1:]):counts[k]+=bool(fraction(v))
                    else:
                        assert tuple(map(sum,zip(*decode(s['carbon']))))==tuple(map(sum,zip(*decode(t['carbon']))))
                        counts['coarsens' if mode=='amr' and rr['mode']=='coarsen' else 'refines']+=1
                    before=path.read_bytes();counts['stale']+=reject(lambda:l.commit(h,kind,r),'stale carbon opening');assert path.read_bytes()==before
                if i==0 and mode=='morph':
                    original=l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()
                    for field in ('state','receipt'):
                        prior=None
                        for seq,_,raw in original:
                            v=json.loads(raw)
                            if seq==1:
                                if field=='state':v['state']['carbon'][0][0]=wire(F(123))
                                else:v['receipt']['carbon']['local'][0][1]=wire(F(123))
                            v['prior']=prior;prior=pin(v);l.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(prior,canonical(v),seq))
                        counts['forgeries']+=reject(lambda:l.verify(h[:-1]+(prior,)),'event replay mismatch')
                        l.db.executemany('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',[(v,r,s) for s,v,r in original]);assert l.verify(h)==body
                l.close();l=Ledger(path,init,CarbonModel(cached=True));assert l.verify(h)==body;l.close();counts['reopens']+=1;counts[mode+'_cases']+=1;heads.append(h[-1])
    # Original actual thin-film fixtures: surface water completely infiltrates and dry sediment settles.
    for _,kind,m,x,b,p,d,_ in dry_fixtures():
        if kind!='film':continue
        c=tags(x,b,p);r=advance_wetdry(m,x,b,p,d,F(1,4000));raw=encode(r);a,flows=advect(c,raw[3],b,p);out,rows=exchange(a,m.keys,b,p,raw)
        assert all(not q[0] and not q[1] for q in out) and sum(map(sum,c))==sum(map(sum,out))
        assert any(v[-1]>0 for v in rows);counts['dry_settle']+=sum(v[-1]>0 for v in rows);counts['dry_controls']+=1
    # Analytical old-stock simultaneous exchange, and carrier domain controls.
    assert take(F(2),F(4),F(1))==F(1,2)
    for c,x,b,p in ((((F(1),F(0),F(0),F(0)),),((F(0),)*4,),(F(1),),(F(1),)),(((F(0),F(2),F(0),F(0)),),((F(1),F(0),F(0),F(1)),),(F(1),),(F(1),)),(((F(0),F(0),F(2),F(0)),),((F(1),F(0),F(0),F(1)),),(F(1),),(F(1),)),(((F(0),F(0),F(0),F(1)),),((F(1),F(0),F(0),F(1)),),(F(1),),(F(0),))):
        counts['domain_rejects']+=reject(lambda:check(c,x,b,p),'carrier capacity')
    assert all(counts[k]>0 for k in ('dissolved_faces','suspended_faces','erosion','deposition','release','fill','dry_settle'))
    return dict(counts=counts,heads=heads,scope='closed passive carbon tags; explicit morph and bounded AMR ledgers, no reactions')

if __name__=='__main__':
    import sys
    print(json.dumps(science(int(sys.argv[1]) if len(sys.argv)>1 else None),sort_keys=True))
