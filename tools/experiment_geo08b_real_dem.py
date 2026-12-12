"""GEO08B bounded real-relief experiment (read-only, deterministic derived outputs).

Inputs are pinned local bytes (not committed): ETOPO1 ice surface as ICGEM SH model (fatiando-data mirror) and
Natural Earth 50m/110m GeoJSON at a fixed commit. See docs/geo08b_real_dem_protocol.md; acquisition log in the archive (evidence/geo08b_raw/sources/acquisition.log).
Run:  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python tools/experiment_geo08b_real_dem.py [--etopo F] [--ne DIR] [--geo08-mask F] [--out DIR]
(defaults: archive layout evidence/geo08b_raw/sources, evidence/m0r77_raw/sources/lsmask_10min_c.bin, evidence/geo08b_raw/output)
Requires NumPy, SciPy (component labelling), Shapely, Pillow. Offline experiment dependencies only.
"""
import argparse, hashlib, json, math, pathlib, platform, zlib
import numpy as np
import scipy, PIL
import shapely
from shapely.geometry import shape
from PIL import Image, ImageDraw
from src import earth_relief_candidate as er
from src import globe_land_candidate as g
from src import globe_hierarchy_candidate as gh

K = 6
SPEC = er.ETOPO1_ICGEM
NE_COMMIT = 'ca96624a56bd078437bca8184e78163e5039ad19'
NE_SHA = {
    'ne_50m_land.geojson': 'e874b27a51d146452be360cafb3cc50c86001074a67d534113e6534682f9826b',
    'ne_50m_coastline.geojson': '271f1c4c1908312bac6b29d158ea1356544beafc129f260005300913aa5ea283',
    'ne_50m_lakes.geojson': 'd350b75978b26fe839b797c2c529b2fb8f47fb3983c03f4964e36d5df9378a52',
    'ne_110m_land.geojson': '9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9',
    'ne_110m_coastline.geojson': '851f581ff5ffb844deed8ae1a9ce22e3c4bb3d74fa342cadb5d8e39b41ae7c3c',
    # Acquired after the protocol, used only for display tint and disagreement attribution (report-only).
    'ne_50m_glaciated_areas.geojson': 'c7a097b4b8e0d360dc82c90ab20c34b78aa5939a5ec8ab157c18945938e9c0a7',
    'ne_50m_antarctic_ice_shelves_polys.geojson': 'fedf866d20e20e37d037fa19968b6d3022fbe5323fd8728527b0f0ddb547e790',
}
NE_VERSION = '5.2.0-pre'
GEO08_MASK_SHA = 'b4905990479daaa9ba10f69b101ebb6ccb9580ab470a7ca836a49acac7727d93'  # tools/experiment_m0r77_globe.py MASK_SHA
CS2010 = dict(reference='Charette & Smith 2010, Oceanography 23(2):112-114, doi:10.5670/oceanog.2010.51',
              dataset='SRTM30_PLUS V5 (30 arc-second), all z<0 counted, no inland mask',
              area_km2=361.841e6, mean_depth_m=3682.22, volume_km3=1.33238e9, one_sigma=dict(area=.0014, depth=.012, volume=.012))
TOL = dict(area=.01, depth=.03, volume=.03)
PROBES = [  # name, lat, lon, lower, upper (None = open), context (not a validation target)
    ('Everest summit', 27.9881, 86.9250, 4000, None, 'summit 8848.86 m (2020 survey); degree-720 model expected far lower'),
    ('Challenger Deep', 11.3733, 142.5917, None, -6000, 'about -10.9 km in recent surveys; smoothed model expected shallower'),
    ('Tibetan Plateau interior', 33.0, 88.0, 4000, 5500, 'high plateau'),
    ('Amazon basin', -3.0, -60.0, 0, 300, 'lowland near Manaus'),
    ('Central Pacific', 0.0, -140.0, -5500, -3000, 'abyssal Pacific'),
    ('South Pole', -90.0, 0.0, 2500, 3200, 'ice surface roughly 2.8 km'),
    ('Greenland Summit', 72.58, -38.46, 2800, 3500, 'ice surface roughly 3.2 km'),
    ('Netherlands', 52.2, 5.3, -50, 100, 'near sea level'),
    ('Sahara', 23.0, 15.0, 200, 1500, 'Saharan plateau'),
    ('North Atlantic', 30.0, -50.0, -6500, -3000, 'deep Atlantic'),
    ('Altiplano', -18.0, -68.0, 3000, 4500, 'Bolivian Altiplano'),
    ('Middle Caspian', 42.0, 50.5, -1100, 0, 'Caspian basin, below sea level'),
]
# Hypsometric display palette (metres -> sRGB). Display convention only; same stops are exported to the viewer.
STOPS = [(-11000, (6, 16, 48)), (-7000, (12, 32, 84)), (-5000, (22, 56, 120)), (-3500, (34, 84, 152)), (-2000, (52, 116, 180)),
         (-500, (86, 156, 208)), (-100, (128, 188, 226)), (0, (168, 214, 238)), (0.001, (72, 132, 82)), (200, (112, 162, 92)),
         (600, (170, 186, 112)), (1200, (204, 182, 126)), (2000, (178, 140, 98)), (3000, (150, 118, 98)), (4000, (138, 118, 104)),
         (5000, (176, 166, 160)), (6000, (232, 232, 232))]
