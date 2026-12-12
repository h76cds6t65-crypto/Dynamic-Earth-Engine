"""GEO08B real-relief adapter tests: synthetic ICGEM-style grids always; pinned real bytes only when GEO08B_ETOPO is set."""
import hashlib, lzma, math, os, pathlib, unittest
from dataclasses import replace
import numpy as np
from src import earth_relief_candidate as er
from src import globe_land_candidate as g

K = 1


def field(k=K):
    lat = np.radians(90-np.arange(180*k+1)/k)[:, None]
    lon = np.radians(-180+np.arange(360*k+1)/k)[None, :]
    z = 3000*np.cos(lat)*np.cos(lon)-1500*np.sin(lat)-800+600*np.cos(lat)*np.sin(2*lon)
    z[0] = z[0, 0]; z[-1] = z[-1, 0]; z[:, -1] = z[:, 0]
    return z


def gdf_text(z, k=K, header=None, lines=None):
    rows, cols = z.shape
    head = header or synthetic_header(k)
    out = ['%20s     %s' % (a, b) for a, b in head]
    out.append('end_of_head ============================================')
    body = lines if lines is not None else ['%18.4f %11.4f %24.12f' % (-180+c/k, 90-r/k, z[r, c]) for r in range(rows) for c in range(cols)]
    return ('\n'.join(out+body)+'\n').encode('ascii')


def synthetic_header(k=K):
    return (('generating_institute', 'test'), ('modelname', 'synthetic'), ('unit', 'meter'),
            ('latitude_parallels', str(180*k+1)), ('longitude_parallels', str(360*k+1)), ('gapvalue', '99999.0000'),
            ('longitude', 'latitude topography_shm'), ('[deg.]', '[deg.] [meter]'))


def spec_for(gdf, k=K, header=None):
    xz = lzma.compress(gdf, preset=1)
    return xz, er.Spec(xz_sha256=hashlib.sha256(xz).hexdigest(), gdf_sha256=hashlib.sha256(gdf).hexdigest(), gdf_bytes=len(gdf),
                       nodes_per_degree=k, header=header or synthetic_header(k), gap=99999.0, lo_m=-11000.0, hi_m=9000.0)


class Decode(unittest.TestCase):
    def setUp(self):
        self.z = field(); self.gdf = gdf_text(self.z); self.xz, self.spec = spec_for(self.gdf)

    def test_roundtrip(self):
        out = er.decode(self.xz, self.spec)
        self.assertEqual(out.shape, (181, 361))
        self.assertLess(np.max(np.abs(out-self.z)), 1e-9)
        self.assertEqual(er.unique(out).shape, (181, 360))

    def test_hashes_and_size(self):
        self.assertRaises(ValueError, er.decode, self.xz, replace(self.spec, xz_sha256='0'*64))
        self.assertRaises(ValueError, er.decode, self.xz, replace(self.spec, gdf_sha256='0'*64))
        self.assertRaises(ValueError, er.decode, self.xz, replace(self.spec, gdf_bytes=len(self.gdf)-1))
        self.assertRaises(ValueError, er.decode, b'', self.spec)
        self.assertRaises(ValueError, er.Spec, 'x', '0'*64, 1, 1, (), 9.0, 0.0, 1.0)
        self.assertRaises(ValueError, replace, self.spec, gdf_bytes=er.MAX_GDF_BYTES+1)

    def test_header_strict(self):
        bad = list(synthetic_header()); bad[2] = ('unit', 'feet')
        self.assertRaises(ValueError, er.parse, gdf_text(self.z, header=tuple(bad)), self.spec)
        self.assertRaises(ValueError, er.parse, self.gdf.replace(b'end_of_head', b'end_of_hdr'), self.spec)
        self.assertRaises(ValueError, replace, self.spec, header=synthetic_header()+(('unit', 'meter'),))

    def body(self):
        return ['%18.4f %11.4f %24.12f' % (-180+c, 90-r, self.z[r, c]) for r in range(181) for c in range(361)]

    def test_body_rejections(self):
        b = self.body()
        cases = {
            'line count': b[:-1],
            'token': b[:5]+[b[5].replace(b[5].split()[2], 'x')]+b[6:],
            'nonfinite': b[:5]+[b[5].replace(b[5].split()[2], 'nan')]+b[6:],
            'gap': b[:5]+[b[5].replace(b[5].split()[2], '99999.0')]+b[6:],
            'order': b[:400]+[b[401], b[400]]+b[402:],
            'domain': b[:500]+[b[500].replace(b[500].split()[2], '12345.0')]+b[501:],
            'seam': b[:361*90+360]+[b[361*90+360].replace(b[361*90+360].split()[2], '1.0')]+b[361*90+361:],
            'pole': [b[0].replace(b[0].split()[2], '1.0')]+b[1:],
        }
        for name, lines in cases.items():
            with self.subTest(name):
                self.assertRaises(ValueError, er.parse, gdf_text(self.z, lines=lines), self.spec)


