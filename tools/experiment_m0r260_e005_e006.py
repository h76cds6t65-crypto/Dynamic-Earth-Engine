"""Observe original coupled experiment without modifying its operators."""
from unittest.mock import patch
from src import coastal_refinement as c, spatial as s
from tools.experiment_coastal_refinement import abrupt
from tools.experiment_coastal import abrupt as old
import json
EXPECTED=(65.736230969114,107.766397529105,127.874548313755)

def trace(f,divisor=4,*,retain=False,indexed=False):
    transport=c.transport; reconcile=s.reconcile
    totals=dict(eroded=0,deposited=0,transport_export=0,reconcile_export=0,final_suspension=0,cell_checks=0,steps=0)
    rows=[]; active=False
    def wrap(*args,**kwargs):
        nonlocal active
        bed,susp,before,after,moves,sea=args
        b,u,r=transport(*args,**kwargs)
        er,dep=r['eroded_ng'],r['deposited_ng']; outgoing=dict.fromkeys(bed,0); incoming=dict.fromkeys(bed,0)
        edge_index={(m['source'],m['destination']) for m in moves} if indexed else None
        for t in r['sediment_transfers']:
            a,z,q=t['source'],t['destination'],t['amount_ng'];assert q>0 and a not in sea
            assert ((a,z) in edge_index if indexed else any(m['source']==a and m['destination']==z for m in moves))
            outgoing[a]+=q
            if z not in sea: incoming[z]+=q
        for k in bed:
            assert er[k]>=0 and dep[k]>=0 and b[k]==bed[k]-er[k]+dep[k]
            assert u[k]==susp[k]+er[k]-outgoing[k]+incoming[k]-dep[k]
        row=dict(eroded=sum(er.values()),deposited=sum(dep.values()),transport_export=r['sediment_out_ng'],cell_checks=len(bed),steps=1)
        for k,v in row.items():totals[k]+=v
        if retain:rows.append(row)
        active=True
        return b,u,r
    def rec(x,*args,**kwargs):
        before=x['sediment_out_ng'];result=reconcile(x,*args,**kwargs)
        if active:
            totals['reconcile_export']+=x['sediment_out_ng']-before
            totals['final_suspension']=sum(x['suspended_ng'].values())
        return result
    with patch.object(c,'transport',wrap),patch.object(s,'reconcile',rec): result=abrupt(f,divisor=divisor)
    export=totals['transport_export']+totals['reconcile_export']
    assert totals['eroded']-totals['deposited']-totals['final_suspension']==export
    assert abs(export/10**12-result['sediment_out_kg'])<1e-12
    assert result['water_residual_ng']==result['solid_residual_ng']==0
    if retain:
        for k in rows[0]:assert sum(r[k] for r in rows)==totals[k]
    result.pop('seconds');return dict(result=result,budget=totals)

def closed_slope():
    cells,_,faces,_,mass,cap=c.cached_geometry(1,3,1000)
    e=dict(zip(cells,(2000,1000,0)));base=e.copy();solid=mass*8//5
    bed=dict.fromkeys(cells,500*solid);initial_bed=bed.copy();u=dict.fromkeys(cells,0);w=dict(zip(cells,(2000*mass,0,0)))
    initial_water=sum(w.values());initial_solid=sum(bed.values());rows=[]
    for i in range(4):
        after,ins,outs,moves,_=c.relax(e,w,(),cap//4,1,3,1000)
        b,v,r=c.transport(bed,u,w,after,moves,(),side_mm=1000,dt_ns=cap//4,faces=faces)
        assert ins==outs==r['sediment_out_ng']==0
        assert sum(after.values())==initial_water and sum(b.values())+sum(v.values())==initial_solid
        assert all(z>=0 for d in (after,b,v) for z in d.values())
        if i==0:
            assert moves and all(e[m['source']]>e[m['destination']] for m in moves)
            assert r['eroded_ng'][cells[0]]>0 and r['deposited_ng'][cells[1]]>0
        rows.append(dict(moves=moves,erosion=r['eroded_ng'],deposition=r['deposited_ng'],water=after,suspension=v,bed=b))
        w,u,bed=after,v,b;e={k:base[k]-500+bed[k]//solid for k in cells}
    return dict(rows=rows,net_bed_change_ng={k:bed[k]-initial_bed[k] for k in cells},water_residual_ng=sum(w.values())-initial_water,solid_residual_ng=sum(bed.values())+sum(u.values())-initial_solid)

def main():
    legacy=[old(f,True) for f in (1,2,4)]
    runs=[trace(f) for f in (1,2,4)]
    for expected,a,b in zip(EXPECTED,legacy,runs):
        assert a['sediment_out_kg']==b['result']['sediment_out_kg']==expected
        for k in ('water_out_kg','gross_erosion_kg','water_residual_ng','solid_residual_ng'):assert a[k]==b['result'][k]
    half=[trace(f,8) for f in (2,4)]
    coarse,fine=runs[1:]; keys=('eroded','deposited','final_suspension','transport_export','reconcile_export')
    delta={k:fine['budget'][k]-coarse['budget'][k] for k in keys}
    assert delta['eroded']-delta['deposited']-delta['final_suspension']==delta['transport_export']+delta['reconcile_export']
    rel=abs(EXPECTED[2]-EXPECTED[1])/EXPECTED[2]
    print(json.dumps(dict(legacy=legacy,runs=runs,half=half,delta_ng=delta,original_relative_error=rel,original_pass=rel<=.1,closed_slope=closed_slope()),indent=2,sort_keys=True))
if __name__=='__main__':main()