ICE_RGB = (236, 242, 248)
SUN_AZ, SUN_ALT, VE_LAND, VE_SEA = 315.0, 45.0, 25.0, 6.0


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, x):
    p.write_text(json.dumps(x, sort_keys=True, indent=1, allow_nan=False)+'\n', encoding='utf-8')


def palette(z):
    xs = np.array([s[0] for s in STOPS], dtype=np.float64)
    cs = np.array([s[1] for s in STOPS], dtype=np.float64)
    return np.stack([np.interp(z, xs, cs[:, i]) for i in range(3)], axis=-1)


def node_lonlat():
    lon = -180+np.arange(360*K)/K
    lat = 90-np.arange(180*K+1)/K
    return np.meshgrid(lon, lat)


def load_geom(path):
    feats = json.loads(path.read_text(encoding='utf-8'))['features']
    geoms = shapely.make_valid(np.array([shape(f['geometry']) for f in feats], dtype=object))
    u = shapely.union_all(geoms)
    shapely.prepare(u)
    return u, len(feats)


def hillshade(u):
    """Lambert shade on the node grid (rows north->south, periodic columns); display only."""
    lat = np.radians(90-np.arange(u.shape[0])/K)
    dy = er.RADIUS_M*math.radians(1/K)
    dx = dy*np.maximum(np.cos(lat), 0.01)[:, None]
    gx = (np.roll(u, -1, axis=1)-np.roll(u, 1, axis=1))/(2*dx)
    up = np.vstack([u[:1], u[:-1]]); dn = np.vstack([u[1:], u[-1:]])
    gy = (up-dn)/(2*dy)
    ve = np.where(u > 0, VE_LAND, VE_SEA)
    nx, ny = -ve*gx, -ve*gy
    n = np.sqrt(nx*nx+ny*ny+1)
    az, al = math.radians(SUN_AZ), math.radians(SUN_ALT)
    lx, ly, lz = math.cos(al)*math.sin(az), math.cos(al)*math.cos(az), math.sin(al)
    s = np.clip((nx*lx+ny*ly+lz)/n, 0, 1)/lz
    return np.clip(0.62+0.38*s, 0.42, 1.22)


def bilinear(a, lon, lat):
    """Sample a node array (rows north->south incl. poles, 360K periodic columns) at lon/lat (deg)."""
    x = ((lon+180) % 360)*K
    y = np.clip((90-lat)*K, 0, a.shape[0]-1)
    x0 = np.floor(x).astype(np.int64); y0 = np.minimum(np.floor(y).astype(np.int64), a.shape[0]-2)
    fx = (x-x0)[..., None] if a.ndim == 3 else x-x0
    fy = (y-y0)[..., None] if a.ndim == 3 else y-y0
    x0 %= a.shape[1]; x1 = (x0+1) % a.shape[1]
    return (a[y0, x0]*(1-fx)*(1-fy)+a[y0, x1]*fx*(1-fy)+a[y0+1, x0]*(1-fx)*fy+a[y0+1, x1]*fx*fy)


def colorize(u, ice):
    rgb = palette(u)
    rgb = np.where(((ice > 0) & (u > 0))[..., None], 0.25*rgb+0.75*np.array(ICE_RGB), rgb)
    return rgb*hillshade(u)[..., None]


def equirect(node_rgb, width):
    h = width//2
    lon = -180+(np.arange(width)+.5)*360/width
    lat = 90-(np.arange(h)+.5)*180/h
    LON, LAT = np.meshgrid(lon, lat)
    return np.clip(bilinear(node_rgb, LON, LAT), 0, 255).astype(np.uint8)


