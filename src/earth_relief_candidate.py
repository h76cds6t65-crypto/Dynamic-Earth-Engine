"""GEO08B read-only real relief adapter for an ICGEM long_lat_value grid (ETOPO1 ice surface, SH model).

Static display/statistics layer on the GEO08 nominal sphere. Not ETOPO 2022, not ellipsoidal heights,
not a physical terrain for any solver and not accuracy-validated per cell. Offline use only (NumPy).
"""
from dataclasses import dataclass
import hashlib, io, lzma, math, warnings
import numpy as np
from src import globe_land_candidate as g

RADIUS_M = g.RADIUS_M
MAX_XZ_BYTES = 32*1024*1024
MAX_GDF_BYTES = 200*1000*1000
COORD_TOL_DEG = 5e-5
SEAM_TOL_M = 1e-6


@dataclass(frozen=True)
class Spec:
    """Trusted expectations for one pinned grid; header pairs are whitespace-normalized and ordered."""
    xz_sha256: str
    gdf_sha256: str
    gdf_bytes: int
    nodes_per_degree: int
    header: tuple
    gap: float
    lo_m: float
    hi_m: float

    def __post_init__(self):
        for h in (self.xz_sha256, self.gdf_sha256):
            if type(h) is not str or len(h) != 64 or any(c not in '0123456789abcdef' for c in h):
                raise ValueError('SHA256 format')
        if type(self.nodes_per_degree) is not int or not 1 <= self.nodes_per_degree <= 60:
            raise ValueError('grid step')
        if type(self.gdf_bytes) is not int or not 0 < self.gdf_bytes <= MAX_GDF_BYTES:
            raise ValueError('decompressed size')
        if not (math.isfinite(self.lo_m) and math.isfinite(self.hi_m) and self.lo_m < self.hi_m):
            raise ValueError('value domain')
        keys = [k for k, _ in self.header]
        if len(set(keys)) != len(keys):
            raise ValueError('duplicate header key')

    @property
    def rows(self):
        return 180*self.nodes_per_degree+1

    @property
    def cols(self):
        return 360*self.nodes_per_degree+1


ETOPO1_ICGEM_HEADER = (
    ('generating_institute', 'gfz-potsdam'), ('generating_date', '2021/06/11'), ('product_type', 'topography'),
    ('body', 'earth'), ('modelname', 'etopo1-2250'), ('max_used_degree', '720'), ('gentlecut', '540 to 720'),
    ('functional', 'topography_shm (from shm)'), ('unit', 'meter'), ('refsysname', 'WGS84'),
    ('radiusrefsys', '6378137.000 m'), ('flatrefsys', '3.352810664747480E-03 (1/298.25722356300)'),
    ('long_lat_unit', 'degree'), ('latlimit_north', '90.000000000000'), ('latlimit_south', '-90.000000000000'),
    ('longlimit_west', '-180.00000000000'), ('longlimit_east', '180.00000000000'), ('gridstep', '0.16666666666667'),
    ('latitude_parallels', '1081'), ('longitude_parallels', '2161'), ('number_of_gridpoints', '2336041'),
    ('gapvalue', '99999.0000'), ('weighted_mean', '-2.3852244E+03 meter'), ('maxvalue', '6.0816327E+03 meter'),
    ('minvalue', '-1.0023309E+04 meter'), ('signal_wrms', '2.5003302E+03 meter'), ('grid_format', 'long_lat_value'),
    ('longitude', 'latitude topography_shm'), ('[deg.]', '[deg.] [meter]'))

ETOPO1_ICGEM = Spec(
    xz_sha256='5654ab6d8bcccb8011348edb13dad31319c50a03c6bcfe3137b43477e4e70a05',
    gdf_sha256='54d85cd6f51d8b12532876edbfd27d1b5a74d113cca017beab2b20c9e5ce091d',
    gdf_bytes=126147487, nodes_per_degree=6, header=ETOPO1_ICGEM_HEADER, gap=99999.0, lo_m=-11000.0, hi_m=9000.0)

