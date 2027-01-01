# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
from itertools import product
import unittest

from free_basin import reachable
from sea_disconnect import slabs
from sea_sections import slices


class Slabs(unittest.TestCase):
    def test_unbroken_face_chain_is_insufficient(self):
        self.assertEqual(slabs([(0,1),(0,3),(2,3)],[(0,1),(1,2)],{0}),({0,1},{0,1,2}))

    def test_dry_and_touching_do_not_connect(self):
        self.assertEqual(slabs([(0,1),(1,3),(0,0)],[(0,1),(1,2)],{0,2}),({0},{0}))
        with self.assertRaisesRegex(ValueError,'inverted column'):
            slabs([(1,0)],[],{0})

    def test_disjoint_paths_do_not_fill_an_intermediate_level(self):
        bounds = [(0,1),(2,3),(0,3),(1,2)]
        edges = [(0,2),(1,2),(2,3)]
        self.assertEqual(slabs(bounds,edges,{0,1}),({0,1,2},{0,1,2,3}))
        bounds[3] = (1,2+F(1,10**30))
        self.assertEqual(slabs(bounds,edges,{0,1})[0],set(range(4)))

    def test_against_path_intervals(self):
        # 5^5 column assignments. Two different paths to the fourth cell.
        edges = [(0,1),(0,2),(1,3),(2,3),(3,4)]
        keys = range(5)
        graph = {k:[] for k in keys}
        for i,j in edges:
            graph[i].append(j)
            graph[j].append(i)
        for values in product([(0,0),(0,1),(0,3),(1,2),(2,3)],repeat=5):
            a,b = slabs(values,edges,{0})
            self.assertLessEqual(a,b)
            self.assertEqual(a,slices(values,edges,{0}))
            self.assertEqual(a,reachable((keys,{0},None,graph,None,None),dict(enumerate(values))))
            self.assertEqual((a,b),slabs(values,edges[::-1],{0}))


if __name__=='__main__':
    unittest.main()