def coast_lines(path):
    feats = json.loads(path.read_text(encoding='utf-8'))['features']
    lines = []
    for f in feats:
        geo = f['geometry']
        for part in ([geo['coordinates']] if geo['type'] == 'LineString' else geo['coordinates']):
            lines.append(np.array(part, dtype=np.float64))
    return lines


def draw_coast(img, lines, color=(20, 28, 36), scale=2):
    w, h = img.size
    big = img.resize((w*scale, h*scale), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(big)
    for ln in lines:
        x = (ln[:, 0]+180)/360*w*scale; y = (90-ln[:, 1])/180*h*scale
        pts = list(zip(x.tolist(), y.tolist()))
        for a, b in zip(pts, pts[1:]):
            if abs(a[0]-b[0]) < w*scale/2:
                d.line([a, b], fill=color, width=scale)
    return big.resize((w, h), Image.Resampling.LANCZOS)


def ortho(tex, size=520):
    out = Image.new('RGB', (size*3, size+34), (14, 18, 26)); dr = ImageDraw.Draw(out)
    x, y = np.meshgrid(np.linspace(-1.04, 1.04, size), np.linspace(1.04, -1.04, size))
    d = x*x+y*y; valid = d <= 1; zz = np.sqrt(np.maximum(0, 1-d))
    tex_a = np.asarray(tex).astype(np.float64)
    th, tw = tex_a.shape[:2]
    for i, (label, lat0, lon0) in enumerate([('Atlantic / Africa / Europe', 20, 10), ('Asia / Pacific', 25, 110), ('Americas', 5, -80)]):
        p, l = math.radians(lat0), math.radians(lon0)
        lat = np.degrees(np.arcsin(np.clip(y*math.cos(p)+zz*math.sin(p), -1, 1)))
        lon = np.degrees(l+np.arctan2(x, zz*math.cos(p)-y*math.sin(p)))
        cx = (((lon+180) % 360)/360*tw).astype(int) % tw; cy = np.clip(((90-lat)/180*th).astype(int), 0, th-1)
        rgb = tex_a[cy, cx]*(0.55+0.45*zz)[..., None]
        rgb[~valid] = (14, 18, 26)
        out.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (i*size, 0))
        dr.text((i*size+12, size+10), label, fill=(210, 220, 230))
    return out


def write_obj(path, v, f, owners, cell_rgb, header):
    rgb = np.rint(cell_rgb.reshape(-1, 3)).astype(int)
    labels = ['m_%02x%02x%02x' % tuple(c) for c in rgb]
    mtl = path.with_suffix('.mtl')
    with open(mtl, 'w', encoding='ascii', newline='\n') as out:
        for name in sorted(set(labels)):
            c = [int(name[2+2*i:4+2*i], 16) for i in range(3)]
            out.write('newmtl '+name+'\nKd %.9f %.9f %.9f\nillum 1\n\n' % tuple(x/255 for x in c))
    with open(path, 'w', encoding='ascii', newline='\n') as out:
        out.write(header+'mtllib '+mtl.name+'\n')
        for p in v:
            out.write('v %.6f %.6f %.6f\n' % tuple(p))
        old = -1
        for tri, k in zip(f, owners):
            if k != old:
                out.write(f'g cell_{k}\nusemtl {labels[k]}\n'); old = k
            out.write('f %d %d %d\n' % tuple(tri+1))


def read_obj(path):
    pts, faces, groups, owner = [], [], [], None
    for line in path.read_text(encoding='ascii').splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == 'v':
            pts.append([float(x) for x in t[1:]])
        elif t[0] == 'g':
            owner = int(t[1].split('_')[1])
        elif t[0] == 'f':
            faces.append([int(x)-1 for x in t[1:]]); groups.append(owner)
    return np.array(pts), np.array(faces), np.array(groups)