SOURCE = dict(
    dataset='ETOPO1 Ice Surface (NOAA NGDC, Amante & Eakins 2009) as ICGEM spherical-harmonic model etopo1-2250',
    original_doi='10.7289/V5C8276M', original_license='public domain (NOAA)',
    mirror='https://github.com/fatiando-data/earth-topography-10arcmin', mirror_commit='12acaccdd698fe3b00b56febd8f1a6d1ff775d4c',
    mirror_path='raw/etopo1.gdf.xz', mirror_git_blob='b1d5c7306d0d1efae8058f33299061f9c4c9791a', mirror_license='CC-BY-4.0 (packaging)',
    vertical='height relative to mean sea level (packager treats as geoid); not ellipsoidal, not EGM2008-labelled',
    horizontal='WGS84 geographic, node (grid-line) registration, both poles and both +/-180 meridians present',
    resolution='10 arc-minute nodes; spectral content max degree 720 with gentle cut 540-720 (~28 km half-wavelength)',
    not_claimed='ETOPO 2022, per-cell accuracy, ellipsoidal/ECEF heights, physical terrain, plates')


def parse_header(text):
    pairs = []
    for line in text.splitlines():
        if line.startswith('end_of_head'):
            return tuple(pairs)
        tokens = line.split()
        if tokens:
            pairs.append((tokens[0], ' '.join(tokens[1:])))
    raise ValueError('missing end_of_head')


def decode(raw_xz, spec, *, blocked=False):
    """Strict decode of pinned bytes; returns float64 heights (rows north->south, cols west->east incl. +180)."""
    if type(spec) is not Spec or type(raw_xz) is not bytes or not 0 < len(raw_xz) <= MAX_XZ_BYTES:
        raise ValueError('bounded input')
    if hashlib.sha256(raw_xz).hexdigest() != spec.xz_sha256:
        raise ValueError('compressed hash mismatch')
    d = lzma.LZMADecompressor()
    gdf = d.decompress(raw_xz, max_length=spec.gdf_bytes+1)
    if len(gdf) != spec.gdf_bytes or not d.eof or d.unused_data:
        raise ValueError('decompressed size')
    if hashlib.sha256(gdf).hexdigest() != spec.gdf_sha256:
        raise ValueError('decompressed hash mismatch')
    return parse(gdf, spec, blocked=blocked)


def _read_values(body, count):
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        try:
            values = np.fromstring(body, dtype=np.float64, sep=' ')
        except (ValueError, DeprecationWarning) as e:
            raise ValueError('non-numeric token') from e
    if values.size != 3*count or not np.isfinite(values).all():
        raise ValueError('expected finite triples')
    return values.reshape(count, 3)


def _records(gdf, offset, n, blocked):
    stream = io.BytesIO(gdf)
    stream.seek(offset)
    if blocked:
        seen = 0
        result = np.empty((n, 3), dtype=np.float64)
        while lines := stream.readlines(2**20):
            end = seen+len(lines)
            if end > n or any(len(line.split()) != 3 for line in lines):
                raise ValueError('record shape')
            result[seen:end] = _read_values(b''.join(lines), len(lines))
            seen = end
        if seen != n:
            raise ValueError('line count')
        return result
    if any(len(line.split()) != 3 for line in stream):
        raise ValueError('record shape')
    return _read_values(gdf[offset:], n)


def parse(gdf, spec, *, blocked=False):
    if (type(spec) is not Spec or type(gdf) is not bytes or type(blocked) is not bool
            or not 0 < len(gdf) <= MAX_GDF_BYTES or not gdf.isascii() or b'\0' in gdf):
        raise ValueError('bounded ASCII grid')
    head_end = gdf.find(b'\nend_of_head')
    stop = gdf.find(b'\n', head_end+1)
    if head_end < 0 or stop < 0 or parse_header(gdf[:stop].decode('ascii')) != spec.header:
        raise ValueError('header mismatch')
    rows, cols = spec.rows, spec.cols
    n = rows*cols
    if not gdf.endswith(b'\n') or gdf.count(b'\n',stop+1) != n:
        raise ValueError('line count')
    values = _records(gdf,stop+1,n,blocked)
    lon,lat,z = (values[:,i].reshape(rows,cols) for i in range(3))
    k = spec.nodes_per_degree
    ideal_lon = -180+np.arange(cols)/k
    ideal_lat = 90-np.arange(rows)/k
    if np.max(np.abs(lon-ideal_lon[None, :])) > COORD_TOL_DEG or np.max(np.abs(lat-ideal_lat[:, None])) > COORD_TOL_DEG:
        raise ValueError('coordinate order/registration')
    if not np.all(np.isfinite(z)) or np.any(z == spec.gap):
        raise ValueError('gap or nonfinite value')
    if z.min() < spec.lo_m or z.max() > spec.hi_m:
        raise ValueError('value domain')
    if np.max(np.abs(z[:, 0]-z[:, -1])) > SEAM_TOL_M:
        raise ValueError('periodic seam')
    if np.ptp(z[0]) > SEAM_TOL_M or np.ptp(z[-1]) > SEAM_TOL_M:
        raise ValueError('pole row not single-valued')
    return np.ascontiguousarray(z)


