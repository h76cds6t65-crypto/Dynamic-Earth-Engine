"""GEO07 privileged, read-only schematic civilization geography on GEO01.
No territorial control, jurisdiction, player authorization, or inferred infrastructure.
"""
from fractions import Fraction as F
from copy import deepcopy
from src.m0 import digest
from src.micro_world_map import checked, require
from src.terrain_mesh_candidate import snapshot
from src.terrain_diagnostic import pair
from src import world_projection, road_land, road_logistics


def project(state, identity, expected_hash):
    n=checked(state,identity,expected_hash)
    m=snapshot(state,identity,expected_hash)
    rows,cols,side=m['rows'],m['cols'],m['side_mm']; count=rows*cols
    view=world_projection.project(state)
    by_id={r['id']:r for r in view['cells']}
    vertices=m['vertices']; sea=set(n['sea']); land=state['land']; civil=state['civil']; trade=state['trade']
    def cell(r,c):return f'r{r}c{c}'
    def rc(k):return tuple(map(int,k[1:].split('c')))
    def corners(r,c):
        a=r*(cols+1)+c;return [a,a+cols+1,a+cols+2,a+1]
    def center(k):
        r,c=rc(k);return deepcopy(vertices[(rows+1)*(cols+1)+r*cols+c])
    def mid(a,b):return [pair((F(*map(int,x))+F(*map(int,y)))/2) for x,y in zip(vertices[a],vertices[b])]
    def label(k):return by_id[k]['owner']
    cells={}; boundaries=[]; links=[]
    paved=road_land.paved(land) if land is not None else frozenset()
    for r in range(rows):
        for c in range(cols):
            k=cell(r,c);q=by_id[k];v=corners(r,c)
            cells[k]=dict(registered_owner=q['owner'],registered_use=q['use'],registry_status='REGISTERED' if q['owner'] is not None else 'UNREGISTERED_UNKNOWN',actual_control=None,administration=None,ocean=q['ocean'],area_mm2=q['area_mm2'],mesh_face_ids=list(range(4*(r*cols+c),4*(r*cols+c)+4)),road_built=k in paved)
            for rr,cc,a,b in ((r,c+1,v[3],v[2]),(r+1,c,v[1],v[2])):
                if rr>=rows or cc>=cols:continue
                j=cell(rr,cc)
                if label(k)!=label(j):boundaries.append(dict(cells=[k,j],registered_labels=[label(k),label(j)],edge_vertices=[a,b],geometry=[deepcopy(vertices[a]),deepcopy(vertices[b])],kind='REGISTERED_LABEL_TRANSITION_NOT_SOVEREIGNTY'))
                if k in paved and j in paved:
                    links.append(dict(cells=[k,j],polyline_mm=[center(k),mid(a,b),center(j)],available=k not in sea and j not in sea,geometry_kind='SCHEMATIC_CENTER_TO_SHARED_EDGE_TO_CENTER'))
    villages={} if civil is None else {k:dict(cell=v['plot'],population=v['population'],named_count=len(v['named']),ocean=v['plot'] in sea,anchor_mm=center(v['plot']),geometry_kind='SCHEMATIC_CELL_ANCHOR') for k,v in sorted(civil['villages'].items())}
    projects={} if land is None else {k:dict(cell=v['plot'],kind=v['kind'],status=v['status'],work=v['work'],created=v['created'],finished=v['finished'],ocean=v['plot'] in sea,anchor_mm=center(v['plot'])) for k,v in sorted(land['projects'].items())}
    contracts={} if trade is None else {k:dict(seller=v['seller'],buyer=v['buyer'],status=v['status'],route=v['route'],due=v['due'],holds=v['holds'],position=None) for k,v in sorted(trade['contracts'].items())}
    require(len(cells)==count and sum(q['area_mm2'] for q in cells.values())==view['area_mm2'],'civil area partition')
    require(digest(state)==expected_hash,'authority mutation')
    return dict(format='geo07-civil-geography-v1',display_only=True,privileged_diagnostic=True,source_hash=expected_hash,identity=deepcopy(identity),version=state['version'],tick_ns=str(state['tick']),generation=state['generation'],geometry_hash=digest(m),grid=dict(rows=rows,cols=cols,side_mm=side),cells=cells,registered_use_area_mm2=view['registered_use_area_mm2'],ocean_overlay_area_mm2=view['ocean_overlay_area_mm2'],registered_label_edges=boundaries,villages=villages,projects=projects,road_cells=sorted(paved),road_links=links,corridor_available=None if land is None else road_land.road_access(land,sea),contracts=contracts,unavailable=['actual_control','administrative_jurisdiction','road_width','building_footprints','real_geography','cargo_position'],scope='synthetic schema19 registry; not real history or player authorization')
