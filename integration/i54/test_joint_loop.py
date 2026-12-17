"""Combined ratio-two evolution/remap ledger regression; no physics changes."""
import copy
import json
import tempfile
from dataclasses import replace
from pathlib import Path
from src.r02_epoch_ledger import Ledger, pin, token
from src.r02_epoch_morph import unpack
from src.r02_integer_subcycle import SubcycleEpoch, genesis
from test_r02_integer_solid_epoch import fixture, request


def totals(s):
    _, _, x, b, p, _ = unpack(s['physical'])
    return (sum(r[0] for r in x)+sum(p), sum(r[3] for r in x)+sum(b),
            sum(map(sum,s['carbon'].values())))


def need(ok, label):
    if not ok: raise AssertionError(label)


def run(compatible):
    pair, original = fixture(compatible)
    s = genesis(original['physical'],original['carbon']); snapshot=copy.deepcopy(s)
    dest=(replace(pair[0],mask=pair[0].mask|{(1,1)}),pair[1])
    model=SubcycleEpoch(); inventory=totals(s); rows=[]; rejected=0
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'candidate.sqlite'; l=Ledger(path,s,model); h=token(l.genesis())
        actions=[('advance',None),('remap',dest),('advance',None),('remap',pair),('advance',None)] if compatible else [('remap',dest),('advance',None),('remap',pair)]
        for kind,target in actions:
            old=l.verify(h)['state']; q=dict(opening=pin(old),dt_ns=500000,ratio=2) if kind=='advance' else request(old,kind,target)
            before=path.read_bytes()
            if not compatible and kind=='remap' and target==pair:
                try: l.commit(h,kind,q)
                except ValueError as e: need('heterogeneous bed/datum merge' in str(e),'expected heterogeneity refusal')
                else: raise AssertionError('heterogeneous bed merge accepted')
                need(path.read_bytes()==before,'failed merge changed database'); rejected+=1; break
            h=l.commit(h,kind,q); body=l.verify(h); new=body['state']; r=body['receipt']
            need(totals(new)==inventory,'water/solid/carbon closure')
            need((new['physical']['epoch'],new['physical']['tick'])==h[1:3],'clock')
            if kind=='remap':
                need(old['physical']['tick']==new['physical']['tick'],'zero-time remap')
                sync=None; paid=0
            else:
                a=r['physical']['sync']; need(a['ratio']==2 and a['microsteps']==2,'ratio')
                sync=dict(mixed=a['nonzero_mixed_steps'],coarse_mid_changes=a['coarse_mid_changes'],max_cfl=a['max_cfl'])
                paid=sum(v for row in r['carbon']['payments'] for _,v in row); need(paid>0,'nonzero carbon')
            rows.append(dict(kind=kind,cells=len(new['carbon']),epoch=h[1],tick_ns=h[2],head=h[3],paid_ng=paid,sync=sync))
            before=path.read_bytes()
            try: l.commit(h,kind,q)
            except ValueError: rejected+=1
            else: raise AssertionError('stale request accepted')
            need(path.read_bytes()==before,'stale changed database')
        need(l.db.execute('pragma integrity_check').fetchone()==('ok',),'integrity'); l.close()
        l=Ledger(path,s,model); need(l.verify(h)==body,'replay'); l.close()
    need(s==snapshot,'genesis mutated')
    if compatible: need([r['cells'] for r in rows]==[15,22,22,15,15] and h[:3]==(5,2,1500000),'closed loop')
    else: need(h[:3]==(2,1,500000),'negative clock')
    return dict(rows=rows,head=h,rejected=rejected,water_residual=0,solid_residual=0,carbon_residual_ng=0,replay='EXACT',carbon_total_ng=inventory[2])

if __name__=='__main__':
    print(json.dumps(dict(compatible=run(True),heterogeneous=run(False),formal='NOT_ADMITTED'),sort_keys=True))
