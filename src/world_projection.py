"""Privileged read-only local projection. No gameplay authorization or new stocks."""
from src.natural import need
from src.m0 import digest
USES=('unregistered','vacant','farm','house','road')

def _row(n,parcels,cell,kind,sea):
    owner,use,_=parcels.get(cell,(None,'unregistered',0))
    if kind is not None: use=kind
    return dict(id=cell,owner=owner,use=use,ocean=cell in sea,
                elevation_mm=n['elevation_mm'][cell],water_ng=n['water_ng'][cell],
                area_mm2=n['config']['area_mm2'])

def _view(s,rows):
    cover={k:0 for k in USES};wet={k:0 for k in USES}
    for r in rows:
        cover[r['use']]+=r['area_mm2']
        if r['ocean']:wet[r['use']]+=r['area_mm2']
    total=s['natural']['config']['rows']*s['natural']['config']['cols']*s['natural']['config']['area_mm2']
    need(sum(cover.values())==total and all(0<=wet[k]<=cover[k] for k in USES),'area partition')
    return dict(profile=s['profile'],tick=s['tick'],version=s['version'],cells=rows,
                area_mm2=total,registered_use_area_mm2=cover,ocean_overlay_area_mm2=wet,
                dry_area_mm2=total-sum(wet.values()))

def project(s):
    """Index completed projects once; active projects retain pre-build land use."""
    n=s['natural'];l=s['land'] or {'parcels':{},'projects':{}};sea=set(n['sea'])
    complete={r['plot']:r['kind'] for r in l['projects'].values() if r['status']=='COMPLETE'}
    return _view(s,[_row(n,l['parcels'],cell,complete.get(cell),sea) for cell in sorted(n['elevation_mm'])])

def reference(s):
    n=s['natural'];l=s['land'] or {'parcels':{},'projects':{}};sea=set(n['sea'])
    return _view(s,[_row(n,l['parcels'],cell,next((r['kind'] for r in l['projects'].values() if r['status']=='COMPLETE' and r['plot']==cell),None),sea) for cell in sorted(n['elevation_mm'])])
