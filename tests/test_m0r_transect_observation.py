from fractions import Fraction
import random
import unittest

from src.transect_observation import Window, observe, peak_water, rebin, vertical_faces


def move(source, dest, ng):
    return {"source": source, "destination": dest, "amount_ng": ng}


class TransectObservationTests(unittest.TestCase):
    def test_directed_gross_and_reset(self):
        faces = vertical_faces(2, 3, 1)
        step = dict(start=0, end=100, transfers=[move("r0c2","r0c1",2100), move("r1c1","r1c2",100),
                                                  move("r1c1","r0c1",900)],
                    sediment_transfers=[move("r0c2","r0c1",9)],
                    coast_reconciliation={"sea_in_ng": 10**9})
        observed = observe(step, faces)
        self.assertEqual(observed, Window(0, 100, (2100, 100), (9, 0)))
        self.assertEqual(observed.mean_water_kg_s, Fraction(1, 50))
        reversed_faces = {k: 1-v for k, v in faces.items()}
        self.assertEqual(observe(step, reversed_faces).water_ng, (100, 2100))

    def test_mass_weighted_mean(self):
        rows = [Window(0, 100, (4000, 0), (5, 0)), Window(100, 400, (0, 2000), (1, 2))]
        combined, = rebin(rows, [0, 400])
        self.assertEqual(combined, Window(0, 400, (4000, 2000), (6, 2)))
        self.assertEqual(combined.mean_water_kg_s, Fraction(1, 200))
        self.assertNotEqual(combined.mean_water_kg_s, sum(s.mean_water_kg_s for s in rows)/2)

    def test_peak_includes_all_ties(self):
        rows = [Window(0, 2, (0, 2), (0, 0)), Window(2, 10, (0, 8), (0, 0))]
        self.assertEqual(peak_water(rows), (Fraction(-1, 1000), [(0, 2), (2, 10)]))
        with self.assertRaises(ValueError):
            peak_water([])

    def test_gaps_overlap_and_misalignment(self):
        a = Window(0, 10, (0, 0), (0, 0))
        for rows, bounds in (([a], [0, 5, 10]), ([a], [0, 20]), ([a, a], [0,10]),
                             ([], [0,10]), ([a], [0,10,10]),
                             ([a, Window(11,20,(0,0),(0,0))], [0,20]),
                             ([a, Window(9,20,(0,0),(0,0))], [0,20])):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                rebin(rows, bounds)

    def test_invalid_quantities(self):
        for bad in (0, -1, True, 1.0):
            step = dict(start=0,end=1,transfers=[move("r0c1","r0c0",bad)],sediment_transfers=[])
            with self.assertRaises(ValueError):
                observe(step, vertical_faces(1, 2, 0))
        for width, section in ((1, 0), (3, -1), (3, 2)):
            with self.assertRaises(ValueError):
                vertical_faces(2, width, section)
        for window in ((1,1,(1,0),(0,0)), (0,1,(1,-1),(0,0)), (0,1,(True,0),(0,0))):
            with self.assertRaises(ValueError):
                Window(*window)

    def test_seeded_rebin_composition(self):
        rng = random.Random(103)
        for _ in range(100):
            rows = [Window(i, i+1, tuple(rng.randrange(100) for _ in range(2)),
                           tuple(rng.randrange(100) for _ in range(2))) for i in range(16)]
            fine = rebin(rows, list(range(0,17,2)))
            self.assertEqual(rebin(fine, [0,8,16]), rebin(rows, [0,8,16]))
            self.assertEqual(rebin(fine, [0,16]), rebin(rows, [0,16]))
