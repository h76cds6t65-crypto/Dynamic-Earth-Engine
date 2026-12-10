import json, os, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
from src.m0 import canonical,digest,Rejected
from src.swe_ng_bridge import advance
from src.swe_durable_candidate import World,command
from src.m0_v19 import World as Schema19
from tools.experiment_m0r62_bridge import fixture

ACTOR='coordinator'; DT=10**7

def dump(w):
    return {t:list(w.db.execute('SELECT * FROM '+t+' ORDER BY 1')) for t in ('swe_head','swe_journal','swe_outbox','swe_checkpoint')}

def child(path,dry,v,crash):
    w=World(path,fixture(dry)); w.execute(ACTOR,command(str(v),v,DT),_crash=crash)
    raise AssertionError('crash not reached')

def run_case(root,dry):
    init=fixture(dry); clean=str(root/'clean.db'); interrupted=str(root/'interrupted.db'); expected=init; receipts=[]; ledger=[]
    w=World(clean,init)
    for v in range(4):
        before=expected; expected,p=advance(expected,DT); r=w.execute(ACTOR,command(str(v),v,DT)); assert r['physics']==json.loads(canonical(p)); assert w.snapshot()==expected
        balances=before['water_ng'].copy()
        for move in r['physics']['transfers']:
            balances[move['source']]-=move['amount_ng']; balances[move['destination']]+=move['amount_ng']
        assert balances==expected['water_ng'] and min(balances.values())>=0
        ledger.append(sum(balances.values())-sum(init['water_ng'].values())); receipts.append(r); w.checkpoint()
    baseline=dump(w); w.close()
    w=World(interrupted,init); assert w.execute(ACTOR,command('0',0,DT))==receipts[0]; w.checkpoint(); start=dump(w); w.close()
    exits=[]
    for v,crash,code in ((1,'before',81),(2,'after',82)):
        q=subprocess.run([sys.executable,'-m','tools.experiment_m0r85_durable','child',interrupted,str(int(dry)),str(v),crash],capture_output=True,timeout=20)
        assert q.returncode==code,(q.returncode,q.stderr.decode()); exits.append(code)
        w=World(interrupted,init)
        if crash=='before': assert dump(w)==start
        else: assert w.snapshot()['version']==v+1
        assert w.execute(ACTOR,command(str(v),v,DT))==receipts[v]; w.checkpoint(); w.close()
    w=World(interrupted,init); assert w.execute(ACTOR,command('3',3,DT))==receipts[3]; w.checkpoint(); assert dump(w)==baseline; assert w.verify()==expected
    start=dump(w); rejected=0
    for p in (command('3',3,DT+1),command('stale',0,DT),command('bad',4,10**9)):
        try: w.execute(ACTOR,p)
        except Rejected: rejected+=1
        else: raise AssertionError('invalid accepted')
        assert dump(w)==start
    with patch('src.swe_durable_candidate.calculate',side_effect=AssertionError('duplicate invoked solver')):
        assert w.execute(ACTOR,command('3',3,DT))==receipts[3]
    assert dump(w)==start; w.close()
    corrupt=[]
    import shutil,sqlite3
    for table,sql in [('head',"UPDATE swe_head SET state='{}'"),('journal',"UPDATE swe_journal SET chain='bad' WHERE version=2"),('outbox',"UPDATE swe_outbox SET receipt='{}' WHERE version=2"),('checkpoint',"UPDATE swe_checkpoint SET hash='bad' WHERE version=2")]:
        p=root/(table+'.db'); shutil.copyfile(interrupted,p); db=sqlite3.connect(p); db.execute(sql); db.commit(); db.close()
        try: World(p,init)
        except Rejected: corrupt.append(table)
        else: raise AssertionError('corruption accepted')
    return dict(dry=dry,steps=4,crash_exit_codes=exits,ledger_residuals_ng=ledger,initial_ng=sum(init['water_ng'].values()),final_ng=sum(expected['water_ng'].values()),newly_wet=sum(not init['water_ng'][k] and expected['water_ng'][k]>0 for k in init['water_ng']),rejected=rejected,corrupt_rejected=corrupt,duplicate_solver_calls=0,final_state_hash=digest(expected),durable_rows_hash=digest(baseline),receipts=receipts,final_state=expected)

def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); rows=[]
        for dry in (False,True):
            d=root/str(dry); d.mkdir(); rows.append(run_case(d,dry))
        p=root/'schema19.db'; w=Schema19(p,profile='natural'); before=w.snapshot(); w.close()
        try: World(p,fixture())
        except Rejected: pass
        else: raise AssertionError('schema19 accepted')
        w=Schema19(p,profile='natural'); assert w.verify()==before; w.close()
        return dict(screen='PASS_BOUNDED_ISOLATED_NOT_ACTIVATED',schema19_unchanged=True,cases=rows)

if __name__=='__main__':
    if len(sys.argv)>1: child(sys.argv[2],bool(int(sys.argv[3])),int(sys.argv[4]),sys.argv[5])
    else: print(canonical(experiment()))
