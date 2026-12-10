"""Read-only diagnostic for committed schema19 receipts; not an authority or migration."""
from src import m0_v19 as v, road_natural as n
from src.m0 import digest, Rejected

def need(ok, why):
    if not ok: raise Rejected(why)

COUNTERS=('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng','irrigation_out_ng')

def map_snapshot(s):
    v.invariant(s)
    x=s['natural']; f=x['config']; rows,cols=f['rows'],f['cols']; cells=tuple(f'r{r}c{c}' for r in range(rows) for c in range(cols))
    need(set(cells)==set(x['water_ng']),'cell support')
    # Compare geometry and ownership without manufacturing missing dynamic variables.
    return dict(identity=v.identity(s['profile']),version=s['version'],tick=s['tick'],generation=s['generation'],state_hash=digest(s),config_hash=x['config_hash'],rows=rows,cols=cols,side_mm=f['side_mm'],cells=list(cells),sea=list(x['sea']),water_ng=sum(x['water_ng'].values()),solid_ng=sum(x['bed_solid_ng'].values())+sum(x['suspended_ng'].values()),density_kg_m3=f['water_density_kg_m3'],candidate_status='BLOCKED_INCOMPATIBLE',missing=['nonperiodic_boundary_and_fixed_ocean_head','rain_forcing','sediment_and_bed_coupling','paved_face_and_irrigation_coupling','registered_two_component_discharge','signed_face_debt_and_topology','world_generation_and_command_identity'],grid_exceeds_candidate=not(3<=rows<=8 and 3<=cols<=8))

def audit(prior,after,receipt):
    p,a=map_snapshot(prior),map_snapshot(after); x,y=prior['natural'],after['natural']
    need(p['identity']==a['identity'] and a['version']==p['version']+1 and p['config_hash']==a['config_hash'],'identity/version/config')
    need(all(receipt.get(k)==val for k,val in a['identity'].items()) and receipt.get('state_hash')==a['state_hash'] and receipt.get('version')==a['version'] and receipt.get('tick')==a['tick'],'receipt binding')
    observed={k:y[k]-x[k] for k in COUNTERS}; computed=dict.fromkeys(COUNTERS,0); cursor=p['tick']; stock=dict(x['water_ng']); sea=set(x['sea']); per_cell=True; substeps=0; faces=0
    def coast(c):
        nonlocal per_cell,sea
        for k in ('sea_in_ng','sea_out_ng','sediment_out_ng'):
            q=c[k];need(type(q) is int and q>=0,'coast counter');computed[k]+=q
        i,d=set(c['inundated']),set(c['disconnected']);need(len(i)==len(c['inundated']) and len(d)==len(c['disconnected']) and i<=set(stock) and not(i&sea) and d<=sea and not(i&d),'coast membership');sea=(sea-d)|i
        if i or d or c['sea_in_ng'] or c['sea_out_ng']:per_cell=False
    for e in receipt['effects']:
        mod=e.get('module')
        if mod=='CLM:prescribed-boundary-v1':
            need(e['tick']==cursor,'coast clock');coast(e)
            # Standalone coast command: no intervening bed or rain change. Exact
            # target volume from mm depth * mm² area * density (ng/mm³).
            need(len(receipt['effects'])==1 and x['elevation_mm']==y['elevation_mm'] and x['bed_solid_ng']==y['bed_solid_ng'] and e['level_mm']==y['sea_level_mm'],'standalone coast context')
            mass_per_mm=x['config']['area_mm2']*x['config']['water_density_kg_m3']*1000;ins=outs=sed=0;sus=dict(x['suspended_ng'])
            for k in sea:
                target=(e['level_mm']-x['elevation_mm'][k])*mass_per_mm;need(target>=0,'coast depth')
                diff=target-stock[k];ins+=max(0,diff);outs+=max(0,-diff);stock[k]=target;sed+=sus[k];sus[k]=0
            need((ins,outs,sed)==(e['sea_in_ng'],e['sea_out_ng'],e['sediment_out_ng']) and sus==y['suspended_ng'],'coast independent stock/flux');per_cell=True
        elif mod=='M1e-rate-adaptive-v1':
            need(e['start']==cursor,'step start')
            for pair in e['accepted']:
                need(pair['start']==cursor and len(pair['substeps'])==2,'pair clock')
                for t in pair['substeps']:
                    need(t['start']==cursor and t['end']>cursor,'substep clock');dt=t['end']-cursor;cursor=t['end'];substeps+=1
                    rain,rem=divmod(x['config']['rain_rate_ng_m2_s']*dt*x['config']['area_mm2'],10**15)
                    land=set(stock)-sea;need(t['rain_ng']==rain*len(land) and t['rain_rounding_numerator']*10**9==rem*len(land),'rain accounting')
                    computed['rain_in_ng']+=t['rain_ng'];computed['sediment_out_ng']+=t['sediment_out_ng']
                    if per_cell:
                        for k in land:stock[k]+=rain
                    seen=set()
                    for m in t['transfers']:
                        u,w,q=m['source'],m['destination'],m['amount_ng'];edge=tuple(sorted((u,w)))
                        need(u in stock and w in stock and u!=w and edge not in seen and type(q) is int and q>0,'face receipt');seen.add(edge);faces+=1
                        r1,c1=map(int,u[1:].split('c'));r2,c2=map(int,w[1:].split('c'));need(abs(r1-r2)+abs(c1-c2)==1,'nonperiodic face')
                        need(not(u in sea and w in sea),'sea-sea transfer');mode='sea-in' if u in sea else 'sea-out' if w in sea else 'internal';need(m['mode']==mode,'boundary mode')
                        if mode=='sea-in':computed['sea_in_ng']+=q
                        if mode=='sea-out':computed['sea_out_ng']+=q
                        if per_cell:
                            if u not in sea:stock[u]-=q
                            if w not in sea:stock[w]+=q
                    if per_cell:need(all(q>=0 for q in stock.values()),'negative stock')
                    coast(t['coast_reconciliation'])
                need(pair['end']==cursor,'pair end')
            need(e['end']==cursor,'step end')
        else: raise Rejected('unsupported effect; no inferred coupling')
    need(cursor==a['tick'] and sea==set(y['sea']),'final clock/mask')
    need(observed==computed,'receipt counter mismatch')
    water=a['water_ng']-p['water_ng']-computed['rain_in_ng']-computed['sea_in_ng']+computed['sea_out_ng']+computed['irrigation_out_ng'];solid=a['solid_ng']-p['solid_ng']+computed['sediment_out_ng']
    need(water==solid==0,'global conservation')
    if per_cell:need(stock==y['water_ng'],'per-cell balance')
    return dict(prior=p,after=a,receipt_hash=digest(receipt),counters=computed,water_residual_ng=water,solid_residual_ng=solid,per_cell='EXACT' if per_cell else 'NOT_SUPPORTED_COAST_ALLOCATION',substeps=substeps,faces=faces)
