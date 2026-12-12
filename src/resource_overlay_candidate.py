"""Exact-version, read-only local geological evidence; no authority or remap."""
from src.m0 import digest
from src.subsurface_view_candidate import binding, need, integer
from src.mineral_stock_candidate import validate, view


def project(frame, pin, evidence, epin, cells, *, indexed=True):
    need(digest(frame)==pin,'frame digest')
    b=binding(frame)
    need(type(cells) is list and all(type(c) is str and c in frame['cells'] for c in cells),'cell support')
    rows=[]
    if evidence is None:
        need(epin is None,'absent evidence pin')
    else:
        need(digest(evidence)==epin,'evidence digest')
        need(b['identity'].get('schema')==0 and b['identity'].get('profile')=='fixture','historical attachment unsupported')
        need(set(evidence)=={'binding','frame_pin','rows'} and evidence['binding']==b and evidence['frame_pin']==pin,'stale/mixed support')
        seen=set()
        for r in evidence['rows']:
            need(set(r)=={'cell','band_mm','rock','soil','stock','right'},'row schema')
            c=r['cell']; band=r['band_mm']
            need(c in frame['cells'] and c not in seen,'cell identity');seen.add(c)
            need(type(band) is list and len(band)==2 and all(integer(x) for x in band) and band[0]<band[1]<=frame['cells'][c]['natural']['elevation_mm'],'band')
            need(all(r[k] is None or type(r[k]) is str and bool(r[k]) for k in ('rock','soil')),'classification')
            need(r['right'] in ('granted','denied','unknown'),'right label')
            validate(r['stock']);rows.append(r)
    idx={r['cell']:r for r in rows} if indexed else None
    result=[]
    for c in cells:
        r=idx.get(c) if indexed else next((r for r in rows if r['cell']==c),None)
        if r is None:
            result.append(dict(cell=c,band_mm=None,rock=None,soil=None,surveyed_ng=None,availability='unknown',right='unknown'));continue
        amount=view(c,r['stock'])['known_ore_ng']
        # No hidden total/recoverable/depletion inference from actor information.
        result.append(dict(cell=c,band_mm=list(r['band_mm']),rock=r['rock'],soil=r['soil'],surveyed_ng=amount,availability='unknown' if amount is None else 'surveyed_zero' if amount==0 else 'surveyed_positive',right=r['right']))
    return dict(frame_pin=pin,binding=b,rows=result,scope='READ_ONLY_SYNTHETIC_NOT_AUTHORITY')