def weighted_percentiles(values, weights, qs):
    order = np.argsort(values, kind='stable')
    v, w = values[order], weights[order]
    c = np.cumsum(w)/w.sum()
    return {str(q): float(v[min(np.searchsorted(c, q/100), len(v)-1)]) for q in qs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--blocked', action='store_true', help='validate GDF records in bounded groups')
    ap.add_argument('--etopo', type=pathlib.Path, default=pathlib.Path('evidence/geo08b_raw/sources/etopo1.gdf.xz'))
    ap.add_argument('--ne', type=pathlib.Path, default=pathlib.Path('evidence/geo08b_raw/sources/natural-earth'))
    ap.add_argument('--geo08-mask', type=pathlib.Path, default=pathlib.Path('evidence/m0r77_raw/sources/lsmask_10min_c.bin'))
    ap.add_argument('--out', type=pathlib.Path, default=pathlib.Path('evidence/geo08b_raw/output'))
    a = ap.parse_args(); out = a.out; out.mkdir(parents=True, exist_ok=True)
    S = {'status': None, 'environment': dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, shapely=shapely.__version__, pillow=PIL.__version__), 'protocol': 'docs/geo08b_real_dem_protocol.md', 'source': er.SOURCE, 'checks': {}}
    C = S['checks']

    # P1-P4 strict decode of pinned bytes
    raw = a.etopo.read_bytes()
    z = er.decode(raw, SPEC, blocked=a.blocked)
    u = er.unique(z)
    C['P1_integrity'] = dict(xz_sha256=SPEC.xz_sha256, gdf_sha256=SPEC.gdf_sha256, gdf_bytes=SPEC.gdf_bytes, xz_bytes=len(raw), passed=True)
    C['P2_header'] = dict(fields=len(SPEC.header), values=int(z.size), min_m=float(z.min()), max_m=float(z.max()), passed=True)
    C['P3_coordinates'] = dict(tolerance_deg=er.COORD_TOL_DEG, order='north->south rows, west->east columns', passed=True)
    C['P4_seam_poles'] = dict(seam_max_abs_m=float(np.max(np.abs(z[:, 0]-z[:, -1]))), north_pole_m=float(z[0, 0]), south_pole_m=float(z[-1, 0]),
                              north_ptp_m=float(np.ptp(z[0])), south_ptp_m=float(np.ptp(z[-1])), passed=True)
    ne_hash = {}
    for name, h in NE_SHA.items():
        got = sha(a.ne/name); ne_hash[name] = got
        if got != h:
            raise ValueError('Natural Earth hash mismatch '+name)
    S['natural_earth'] = dict(commit=NE_COMMIT, version=NE_VERSION, license='public domain', sha256=ne_hash)

    # P5 areas, aggregation, hierarchy
    wrow = er.node_area_rows(K); sphere = 4*math.pi*er.RADIUS_M**2
    node_res = abs(wrow.sum()*360*K/sphere-1)
    gmean = er.global_mean(z, K)
    sub = er.subcells(z, K)
    cells = {s: er.aggregate(z, K, s, sub) for s in (1, 2, 5, 10)}
    p5 = dict(radius_m=er.RADIUS_M, node_area_relative_residual=node_res, global_mean_m=gmean, steps={},
              header_weighted_mean_m_report_only=float(dict(SPEC.header)['weighted_mean'].split()[0]))
    ok5 = node_res <= 1e-12
    for s, c in cells.items():
        ar = abs(c['area_m2'].sum()/sphere-1); mm = float((c['area_m2']*c['mean_m']).sum()/c['area_m2'].sum())
        p5['steps'][str(s)] = dict(cells=int(c['mean_m'].size), area_relative_residual=ar, mean_m=mm, mean_minus_node_mean_m=mm-gmean)
        ok5 &= ar <= 1e-12 and abs(mm-gmean) <= 1e-9
    p5['parent10_from_children2_max_abs_m'] = er.parent_from_children(cells[2], cells[10])
    a2, m2 = cells[2]['area_m2'].ravel(), cells[2]['mean_m'].ravel()
    via_geo09 = np.array([sum(a2[c]*m2[c] for c in gh.children(p))/sum(a2[c] for c in gh.children(p)) for p in range(gh.PR*gh.PC)])
    p5['geo09_children_index_max_abs_m'] = float(np.max(np.abs(via_geo09-cells[10]['mean_m'].ravel())))
    ok5 &= p5['parent10_from_children2_max_abs_m'] <= 1e-9 and p5['geo09_children_index_max_abs_m'] <= 1e-9
    p5['passed'] = bool(ok5); C['P5_areas_aggregation'] = p5

    # P6 GEO08 shell reuse and display-only displaced OBJ
    p6 = dict(exaggeration=10.0, steps={})
    ok6 = True
    for s in (5, 2):
        v, f, o = g.mesh(s); topo = g.audit(v, f, o, s)
        h = er.shell_heights(z, K, s)
        lat_v = np.degrees(np.arcsin(np.clip(v[:, 2]/er.RADIUS_M, -1, 1)))
        lon_v = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
        lon_v[np.abs(np.abs(lat_v)-90) < 1e-9] = 0.0
        indep = np.array([er.sample(z, K, la, lo) for la, lo in zip(lat_v, lon_v)])
        vd = er.displace(v, h, 10.0); outw = er.outward_faces(vd, f)
        rec = dict(geo08_audit=topo, vertices_on_nodes=int(len(h)), independent_vertex_sample_max_abs_m=float(np.max(np.abs(indep-h))),
                   displaced_outward_faces=outw, faces=int(len(f)), displaced_radius_range_m=[float(np.linalg.norm(vd, axis=1).min()), float(np.linalg.norm(vd, axis=1).max())])
        ok6 &= outw == len(f) and rec['independent_vertex_sample_max_abs_m'] == 0.0
        if s == 2:
            hdr = '# GEO08B display-only: GEO08 2deg shell radially displaced by 10x ETOPO1(ICGEM SH-720) node height; not physical terrain\n'
            write_obj(out/'globe_2deg_relief_x10.obj', vd, f, o, palette(cells[2]['mean_m']), hdr)
            pv, pf, pg = read_obj(out/'globe_2deg_relief_x10.obj')
            rec['obj_readback'] = dict(max_vertex_abs_m=float(np.max(np.abs(pv-vd))), faces_exact=bool(np.array_equal(pf, f)), groups_exact=bool(np.array_equal(pg, o)))
            ok6 &= rec['obj_readback']['max_vertex_abs_m'] <= 1e-6 and rec['obj_readback']['faces_exact'] and rec['obj_readback']['groups_exact']
        p6['steps'][str(s)] = rec
    p6['passed'] = bool(ok6); C['P6_shell'] = p6

    # P7 probes
    probes = []
    for name, la, lo, lo_b, hi_b, note in PROBES:
        r, c = er.node_index(la, lo, K)
        val = er.sample(z, K, la, lo)
        ok = (lo_b is None or val >= lo_b) and (hi_b is None or val <= hi_b)
        probes.append(dict(name=name, lat=la, lon=lo, node_lat=90-r/K, node_lon=-180+c/K, value_m=val, lower_m=lo_b, upper_m=hi_b, passed=bool(ok), context=note))
    C['P7_probes'] = dict(probes=probes, passed=all(p['passed'] for p in probes))

    # P8 registration vs Natural Earth 50m land
    LON, LAT = node_lonlat()
    land_geom, nland = load_geom(a.ne/'ne_50m_land.geojson')
    ne_land = shapely.intersects_xy(land_geom, LON, LAT)
    lakes_geom, _ = load_geom(a.ne/'ne_50m_lakes.geojson')
    ne_lake = shapely.intersects_xy(lakes_geom, LON, LAT)
    shelf_geom, _ = load_geom(a.ne/'ne_50m_antarctic_ice_shelves_polys.geojson')
    ne_shelf = shapely.intersects_xy(shelf_geom, LON, LAT)
    glac_geom, _ = load_geom(a.ne/'ne_50m_glaciated_areas.geojson')
    ne_glac = shapely.intersects_xy(glac_geom, LON, LAT)
    pos = u > 0
    w2 = np.broadcast_to(wrow[:, None], u.shape)
    agree_w, agree_n = er.agreement(pos, ne_land, K)
    reg = er.registration_screen(ne_land, z, K, 3)
    ext = np.concatenate([ne_land, ne_land[:, :1]], axis=1).astype(np.float64)
    ne2 = er.aggregate(ext, K, 2)['mean_m']
    land2 = cells[2]['land_fraction']; pure = (land2 <= .01) | (land2 >= .99)
    same2 = (land2 >= .5) == (ne2 >= .5)
    pure_ratio = float(same2[pure].mean()); pure_area = float(cells[2]['area_m2'][pure & same2].sum()/cells[2]['area_m2'][pure].sum())
    dis = pos != ne_land
    dis_area = float(w2[dis].sum())
    edge = np.zeros_like(ne_land)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge |= er.shifted(ne_land, dy, dx) != ne_land
    attribution = {
        'antarctic_ice_shelf_nodes': float(w2[dis & ne_shelf].sum()/dis_area),
        'natural_earth_lake_nodes': float(w2[dis & ne_lake & ~ne_shelf].sum()/dis_area),
        'within_one_node_of_ne_coast': float(w2[dis & edge & ~ne_shelf & ~ne_lake].sum()/dis_area),
        'remaining': float(w2[dis & ~edge & ~ne_shelf & ~ne_lake].sum()/dis_area)}
    rem = dis & ~edge & ~ne_shelf & ~ne_lake
    rlab = er.components(rem)
    rarea = np.bincount(rlab.ravel(), weights=w2.ravel())
    clusters = []
    for lb in np.argsort(-rarea)[:9]:
        if lb == 0 or rarea[lb] <= 0:
            continue
        m = rlab == lb
        clusters.append(dict(area_km2=float(rarea[lb])/1e6, centroid_lat=float((LAT*w2)[m].sum()/rarea[lb]),
                             centroid_lon=float(np.degrees(np.arctan2((np.sin(np.radians(LON))*w2)[m].sum(), (np.cos(np.radians(LON))*w2)[m].sum()))),
                             etopo_land=bool(pos[m].any()), ne_land=bool(ne_land[m].any()), median_m=float(np.median(u[m]))))
    lat_band = {}
    for lo_l, hi_l in ((-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90.01)):
        m = (LAT >= lo_l) & (LAT < hi_l)
        lat_band[f'{lo_l}..{min(hi_l, 90):g}'] = float(w2[dis & m].sum()/w2[m].sum())
    p8 = dict(ne_land_features=nland, node_agreement_area_weighted=agree_w, node_agreement_count=agree_n,
              registration=reg, pure2_cells=int(pure.sum()), pure2_agree=int((pure & same2).sum()), pure2_agreement=pure_ratio,
              pure2_agreement_area_weighted=pure_area, all2_agreement=float(same2.mean()),
              disagreement_area_km2=dis_area/1e6, remaining_disagreement_largest_clusters=clusters[:8], disagreement_attribution_area_fraction=attribution, disagreement_area_fraction_by_lat_band=lat_band,
              secondary_ne_lakes_as_water_agreement_area_weighted=er.agreement(pos, ne_land & ~ne_lake, K)[0])
    p8['passed'] = bool(agree_w >= .95 and reg['zero_strict_max'] and pure_ratio >= .97)
    C['P8_registration_natural_earth'] = p8

    # P8b report-only: GEO08 private Basemap mask, when the archive copy is present
    if a.geo08_mask.is_file():
        mask = g.decode(a.geo08_mask.read_bytes(), GEO08_MASK_SHA)
        C['P8b_geo08_mask'] = dict(report_only=True, status='RUN', mask_sha256=GEO08_MASK_SHA, **er.mask_agreement(z, K, mask))
    else:
        C['P8b_geo08_mask'] = dict(report_only=True, status='NOT_RUN', reason='GEO08 private archive mask not present in this checkout', expected_sha256=GEO08_MASK_SHA)

    # P9 macro ocean screen
    oc, _ = er.ocean(z, K)
    rel = dict(area=oc['area_m2']/1e6/CS2010['area_km2']-1, depth=oc['mean_depth_m']/CS2010['mean_depth_m']-1, volume=oc['volume_m3']/1e9/CS2010['volume_km3']-1)
    occ, conn = er.ocean(z, K, (0.0, -140.0))
    lab = er.components((u < 0) & ~conn)
    basins = []
    per_label = np.bincount(lab.ravel(), weights=w2.ravel())
    for lb in np.flatnonzero(per_label >= 5e9):
        if lb == 0:
            continue
        m = lab == lb
        ar = float(w2[m].sum())
        la_c = float((LAT*w2)[m].sum()/ar)
        lo_c = float(np.degrees(np.arctan2((np.sin(np.radians(LON))*w2)[m].sum(), (np.cos(np.radians(LON))*w2)[m].sum())))
        basins.append(dict(area_km2=ar/1e6, centroid_lat=la_c, centroid_lon=lo_c, min_m=float(u[m].min()), nodes=int(m.sum())))
    basins.sort(key=lambda b: -b['area_km2'])
    C['P9_macro_ocean'] = dict(reference=CS2010, tolerance=TOL, sign_definition=dict(area_km2=oc['area_m2']/1e6, mean_depth_m=oc['mean_depth_m'], volume_km3=oc['volume_m3']/1e9, nodes=oc['nodes']),
                               relative_difference=rel, passed=bool(all(abs(rel[k]) <= TOL[k] for k in TOL)),
                               connected_world_ocean_report_only=dict(seed='0N 140W', area_km2=occ['area_m2']/1e6, mean_depth_m=occ['mean_depth_m'], volume_km3=occ['volume_m3']/1e9),
                               excluded_below_zero_basins_over_5000km2=basins[:15], scope='macro consistency of a different global dataset on a nominal sphere; not cell-level or observational validation')

    # P10 hypsometry (report-only)
    land_area = float(w2[pos].sum())
    C['P10_hypsometry'] = dict(report_only=True, land_area_km2=land_area/1e6, land_fraction=land_area/sphere, mean_land_height_m=float((w2*u)[pos].sum()/land_area),
                               mean_height_m=gmean, ne50_land_area_km2=float(w2[ne_land].sum())/1e6, ne50_land_fraction=float(w2[ne_land].sum()/sphere),
                               area_fraction_above_m={str(t): float(w2[u > t].sum()/sphere) for t in (1000, 2000, 4000)},
                               height_percentiles_area_weighted=weighted_percentiles(u.ravel(), w2.ravel(), (1, 5, 25, 50, 75, 95, 99)))

    # Display outputs (read-only, derived)
    ice = (ne_glac | ne_shelf).astype(np.uint8)
    node_rgb = colorize(u, ice)
    lines = coast_lines(a.ne/'ne_50m_coastline.geojson')
    tex = draw_coast(Image.fromarray(equirect(node_rgb, 2160)), lines)
    tex.save(out/'relief_equirect_2160.png', compress_level=6)
    ortho(tex).save(out/'relief_globe_views.png', compress_level=6)
    hi = np.rint(u).astype('<i2')
    (out/'heights_10min_int16.zlib').write_bytes(zlib.compress(hi.tobytes(), 9))
    (out/'ice_mask_10min_u8.zlib').write_bytes(zlib.compress(ice.tobytes(), 9))
    q = []
    for ln in lines:
        qq = np.rint(ln*100).astype(np.int32)
        q.append(np.vstack([qq, [[32767, 32767]]]))
    coast = np.vstack(q).astype('<i2')
    (out/'coast50m_centideg_int16.zlib').write_bytes(zlib.compress(coast.tobytes(), 9))
    for s in (2, 5, 10):
        c = cells[s]
        dump(out/f'cells_{s}deg.json', dict(step_deg=s, order='GEO08 order: rows south->north, cols west->east from -180, row-major', units='m above mean sea level; area m^2',
                                             convention='nearest-node piecewise constant on nominal sphere; display/statistics only',
                                             area_m2=c['area_m2'].tolist(), mean_m=c['mean_m'].tolist(), min_m=c['min_m'].tolist(), max_m=c['max_m'].tolist(), land_fraction=c['land_fraction'].tolist()))
    S['display'] = dict(palette_stops=[[s[0], list(s[1])] for s in STOPS], ice_rgb=list(ICE_RGB), sun_azimuth_deg=SUN_AZ, sun_altitude_deg=SUN_ALT,
                        hillshade_vertical_exaggeration=dict(land=VE_LAND, sea=VE_SEA), ice_tint='Natural Earth 50m glaciated areas + Antarctic ice shelves (cartographic, display only)',
                        viewer_heights='node grid 1081x2160 int16 rounded metres', coast='Natural Earth 50m coastline, 0.01 deg quantized')
    S['failed_checks'] = [k for k, v in C.items() if not v.get('report_only') and not v['passed']]
    S['status'] = 'PARTIAL_SEE_FAILED_CHECKS' if S['failed_checks'] else 'PASS_BOUNDED_REAL_RELIEF_NOT_ACTIVATED'
    S['not_run_here'] = 'P11 determinism, P12 tests and P13 viewer are recorded in docs/geo08b_real_dem_review.md'
    files = sorted(p.name for p in out.iterdir() if p.name != 'summary.json')
    S['outputs_sha256'] = {n: sha(out/n) for n in files}
    dump(out/'summary.json', S)
    print(json.dumps(dict(status=S['status'], failed=S['failed_checks'], probes={p['name']: round(p['value_m'], 1) for p in probes},
                          ocean=C['P9_macro_ocean']['sign_definition'], rel=rel, agree=agree_w, pure2=pure_ratio, reg=(reg['zero_shift'], reg['best_other'])), indent=1))


if __name__ == '__main__':
    main()
