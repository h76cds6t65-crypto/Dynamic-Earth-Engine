"""Bounded evolution and interval receipt diagnostic; no new physics."""
import json,tempfile,platform,time,statistics
from pathlib import Path
from src import m0_v19 as runtime, interval_flux_map as f, micro_world_map as m, core_recovery_audit as audit
from src.m0 import digest,canonical


def run(root, reopen):
    path=Path(root)/'world.db'; w=runtime.World(path,profile='natural'); ident=w.identity
    base=w.verify(); prior=base; raw=[]; observations=[]; views=[]; checkpoints=[]
    ops=[('sea_level',{'level_mm':2500})]+[('step',{'to':i*250000000}) for i in range(1,5)]+[('sea_level',{'level_mm':0})]+[('step',{'to':i*250000000}) for i in range(5,13)]
    try:
        for i,(op,args) in enumerate(ops):
            cmd=runtime.command(f'flux-{i}',prior['version'],op,profile='natural',**args); r=w.execute('coordinator',cmd,prior['generation']);assert w.execute('coordinator',cmd,prior['generation'])==r
            s=w.snapshot();assert digest(s)==r['state_hash']; raw.append(dict(command=cmd,receipt=r,snapshot=s))
            v=m.project(s,ident,digest(s),baseline=base,baseline_hash=digest(base)); assert v['ledger']['water_residual_ng']==v['ledger']['solid_residual_ng']=='0'
            obs=dict(version=s['version'],tick_ns=s['tick'],ocean_cells=sum(c['ocean'] for c in v['cells']),changed_cells=sum(c['elevation_delta_mm']!=0 for c in v['cells']),sediment_out_ng=v['ledger']['sediment_out_ng'],state_hash=digest(s),map_hash=digest(v),water_residual_ng=0,solid_residual_ng=0)
            if op=='step':
                # Verify actual persisted receipt equals accepted coordinator output.
                rr=w.db.execute('SELECT receipt FROM journal19 WHERE version=?',(s['version'],)).fetchone()[0]; assert rr==canonical(r)
                p=f.project(prior,s,r,ident,before_hash=digest(prior),after_hash=digest(s),receipt_hash=digest(r));views.append(p)
                # independent signed totals over original accepted receipt rows
                total=sum(mv['amount_ng'] for b in r['effects'][0]['accepted'] for st in b['substeps'] for mv in st['transfers'])
                assert total==sum(int(x['ab_ng'])+int(x['ba_ng']) for x in p['faces'])
                obs.update(face_count=len(p['faces']),gross_transfer_ng=str(total),accepted_substeps=p['accepted_substeps'],flux_hash=digest(p))
            observations.append(obs);prior=s
            if s['tick']==1500000000 or i==len(ops)-1:
                checkpoints.append(w.checkpoint()); fp=audit.fingerprints(w)
                if reopen and s['tick']==1500000000:
                    w.close();w=runtime.World(path,profile='natural');assert audit.fingerprints(w)==fp
        fp=audit.fingerprints(w); last=f.render(views[-1]); assert last==f.render(views[-1]); assert audit.fingerprints(w)==fp
        return dict(observations=observations,views=views,checkpoints=checkpoints,fingerprints=fp,raw=raw,base=base,final_svg=m.render(v),flux_svg=last)
    finally:w.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
        x=run(a,False); y=run(b,True)
    assert x==y
    out=Path('evidence'); (out/'M0R30-final.svg').write_text(x['final_svg']);(out/'M0R30-flux.svg').write_text(x['flux_svg'])
    (out/'M0R30-source.json').write_text(json.dumps({k:x[k] for k in ('raw','base','views')},sort_keys=True,separators=(',',':'))+'\n')
    e={k:x[k] for k in ('observations','checkpoints','fingerprints')};e.update(reopen_exact=True,read_only=True,environment=dict(python=platform.python_version(),platform=platform.platform()),flux_svg_hash=digest(x['flux_svg']))
    (out/'M0R30-experiment.json').write_text(json.dumps(e,sort_keys=True,indent=2)+'\n'); print(json.dumps(e,sort_keys=True,indent=2))