class Geometry(unittest.TestCase):
    def test_areas(self):
        sphere = 4*math.pi*er.RADIUS_M**2
        for k in (1, 6):
            self.assertLess(abs(er.node_area_rows(k).sum()*360*k/sphere-1), 1e-12)
            self.assertLess(abs(er.subcell_area_rows(k).sum()*720*k/sphere-1), 1e-12)

    def test_subcells_are_nearest_node(self):
        r, c = np.meshgrid(np.arange(181), np.arange(361), indexing='ij')
        z = (r*1000+c % 360).astype(np.float64)
        s = er.subcells(z, 1)
        for i in range(0, 360, 7):
            for j in range(0, 720, 13):
                lat = 90-(i+.5)/2; lon = -180+(j+.5)/2
                rr, cc = er.node_index(lat, lon, 1)
                self.assertEqual(s[i, j], z[rr, cc])

    def test_aggregation_conserves_mean_and_hierarchy(self):
        z = field()
        gm = er.global_mean(z, 1)
        cells = {s: er.aggregate(z, 1, s) for s in (1, 2, 5, 10)}
        for s, c in cells.items():
            self.assertEqual(c['mean_m'].shape, (180//s, 360//s))
            self.assertLess(abs((c['area_m2']*c['mean_m']).sum()/c['area_m2'].sum()-gm), 1e-9)
            self.assertTrue(np.all(c['min_m'] <= c['mean_m']+1e-9) and np.all(c['mean_m'] <= c['max_m']+1e-9))
        self.assertLess(er.parent_from_children(cells[2], cells[10]), 1e-9)
        self.assertLess(er.parent_from_children(cells[1], cells[5]), 1e-9)
        flat = np.full_like(z, 123.5)
        c = er.aggregate(flat, 1, 2)
        self.assertLess(np.max(np.abs(c['mean_m']-123.5)), 1e-9)
        self.assertLess(np.max(np.abs(c['land_fraction']-1)), 1e-12)
        self.assertRaises(ValueError, er.aggregate, z, 1, 3)

    def test_geo08_order_south_first(self):
        z = field(); z[:90] = 1000.0; z[90:] = -1000.0  # north half land (row 90 = equator is sea)
        c = er.aggregate(z, 1, 10)
        self.assertLess(np.max(np.abs(c['land_fraction'][-1]-1)), 1e-12)
        self.assertEqual(np.max(c['land_fraction'][0]), 0.0)

    def test_shell_heights_and_display(self):
        z = field()
        for step in (2, 5):
            v, f, o = g.mesh(step)
            h = er.shell_heights(z, 1, step)
            self.assertEqual(len(h), len(v))
            lat = np.degrees(np.arcsin(np.clip(v[:, 2]/er.RADIUS_M, -1, 1))); lon = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
            lon[np.abs(np.abs(lat)-90) < 1e-9] = 0
            self.assertEqual(max(abs(er.sample(z, 1, a, b)-x) for a, b, x in zip(lat, lon, h)), 0.0)
            self.assertEqual(er.outward_faces(er.displace(v, h, 10.0), f), len(f))
        self.assertRaises(ValueError, er.displace, v, h, -1.0)
        self.assertRaises(ValueError, er.shell_heights, z, 1, 1)

    def test_sampling(self):
        z = field()
        self.assertEqual(er.sample(z, 1, 0, 180), er.sample(z, 1, 0, -180))
        self.assertEqual(er.sample(z, 1, 10, 540), er.sample(z, 1, 10, 180))
        self.assertEqual(er.node_index(-90, 33, 6), (1080, 1278))
        self.assertRaises(ValueError, er.sample, z, 1, 91, 0)
        self.assertRaises(ValueError, er.sample, z, 1, float('nan'), 0)


class Ocean(unittest.TestCase):
    def test_components_periodic_and_poles(self):
        m = np.zeros((181, 360), dtype=bool)
        m[50, 355:] = True; m[50, :5] = True        # crosses the seam
        m[0] = True; m[1, 100] = True; m[1, 200] = True  # pole row is one point
        m[120:125, 40:45] = True
        lab = er.components(m)
        self.assertEqual(len(set(lab[m].tolist())), 3)
        self.assertEqual(lab[50, 359], lab[50, 0])
        self.assertEqual(lab[1, 100], lab[1, 200])

    def test_ocean_volume_and_connectivity(self):
        z = np.full((181, 361), -1000.0)
        z[60:120, 100:201] = 500.0
        z[80:100, 130:170] = -50.0  # enclosed basin below sea level
        sphere = 4*math.pi*er.RADIUS_M**2
        w = np.broadcast_to(er.node_area_rows(1)[:, None], (181, 360))
        land = w[60:120, 100:201].sum()
        lake = w[80:100, 130:170].sum()
        oc, _ = er.ocean(z, 1)
        self.assertLess(abs(oc['area_m2']-(sphere-land+lake))/sphere, 1e-12)
        self.assertLess(abs(oc['volume_m3']-((sphere-land)*1000+lake*50))/oc['volume_m3'], 1e-12)
        con, mask = er.ocean(z, 1, (0.0, -140.0))
        self.assertLess(abs(con['area_m2']-(sphere-land))/sphere, 1e-12)
        self.assertAlmostEqual(con['mean_depth_m'], 1000.0, places=9)
        self.assertFalse(mask[90, 150])
        self.assertRaises(ValueError, er.ocean, z, 1, (0.0, 10.0))


class Registration(unittest.TestCase):
    def test_zero_shift_strict_max_only_when_aligned(self):
        z = field()
        ref = er.unique(z) > 0
        rec = er.registration_screen(ref, z, 1, 2)
        self.assertTrue(rec['zero_strict_max'])
        self.assertAlmostEqual(rec['zero_shift'], 1.0, places=12)
        bad = er.registration_screen(np.roll(ref, 2, axis=1), z, 1, 2)
        self.assertFalse(bad['zero_strict_max'])
        self.assertEqual(len(rec['agreement']), 25+2)


class ViewerEncoding(unittest.TestCase):
    def test_height_and_coast_encodings_roundtrip(self):
        import tempfile
        from tools import geo08b_globe_page as gp
        rng = np.random.default_rng(7)
        h = np.clip(np.cumsum(rng.integers(-900, 900, size=(31, 64)), axis=1), -10900, 8800).astype(np.int16)
        h[:, 0] = rng.integers(-10900, 8800, size=31)
        self.assertTrue(np.array_equal(gp.unzigzag_rows(gp.zigzag_rows(h)), h.astype(np.int32)))
        ice = (rng.random((31, 64)) > .8).astype(np.uint8)
        with tempfile.TemporaryDirectory() as d:
            for enc in ('rgb16', 'rgb16-webp', 'delta16'):
                rec = gp.write_heights(pathlib.Path(d), h, ice, enc)  # raises unless the written file decodes exactly
                self.assertEqual(len(rec['sha256']), 64)
            self.assertRaises(ValueError, gp.write_heights, pathlib.Path(d), h, ice, 'jpeg')


class ReuseAudit(unittest.TestCase):
    def test_m0r49_manifest_rejects_sea_level_datum(self):
        # M0R49 reuse is blocked only by its datum enum; never relabel sea-level heights as EGM2008.
        from src.dem_intake_candidate import Manifest
        kw = dict(dataset='ETOPO1', version='etopo1-2250', url='https://doi.org/10.7289/V5C8276M', license='public domain', acquired='2026-12-12',
                  processing='ICGEM SH grid', uncertainty='unknown', original_sha256='0'*64, normalized_sha256='0'*64, west_arcsec=-300,
                  north_arcsec=300, dx_arcsec=600, dy_arcsec=600, rows=1, cols=1, nodata=-2147483648, synthetic=False)
        self.assertRaises(ValueError, Manifest, datum='MSL_ETOPO1', **kw)
        Manifest(datum='EGM2008', **kw)  # the enum, not the node/pixel-area geometry, is the blocker

    def test_mask_cell_agreement(self):
        z = field()
        frac, area = er.mask_cell_fraction(z, 1)
        self.assertEqual(frac.shape, (180, 360))
        self.assertLess(abs(area.sum()/(4*math.pi*er.RADIUS_M**2)-1), 1e-12)
        mask = (frac >= .5).astype(np.uint8)
        rec = er.mask_agreement(z, 1, mask)
        self.assertAlmostEqual(rec['agreement_area_weighted'], 1.0, places=12)
        flipped = er.mask_agreement(z, 1, mask[::-1].copy())
        self.assertLess(flipped['agreement_area_weighted'], 1.0)
        self.assertRaises(ValueError, er.mask_agreement, z, 1, mask[:-1])
        self.assertRaises(ValueError, er.mask_agreement, z, 1, mask+3)


SRC = os.environ.get('GEO08B_ETOPO') or str(pathlib.Path(__file__).resolve().parents[1]/'evidence/geo08b_raw/sources/etopo1.gdf.xz')


@unittest.skipUnless(pathlib.Path(SRC).is_file(), 'pinned ETOPO1 ICGEM bytes not present (archive evidence/geo08b_raw/sources or GEO08B_ETOPO)')
class RealSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = er.decode(pathlib.Path(SRC).read_bytes(), er.ETOPO1_ICGEM)

    def test_shape_seam_and_header_extremes(self):
        self.assertEqual(self.z.shape, (1081, 2161))
        self.assertAlmostEqual(float(self.z.min()), -10023.309, delta=0.01)
        self.assertAlmostEqual(float(self.z.max()), 6081.6327, delta=0.01)

    def test_registration_probes(self):
        self.assertGreater(er.sample(self.z, 6, 27.9881, 86.9250), 4000)
        self.assertLess(er.sample(self.z, 6, 11.3733, 142.5917), -6000)
        self.assertGreater(er.sample(self.z, 6, -90, 0), 2500)
        self.assertLess(er.sample(self.z, 6, 0, -140), -3000)
        self.assertTrue(0 <= er.sample(self.z, 6, -3, -60) <= 300)

    def test_tampered_bytes_rejected(self):
        raw = bytearray(pathlib.Path(SRC).read_bytes()); raw[1000] ^= 1
        self.assertRaises(ValueError, er.decode, bytes(raw), er.ETOPO1_ICGEM)


if __name__ == '__main__':
    unittest.main()
