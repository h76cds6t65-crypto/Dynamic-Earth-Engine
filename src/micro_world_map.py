"""Bounded privileged schema19 diagnostic projection; no runtime writes or player auth."""
from collections import defaultdict
from html import escape
from fractions import Fraction
from src import m0_v19 as runtime, world_projection
from src.m0 import digest, Rejected


def require(ok, message):
    if not ok:
        raise Rejected(message)


def checked(state, identity, expected_hash):
    require(type(state) is dict and state.get('profile') in ('natural', 'civil'), 'profile')
    require(identity == runtime.identity(state['profile']) and type(identity.get('schema')) is int, 'schema19 identity')
    require(digest(state) == expected_hash, 'snapshot hash mismatch')
    require(set(state) == {'profile','tick','version','generation','stock','pending','boundary','civil','trade','land','permissions','delegations','natural'}, 'snapshot fields')
    require(all(type(state[k]) is int and state[k] >= 0 for k in ('tick','version','generation')), 'snapshot clock/version')
    runtime.invariant(state)
    return state['natural']


def project(state, identity, expected_hash, *, baseline=None, baseline_hash=None):
    n = checked(state, identity, expected_hash)
    f = n['config']; base = None
    if baseline is not None:
        base = checked(baseline, identity, baseline_hash)
        require(base['config_hash'] == n['config_hash'] and baseline['tick'] <= state['tick'] and baseline['version'] <= state['version'], 'comparison window/grid')
    else:
        require(baseline_hash is None, 'comparison hash without snapshot')
    p = world_projection.project(state)
    denom = f['area_mm2'] * f['water_density_kg_m3'] * 1000
    rows = []
    for q in p['cells']:
        k = q['id']; w = q['water_ng']; sus = n['suspended_ng'][k]
        rows.append(dict(id=k, elevation_mm=q['elevation_mm'], ocean=q['ocean'], use=q['use'],
                         water_ng=str(w), bed_solid_ng=str(n['bed_solid_ng'][k]), suspended_ng=str(sus),
                         depth_mm=[str(w),str(denom)], concentration_kg_m3=[str(sus*f['water_density_kg_m3']),str(w)] if w else None,
                         elevation_delta_mm=q['elevation_mm']-base['elevation_mm'][k] if base is not None else None))
    water=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng']
    solid=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng']
    return dict(format='schema19-diagnostic-map-v1', identity=dict(identity), source_hash=expected_hash,
                comparison_hash=baseline_hash, comparison_tick_ns=str(baseline['tick']) if baseline is not None else None,
                tick_ns=str(state['tick']), version=state['version'], synthetic=True, frame='local-static',
                grid=dict(rows=f['rows'],cols=f['cols'],side_mm=f['side_mm'],area_mm2=f['area_mm2'],config_hash=n['config_hash']),
                sea_level_mm=n['sea_level_mm'], cells=rows,
                ledger=dict(water_residual_ng=str(water),solid_residual_ng=str(solid), **{k:str(n[k]) for k in ('initial_ng','rain_in_ng','sea_in_ng','sea_out_ng','irrigation_out_ng','initial_solid_ng','sediment_out_ng')}),
                unavailable=['instantaneous_flow','velocity','calibrated_erosion','real_geography'], scope='privileged synthetic diagnostic; M1 convergence FAIL; M2 not admitted')

# Fixed bins shared across snapshots; no auto-rescaling or interpolation.
PALETTE=('#dce5e8','#b5d4ce','#78b1a0','#377e7b','#18536c','#243a55')
LAYERS=(('elevation_mm','Elevation (mm)',(-1,0,1000,3000,5000),('#244d71','#668da8','#c8c9a3','#8db779','#57794c','#785845')),
        ('wet','Ocean / water',(),('#c1b996','#80b9d2','#245b89')),
        ('depth_mm','Water depth (mm)',(0,1,10,100,1000),PALETTE),
        ('concentration_kg_m3','Suspension (kg/m3)',(0,Fraction(1,10),1,10,100),PALETTE),
        ('elevation_delta_mm','Elevation change (mm)',(-10,-1,0,1,10),('#a33b35','#dc8a69','#e4e7e5','#b6dac8','#86b6a2','#307b62')),
        ('bed_solid_ng','Bed solid mass (kg)',(100,150,199,200,201),PALETTE))


