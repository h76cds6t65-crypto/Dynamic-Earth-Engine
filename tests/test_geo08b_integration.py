import hashlib
from dataclasses import replace
import unittest
from test_geo08b_real_dem import er, field, gdf_text, spec_for


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = gdf_text(field())
        cls.xz, cls.spec = spec_for(cls.raw)

    def test_coordinates_and_rows(self):
        lines = self.raw.splitlines(True)
        i = len(self.spec.header)+1
        grouped = b''.join(lines[:i]+[lines[i].rstrip()+b' '+lines[i+1],b'\n']+lines[i+2:])
        for blocked in (False, True):
            for src in (grouped, self.raw.replace(b'-180.0000', b'nan', 1),
                        self.raw.replace(b'90.0000', b'NaN', 1),
                        self.raw.replace(b'90.0000', b'inf', 1),
                        self.raw.replace(b'90.0000', b'90.0000\x00', 1)):
                with self.assertRaises(ValueError):
                    er.parse(src, self.spec, blocked=blocked)

    def test_trailing_stream(self):
        xz = self.xz+self.xz
        s = replace(self.spec,xz_sha256=hashlib.sha256(xz).hexdigest())
        for blocked in (False, True):
            with self.assertRaisesRegex(ValueError,'decompressed size'):
                er.decode(xz,s,blocked=blocked)

    def test_same_grid(self):
        a = er.decode(self.xz,self.spec)
        b = er.decode(self.xz,self.spec,blocked=True)
        self.assertEqual(a.tobytes(), b.tobytes())
        self.assertEqual(er.node_index(90.,180.,1), (0,0))
        self.assertEqual(er.node_index(-90.,-180.,1), (180,0))
