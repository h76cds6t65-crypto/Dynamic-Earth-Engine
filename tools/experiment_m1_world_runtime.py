"""Real command-line world loop, automatic AMR, bounded resume and recovery."""
import json,subprocess,sys,tempfile
from pathlib import Path
from src.m1_world_runtime import manifest,open_world,run,cursor,recover_head,next_kind
from src.r02_epoch_ledger import token,pin
from src.r02_epoch_morph import state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_epoch_morph import DT,reject
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_carbon_carriers import tags


def science():
    pair,m,x,b,p,d=next(iter(compatible()))
    phys=state_for(pair,0,0,x,b,p,d)
    closed=carbon_initial(amr_initial(phys,config(pair,m)),tags(x,b,p),mode='amr')
    plan=manifest(1,closed,DT,2*DT)
    counts=dict(cli_runs=0,advance=0,remap=0,bounded_stops=0,explicit_recoveries=0,guards=0)
    with tempfile.TemporaryDirectory() as tmp,pools() as workers:
        root=Path(tmp);pfile=root/'plan.json';pfile.write_text(json.dumps(plan))
        db=root/'world.sqlite';ack=root/'ack.json'
        def cli(action,*args):
            result=subprocess.run([sys.executable,'-m','tools.m1_world',action,'--manifest',str(pfile),'--db',str(db),*args],
                                  capture_output=True,text=True,timeout=90,check=True)
            counts['cli_runs']+=1
            return json.loads(result.stdout)
        start=cli('init');ack.write_text(json.dumps(start))
        first=cli('run','--resume',str(ack),'--max-events','1')
        assert first['status']=='EVENT_BUDGET' and first['events']=={'advance':1,'remap':0}
        counts['bounded_stops']+=1
        # Simulate an acknowledged cursor lost after a committed advance.
        second=cli('run','--resume',str(ack),'--recover','--max-events','1')
        assert second['status']=='EVENT_BUDGET' and second['events']=={'advance':0,'remap':1}
        assert second['tick_ns']==DT and second['epoch']==1
        counts['explicit_recoveries']+=1;counts['bounded_stops']+=1
        ack.write_text(json.dumps(second))
        final=cli('run','--resume',str(ack),'--max-events','8')
        assert final['status']=='COMPLETE' and final['events']=={'advance':1,'remap':1}
        assert final['tick_ns']==2*DT and final['epoch']==2
        for result in (first,second,final):
            for k in ('advance','remap'):counts[k]+=result['events'][k]
        ack.write_text(json.dumps(final))
        again=cli('run','--resume',str(ack),'--max-events','1')
        assert again['cursor']==final['cursor'] and again['events']=={'advance':0,'remap':0}
        l=open_world(db,plan)
        try:
            before=db.read_bytes()
            counts['guards']+=reject(lambda:run(l,plan,start['cursor'],workers,max_events=1))
            bad=dict(final['cursor'],manifest_pin='0'*64)
            counts['guards']+=reject(lambda:run(l,plan,bad,workers,max_events=1))
            forged=dict(start['cursor'],head=[0,0,0,'0'*64])
            counts['guards']+=reject(lambda:run(l,plan,forged,workers,max_events=1,recover=True))
            assert db.read_bytes()==before
        finally:l.close()
        direct=open_world(root/'direct.sqlite',plan)
        try:
            expected=run(direct,plan,cursor(plan,token(direct.genesis())),workers,max_events=8)
            assert expected['status']=='COMPLETE' and expected['cursor']==final['cursor']
            assert expected['inventory']==final['inventory']
        finally:direct.close()
        # Real native ledger admits a skipped scheduled AMR; world must not.
        bad_db=root/'skipped.sqlite'
        bad_world=open_world(bad_db,plan)
        try:
            g=token(bad_world.genesis())
            first_bad=run(bad_world,plan,cursor(plan,g),workers,max_events=1)
            h=tuple(first_bad['cursor']['head'])
            old=bad_world.verify(h)
            assert next_kind(plan,old)=='remap'
            skipped=bad_world.commit(h,'advance',dict(opening=pin(old['state']),dt_ns=DT))
            before=bad_db.read_bytes()
            # Reject both adopting a suffix and acknowledging an invalid prefix.
            counts['guards']+=reject(lambda:recover_head(bad_world,plan,cursor(plan,g),recover=True))
            counts['guards']+=reject(lambda:recover_head(bad_world,plan,cursor(plan,skipped)))
            counts['guards']+=reject(lambda:recover_head(bad_world,plan,cursor(plan,skipped),recover=True))
            assert bad_db.read_bytes()==before
        finally:bad_world.close()
        assert final['cursor']['head'][-1]=='d7931a3731bbb3e47b1ebf17836ab1581516647ba8db59d6f607c13af844ae25'
    return dict(counts=counts,head=final['cursor']['head'],scope='bounded executable disjoint-domain world loop; no spatial exchange')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
