"""Resume interrupted candidate run after exact transport comparison and full replay."""
import json, sys, time
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_transport import Transport


def run(factor, root, seconds):
    root=Path(root); file=root/f'f{factor}.json'; prev=json.loads(file.read_text()); path=root/f'f{factor}.sqlite'
    assert path.is_file(); start=time.monotonic(); failure=None
    with Transport() as transport:
        w=d.World(path,factor)
        try:
            stats=dict(steps=0,faces=0,solid_rows=0,nonzero=0,gross={k:0 for k in ('E','D','B','T','dry')},max_projection_ng=0,max_momentum_residual=0,retries=0)
            def record(r):
                for v in r['effects']:
                    if 'start' not in v:continue
                    q=v['receipt'];stats['steps']+=1;stats['faces']+=len(q['water']);stats['solid_rows']+=len(q['solid']);stats['retries']+=len(v['rejected_ns']);stats['max_projection_ng']=max(stats['max_projection_ng'],q['max_projection_ng']);stats['max_momentum_residual']=max(stats['max_momentum_residual'],*q['external_momentum_residual'])
                    for row in q['solid']:
                        stats['gross'][row['kind']]+=row['amount_ng'];stats['nonzero']+=bool(row['amount_ng'])
            for (r,) in w.db.execute('SELECT receipt FROM journal21 ORDER BY version'):record(json.loads(r))
            def summary():
                s=w.snapshot();x=s['coast'];ww,mm=d.b.totals(x['cells']);return dict(factor=factor,tick=s['tick'],version=s['version'],state_hash=digest(s),chain=w.row()[1],journal=w.db.execute('SELECT COUNT(*) FROM journal21').fetchone()[0],outbox=w.db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0],water_residual_ng=ww-x['initial'][0]-x['rain']-x['sea_in']+x['sea_out'],solid_residual_ng=mm+x['solid_out']-x['initial'][1],solid_out_ng=x['solid_out'],sea_in_ng=x['sea_in'],sea_out_ng=x['sea_out'],rain_ng=x['rain'],stats=json.loads(json.dumps(stats)))
            opening=summary();assert all(prev[k]==v for k,v in opening.items()),'previous summary differs from replayed durable database'
            print('RESUME',factor,opening['tick'],transport.calls,flush=True)
            def save(status):
                a=dict(status=status,**summary(),failure=failure,resumed_from_ns=opening['tick'],opening_replay_exact=True);temp=root/f'f{factor}.tmp';temp.write_text(json.dumps(a,sort_keys=True,indent=2)+'\n');temp.replace(file);return a
            while w.snapshot()['tick']<1_000_000_000:
                if time.monotonic()-start>=seconds:return save('TIME_BUDGET_INCOMPLETE')
                s=w.snapshot();end=min(s['tick']+10_000_000,1_000_000_000);before=summary()
                try:r=w.execute('coordinator',d.command(factor,f'step-{end}',s['version'],'step',to=end),1)
                except Exception as e:
                    after=summary();failure=dict(type=type(e).__name__,message=str(e),target_ns=end,atomic_unchanged=before==after);return save('REJECTED_INCOMPLETE')
                record(r);save('RUNNING');print(factor,end,stats['steps'],flush=True)
            return save('COMPLETE')
        finally:w.close()

if __name__=='__main__':print(json.dumps(run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3])),sort_keys=True))
