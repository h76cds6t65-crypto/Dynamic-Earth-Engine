"""Opt-in native coastal passive carbon through actual world main loop."""
import json,tempfile
from pathlib import Path
from fractions import Fraction as F
from src.m1_world_runtime import manifest,open_world,run,cursor
from src.r02_epoch_ledger import token
from src.r02_epoch_morph import state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.m1_coast_carbon import validate,advance
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_epoch_morph import DT,reject
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_carbon_carriers import tags


def science():
    pair,m,x,b,p,d=next(iter(compatible()))
    phys=state_for(pair,0,0,x,b,p,d)
    closed=carbon_initial(amr_initial(phys,config(pair,m)),tags(x,b,p),mode='amr')
    plan=manifest(1,closed,DT,2*DT,coast_ratios=wire((F(1,1000),F(1,2000),F(1,3000),F(1,4000))))
    counts=dict(advances=0,remaps=0,positive_transfers=0,positive_exports=0,guards=0,reopens=0)
    with tempfile.TemporaryDirectory() as tmp,pools() as workers:
        path=Path(tmp)/'world.db';l=open_world(path,plan);ack=cursor(plan,token(l.genesis()))
        a=run(l,plan,ack,workers,max_events=1);assert a['status']=='EVENT_BUDGET'
        l.close();l=open_world(path,plan);counts['reopens']+=1
        b=run(l,plan,a['cursor'],workers,max_events=8);assert b['status']=='COMPLETE'
        old=l.genesis()
        for (raw,) in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            event=json.loads(raw);s=event['state'];r=event['receipt']
            validate(s['coast']['coast'],s['coast_carbon'])
            if event['kind']=='advance':
                counts['advances']+=1
                cr=r['coast_carbon'];counts['positive_transfers']+=sum(1 for row in cr['transfers'] if fraction(row[-1])>0)
                counts['positive_exports']+=fraction(cr['exported_ng'])>0
                bad=dict(r['coast'],effects=r['coast']['effects']*2)
                counts['guards']+=reject(lambda:advance(old['state']['coast']['coast'],s['coast']['coast'],bad,old['state']['coast_carbon']),'one native microstep')
            else:
                counts['remaps']+=1;assert s['coast_carbon']==old['state']['coast_carbon']
            old=event
        assert counts['advances']==2 and counts['remaps']==2 and counts['positive_transfers']>0
        assert b['inventory']['coast_carbon_initial_ng']==wire(fraction(b['inventory']['coast_carbon_ng'])+fraction(b['inventory']['coast_carbon_export_ng']))
        l.close()
        # Native physical states must be identical to the unchanged no-carbon path.
        reference=dict(plan);reference.pop('coast_ratios')
        q=open_world(Path(tmp)/'ref.db',reference);z=run(q,reference,cursor(reference,token(q.genesis())),workers,max_events=8)
        original=q.verify(tuple(z['cursor']['head']))['state'];q.close()
        assert old['state']['coast']==original['coast'] and old['state']['closed']==original['closed']
        assert z['cursor']['head'][-1]=='d7931a3731bbb3e47b1ebf17836ab1581516647ba8db59d6f607c13af844ae25'
        return dict(counts=counts,head=b['cursor']['head'],scope='native coastal passive carbon, single-microstep receipt, net pore and bulk bed assumptions')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
