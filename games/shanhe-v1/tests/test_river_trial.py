# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
import json
import unittest
from unittest.mock import patch
from src.river_trial import Trial, V, GATES, PLOTS, exposure, projections, render, OUT


def run(flood=True,gate=40,n=19):
    g = Trial(flood,gate)
    for t in range(1,n+1):
        g.send(g.event(t))
    return g


class RiverTrial(unittest.TestCase):
    def test_duration_and_boundaries(self):
        for key,(start,width,length) in PLOTS.items():
            self.assertEqual(exposure(PLOTS[key],[start]*10)['area_days'],0)
            a = exposure(PLOTS[key],[start+width+5]*3+[start]*7)
            self.assertEqual(a,dict(peak=width*length,area_days=width*length*3,wet_days=3))
            b = exposure(PLOTS[key],[start+width//2]*6+[start]*4)
            self.assertEqual(a['area_days'],b['area_days'])
            self.assertNotEqual(a['peak'],b['peak'])
        for bad in ([1]*9,[True]*10,[-1]*10,[20.5]*10):
            with self.assertRaises(V.Rejected):
                exposure(PLOTS['A'],bad)

    def test_control_and_harvest(self):
        d = projections()['runs']
        for gate in GATES:
            base,r = d[f'0-{gate}'],d[f'1-{gate}']
            self.assertEqual(base[:16],r[:16])
            self.assertEqual([t['flow'] for t in base],[t['flow'] for t in r])
            for row in base+r:
                self.assertLessEqual(row['A']['take']+row['B']['take'],row['flow'])
                for k in ('A','B','shen'):
                    account = row[k]
                    self.assertEqual(account['gross'],account['net']+account['loss'])
                    self.assertGreaterEqual(min(account.values()),0)
            self.assertTrue(all(not z[k]['loss'] for z in base for k in ('A','B','shen')))
            peak = r[18]
            self.assertEqual([peak[k]['loss'] for k in ('A','B','shen')],[84,132,5])
            self.assertEqual(peak['B']['store'],0)
            self.assertGreater(base[18]['B']['store'],peak['B']['store'])
            self.assertEqual(peak['shen']['store'],base[18]['shen']['store']-8)
            self.assertEqual(peak['shen']['ate'],peak['shen']['need'])
        self.assertEqual([d['1-30'][0][v]['take']-d['1-40'][0][v]['take'] for v in PLOTS],[-10,10])

    def test_replay_first_last_every_history(self):
        with patch.object(V,'flood',side_effect=AssertionError('second flood')):
            for flood in (False,True):
                for gate in GATES:
                    a = run(flood,gate,19)
                    saved = json.loads(json.dumps(a.save()))
                    b = Trial.restore(flood,gate,saved)
                    for turn in (1,19,18):
                        replay = b.send(b.event(turn))
                        self.assertEqual(a.rows[turn-1],replay)
                        replay['B']['store'] += 999
                    self.assertEqual(b.save(),saved)
                    for turn in range(20,37):
                        b.send(b.event(turn))
                    self.assertEqual(b.save(),run(flood,gate,36).save())

    def test_conflicts_fail_before_mutation(self):
        g = run()
        receipt = g.save()
        for scenario in ((False,40),(True,30)):
            with self.assertRaises(V.Rejected):
                Trial.restore(*scenario,receipt)
        with self.assertRaises(V.Rejected):
            Trial.restore(True,40,{**receipt,'digest':'0'*64})
        for event in (g.event(21),{**g.event(19),'flow':0},Trial(False,40).event(20),
                      {**g.event(20),'turn':True},{**g.event(20),'extra':1}):
            with self.assertRaises(V.Rejected):
                g.send(event)
        with patch.object(V,'check',side_effect=V.Rejected('fault at closure')):
            with self.assertRaises(V.Rejected):
                g.send(g.event(20))
        self.assertEqual(g.save(),receipt)

    def test_public_projection(self):
        data = render()
        self.assertEqual(data.encode(),OUT.read_bytes())
        for k in ('"people"','"flags"','"seed"','"world"','"mem"','"acc"'):
            self.assertNotIn(k,data)
