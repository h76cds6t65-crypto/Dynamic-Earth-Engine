"""GEO03 offline read-only material projection; colors are not physical properties."""
from dataclasses import asdict
from fractions import Fraction as F
from src.m0 import digest
from src.micro_world_map import project, require
from src.terrain_mesh_candidate import mesh, snapshot, obj
from src.terrain_diagnostic import analyze, pair
from src.land_cover_candidate import World, totals

PALETTE={'unknown':(145,145,145),'forest':(57,112,66),'crop':(199,167,78),'fallow':(151,115,82)}

def _build(z,side,metadata,cover=None,wet=None,use=None,geometry=None):
    info=analyze(z,side); m=mesh(z,side) if geometry is None else geometry
    ids=[c['id'] for c in info['cells']]; area=side**2
    require(set(m['owners'])==set(ids) and len(m['faces'])==4*len(ids),'mesh owner coverage')
    for layer in (cover,wet,use):
        require(layer is None or set(layer)==set(ids),'layer cell mismatch')
    records={}; summed={k:0 for k in PALETTE}
    for k in ids:
        amounts={'unknown':area,'forest':0,'crop':0,'fallow':0} if cover is None else cover[k]
        require(set(amounts)==set(PALETTE) and all(type(v) is int and v>=0 for v in amounts.values()) and sum(amounts.values())==area,'cover partition')
        for name,v in amounts.items():summed[name]+=v
        rgb=[round(sum(F(amounts[name],area)*PALETTE[name][i] for name in PALETTE)) for i in range(3)]
        records[k]={'cover_area_mm2':dict(amounts),'cover_fraction':{name:pair(F(v,area)) for name,v in amounts.items()},'wet_status':None if wet is None else wet[k], 'land_use':None if use is None else use[k],'diagnostic_rgb':rgb}
    require(sum(summed.values())==info['area_mm2'],'cover total')
    return {'format':'geo03-material-v1','display_only':True,'source':metadata,'geometry':m,'geometry_hash':digest(m),'cells':records,'cover_total_mm2':summed,'wet_status_area_mm2':{status:sum(area for r in records.values() if (r['wet_status'] or 'unknown')==status) for status in ('unknown','dry','wet','ocean')},'scope':'synthetic diagnostic; uniform per-cell cover blend, not spatial parcel or water surface'}

def from_snapshot(state,identity,expected_hash):
    v=project(state,identity,expected_hash); g=v['grid']; rows={r['id']:r for r in v['cells']}
    z=[[rows[f'r{r}c{c}']['elevation_mm'] for c in range(g['cols'])] for r in range(g['rows'])]
    m=snapshot(state,identity,expected_hash)
    out=_build(z,g['side_mm'],{'kind':'schema19_snapshot','hash':expected_hash,'version':v['version'],'tick_ns':v['tick_ns'],'synthetic':True},wet={k:'ocean' if r['ocean'] else 'wet' if int(r['water_ng'])>0 else 'dry' for k,r in rows.items()},use={k:r['use'] for k,r in rows.items()},geometry=m)
    require(digest(state)==expected_hash,'source mutation');return out

def from_relief(z,side,expected_hash,*,world=None,world_hash=None):
    require(digest(z)==expected_hash,'relief hash'); cover=None
    if world is not None:
        require(type(world) is World and digest(asdict(world))==world_hash,'cover hash')
        require(all(c.area_m2*10**6==side**2 for c in world.cells),'cover grid area')
        cover={c.id:{'unknown':0,'forest':c.forest_m2*10**6,'crop':c.crop_m2*10**6,'fallow':c.fallow_m2*10**6} for c in world.cells}
    else:require(world_hash is None,'cover absent')
    out=_build(z,side,{'kind':'explicit_synthetic_fixture','hash':expected_hash,'cover_hash':world_hash,'cover_version':None if world is None else world.version,'synthetic':True},cover=cover)
    if world is not None:
        require(all(out['cover_total_mm2'][k]==totals(world)[k+'_m2']*10**6 for k in ('forest','crop','fallow')),'ledger mismatch')
        require(digest(asdict(world))==world_hash,'cover mutation')
    require(digest(z)==expected_hash,'relief mutation');return out

def export(view):
    """OBJ topology identical to GEO01; MTL only changes diffuse display color."""
    m=view['geometry']; require(digest(m)==view['geometry_hash'],'geometry hash')
    names={k:'cover_'+''.join(f'{v:02x}' for v in r['diagnostic_rgb']) for k,r in view['cells'].items()}
    colors={names[k]:tuple(r['diagnostic_rgb']) for k,r in view['cells'].items()}
    lines=['mtllib terrain.mtl']; last=None
    for line in obj(m).splitlines():
        lines.append(line)
        if line.startswith('g '):
            name=names[line[2:]]
            if name!=last:lines.append('usemtl '+name);last=name
    mtl=['# Diagnostic diffuse colors, not calibrated PBR']
    for name,rgb in sorted(colors.items()):mtl.extend(['newmtl '+name,'Kd '+' '.join(f'{x/255:.9f}' for x in rgb),'illum 1'])
    return '\n'.join(lines)+'\n','\n'.join(mtl)+'\n'