def unique(z):
    """Drop the duplicated +180 meridian: (rows, 360k) north->south."""
    return z[:, :-1]


def node_area_rows(k):
    """Spherical area (m^2) of one node cell per node row (north->south); cell = node +/- 1/(2k) deg, clipped at poles."""
    lat = 90-np.arange(180*k+1)/k
    top = np.radians(np.minimum(lat+0.5/k, 90.0))
    bot = np.radians(np.maximum(lat-0.5/k, -90.0))
    return RADIUS_M**2*(2*math.pi/(360*k))*(np.sin(top)-np.sin(bot))


def global_mean(z, k):
    w = node_area_rows(k)
    return float((unique(z)*w[:, None]).sum()/(w.sum()*360*k))


def subcells(z, k):
    """Nearest-node piecewise-constant expansion to (360k, 720k) half-step sub-cells, north->south.
    Display/statistics convention, not a physical reconstruction."""
    u = unique(z)
    rr = (np.arange(360*k)+1)//2
    cc = ((np.arange(720*k)+1)//2) % (360*k)
    return u[rr][:, cc]


def subcell_area_rows(k):
    edges = np.radians(90-np.arange(360*k+1)/(2*k))
    return RADIUS_M**2*(2*math.pi/(720*k))*(np.sin(edges[:-1])-np.sin(edges[1:]))


def aggregate(z, k, step, sub=None):
    """GEO08-ordered cells (rows south->north, cols west->east from -180). Mean/land fraction are area-weighted;
    min/max are over nodes whose sub-cells touch the cell."""
    if step not in (1, 2, 5, 10):
        raise ValueError('step')
    s = subcells(z, k) if sub is None else sub
    w = subcell_area_rows(k)[::-1]
    s = s[::-1]
    n = 2*k*step
    nr, nc = 180//step, 360//step
    W = np.broadcast_to(w[:, None], s.shape)
    area = W.reshape(nr, n, nc, n).sum(axis=(1, 3))
    mean = (W*s).reshape(nr, n, nc, n).sum(axis=(1, 3))/area
    land = (W*(s > 0)).reshape(nr, n, nc, n).sum(axis=(1, 3))/area
    blocks = s.reshape(nr, n, nc, n)
    return dict(step_deg=step, area_m2=area, mean_m=mean, min_m=blocks.min(axis=(1, 3)), max_m=blocks.max(axis=(1, 3)), land_fraction=land)


def parent_from_children(cells_fine, cells_coarse):
    """Max |coarse mean - area-weighted mean of aligned fine children| (m)."""
    f, c = cells_fine, cells_coarse
    r = c['step_deg']//f['step_deg']
    nr, nc = c['mean_m'].shape
    a = f['area_m2'].reshape(nr, r, nc, r)
    m = (a*f['mean_m'].reshape(nr, r, nc, r)).sum(axis=(1, 3))/a.sum(axis=(1, 3))
    return float(np.max(np.abs(m-c['mean_m'])))


def node_index(lat, lon, k):
    if not (math.isfinite(lat) and math.isfinite(lon)) or not -90 <= lat <= 90:
        raise ValueError('coordinates')
    r = int(math.floor((90-lat)*k+0.5))
    c = int(math.floor(((lon+180) % 360)*k+0.5)) % (360*k)
    return r, c


def sample(z, k, lat, lon):
    r, c = node_index(lat, lon, k)
    return float(unique(z)[r, c])


def shell_heights(z, k, step):
    """Exact node heights at GEO08 mesh(step) vertices (vertex order of globe_land_candidate.mesh)."""
    if step not in (2, 5):
        raise ValueError('step')
    nr, nc = 180//step, 360//step
    u = unique(z)
    out = [u[-1, 0]]
    for r in range(1, nr):
        lat = -90+r*step
        for c in range(nc):
            lon = -180+c*step
            if (lat*k) % 1 or (lon*k) % 1:
                raise ValueError('vertex off node grid')
            out.append(u[(90-lat)*k, (lon+180)*k % (360*k)])
    out.append(u[0, 0])
    return np.array(out, dtype=np.float64)


def displace(v, h, exaggeration):
    if not (math.isfinite(exaggeration) and 0 <= exaggeration <= 100) or len(v) != len(h):
        raise ValueError('display exaggeration')
    return v*((RADIUS_M+exaggeration*h)/RADIUS_M)[:, None]


def outward_faces(v, f):
    p, q, r = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return int(np.sum(np.einsum('ij,ij->i', np.cross(q-p, r-p), p+q+r) > 0))


def components(mask):
    """Connected components of a (rows, cols) north->south node mask, 4-neighbour, periodic in longitude,
    each pole row one point. Returns int32 labels (0 = outside mask), 1..n."""
    from scipy import ndimage
    lab, n = ndimage.label(mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    parent = list(range(n+1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        if a and b:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
    for a, b in zip(lab[:, 0].tolist(), lab[:, -1].tolist()):
        union(a, b)
    for row in (0, -1):
        labs = [x for x in set(lab[row].tolist()) if x]
        for x in labs[1:]:
            union(labs[0], x)
    root = np.array([find(i) for i in range(n+1)], dtype=np.int32)
    return root[lab]


def ocean(z, k, connected_seed=None):
    """Sign-definition ocean (z<0) area/volume/mean depth on the nominal sphere; optionally only the component
    containing connected_seed=(lat, lon)."""
    u = unique(z)
    w = np.broadcast_to(node_area_rows(k)[:, None], u.shape)
    mask = u < 0
    if connected_seed is not None:
        lab = components(mask)
        r, c = node_index(*connected_seed, k)
        if not mask[r, c]:
            raise ValueError('seed not below zero')
        mask = lab == lab[r, c]
    area = float(w[mask].sum())
    volume = float(-(w[mask]*u[mask]).sum())
    return dict(area_m2=area, volume_m3=volume, mean_depth_m=volume/area, nodes=int(mask.sum())), mask


def shifted(mask, dy, dx):
    """Row shift with edge clamp (positive dy moves content south), periodic column roll."""
    out = np.roll(mask, dx, axis=1)
    if dy:
        idx = np.clip(np.arange(mask.shape[0])-dy, 0, mask.shape[0]-1)
        out = out[idx]
    return out


def agreement(a, b, k):
    w = np.broadcast_to(node_area_rows(k)[:, None], a.shape)
    same = a == b
    return float(w[same].sum()/w.sum()), float(same.mean())


def registration_screen(land_ref, z, k, radius=3):
    """Area-weighted agreement of (z>0) with an independent land mask under shifts and flips."""
    pos = unique(z) > 0
    table = {}
    for dy in range(-radius, radius+1):
        for dx in range(-radius, radius+1):
            table[f'dy{dy:+d}_dx{dx:+d}'] = agreement(shifted(pos, dy, dx), land_ref, k)[0]
    table['flip_north_south'] = agreement(pos[::-1], land_ref, k)[0]
    table['flip_east_west'] = agreement(np.roll(pos[:, ::-1], 1, axis=1), land_ref, k)[0]
    zero = table['dy+0_dx+0']
    best_other = max(v for key, v in table.items() if key != 'dy+0_dx+0')
    return dict(agreement=table, zero_shift=zero, best_other=best_other, zero_strict_max=zero > best_other)


def mask_cell_fraction(z, k):
    """ETOPO z>0 area fraction on 1/(k) degree cells aligned with edges at multiples of 1/k from -90/-180
    (the GEO08 Basemap mask layout, rows south->north). Requires the half-step sub-cell expansion."""
    s = subcells(z, k)[::-1] > 0
    w = subcell_area_rows(k)[::-1]
    W = np.broadcast_to(w[:, None], s.shape)
    nr, nc = 180*k, 360*k
    area = W.reshape(nr, 2, nc, 2).sum(axis=(1, 3))
    return (W*s).reshape(nr, 2, nc, 2).sum(axis=(1, 3))/area, area


def mask_agreement(z, k, mask):
    """Report-only comparison with a categorical mask (0 sea, 1 land, 2 lake), shape (180k, 360k) south->north."""
    frac, area = mask_cell_fraction(z, k)
    if mask.shape != frac.shape or not np.all((mask >= 0) & (mask <= 2)):
        raise ValueError('mask shape/labels')
    etopo_land = frac >= .5
    pure = (frac <= .01) | (frac >= .99)
    same = etopo_land == (mask == 1)
    same_lake_land = etopo_land == (mask >= 1)
    return dict(cells=int(mask.size), agreement_area_weighted=float(area[same].sum()/area.sum()),
                pure_cells=int(pure.sum()), pure_agreement_area_weighted=float(area[pure & same].sum()/area[pure].sum()),
                agreement_lakes_as_land_area_weighted=float(area[same_lake_land].sum()/area.sum()))