def value(row,key):
    if key=='wet':return 2 if row['ocean'] else int(int(row['water_ng'])>0)
    x=row[key]
    if x is None:return None
    if isinstance(x,list):return Fraction(int(x[0]),int(x[1]))
    return Fraction(int(x),10**12) if key=='bed_solid_ng' else x


def color(row,layer):
    key,_,limits,colors=layer; v=value(row,key)
    if v is None:return '#8b9298'
    if key=='wet':return colors[v]
    return colors[sum(v>cut for cut in limits)]


def render(view, *, repeated=None):
    """Optional repeated views only for benchmark; must equal the single view."""
    if repeated is not None:require(len(repeated)==len(LAYERS) and all(v==view for v in repeated),'mixed source views')
    g=view['grid']; cell=20; width=g['cols']*cell; height=g['rows']*cell
    require(g['rows']==g['cols']==10,'bounded renderer grid')
    pieces=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="790" viewBox="0 0 960 790">','<rect width="960" height="790" fill="#f7f9fa"/>','<g font-family="sans-serif" fill="#243447">', '<text x="24" y="34" font-size="23" font-weight="bold">Dynamic Earth Engine | synthetic diagnostic</text>', f'<text x="24" y="58" font-size="13">schema19 / {escape(view["identity"]["profile"])} / tick {view["tick_ns"]} ns / version {view["version"]} / 5 x 5 m, 0.5 m cells</text>',f'<text x="24" y="77" font-size="11">snapshot SHA-256: {view["source_hash"]}</text>',f'<text x="24" y="94" font-size="11">comparison SHA-256: {view["comparison_hash"] or "unavailable"}</text>']
    for i,layer in enumerate(LAYERS):
        key,label,limits,colors=layer; x=24+(i%3)*312;y=123+(i//3)*304
        v=view if repeated is None else repeated[i]; groups=defaultdict(list)
        for row in v['cells']:
            r,c=map(int,row['id'][1:].split('c')); groups[color(row,layer)].append(f'M{x+c*cell} {y+r*cell}h{cell}v{cell}h-{cell}z')
        pieces.append(f'<text x="{x}" y="{y-8}" font-size="15" font-weight="bold">{label}</text>')
        for fill,paths in sorted(groups.items()):pieces.append(f'<path fill="{fill}" d="{"".join(paths)}"/>')
        pieces.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="none" stroke="#536775"/>')
        if key=='wet': labels=['dry land','wet land','ocean']
        else: labels=[f"<={limits[0]}"]+[f"({a},{b}]" for a,b in zip(limits,limits[1:])]+[f">{limits[-1]}"]
        for j,(fill,lab) in enumerate(zip((*colors,'#8b9298'),(*labels,'N/A'))):
            xx=x+(j%3)*96;yy=y+height+12+(j//3)*17
            pieces.append(f'<rect x="{xx}" y="{yy}" width="10" height="10" fill="{fill}"/><text x="{xx+14}" y="{yy+9}" font-size="10">{escape(lab)}</text>')
    pieces.extend([f'<text x="24" y="745" font-size="12">Water residual: {view["ledger"]["water_residual_ng"]} ng | solid residual: {view["ledger"]["solid_residual_ng"]} ng | sea level: {view["sea_level_mm"]} mm</text>','<text x="24" y="765" font-size="12">No instantaneous flow/velocity from snapshots. M1 convergence FAIL; diagnostic only. Not real Earth.</text>','</g></svg>'])
    return '\n'.join(pieces)+'\n'
