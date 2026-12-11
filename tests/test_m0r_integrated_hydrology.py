import copy, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from src.integrated_hydrology_observation import integrate
from tools.experiment_m0r105_observation import load
class IntegratedHydrology(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s,cls.t,cls.w=load()
    def test_equal_and_support(self):
        a=integrate(self.s,self.t,self.w,indexed=False); b=integrate(self.s,self.t,self.w,indexed=True)
        self.assertEqual(a,b); self.assertEqual(len(b['snapshots']),15); self.assertEqual(len(b['transitions']),14)
        self.assertEqual(sum(len(x['native']) for x in b['transitions']),40)
        self.assertEqual([(x['before_version'],x['after_version'],x['start_ns']) for x in b['transitions'] if x['interval'] is None],[(0,1,0),(5,6,1000000000)])
        self.assertEqual(b['flow_peak']['windows_ns'],[[2875000000,3000000000]])
        self.assertEqual([x['peak_sampled_area_mm2'] for x in b['area_peaks']],[21000000,7000000,7000000,7000000])
        for s in b['snapshots']:
            for g in s['thresholds']:
                self.assertEqual(g['areas_mm2']['newly_wet'],g['newly_wet_current_sea_mm2']+g['newly_wet_current_nonsea_mm2'])
                self.assertEqual(set(g['cells']['newly_wet']),set(g['newly_wet_current_sea_cells'])|set(g['newly_wet_current_nonsea_cells']))
    def reject_w(self, change):
        w=copy.deepcopy(self.w); change(w)
        with self.assertRaises(ValueError): integrate(self.s,self.t,w)
    def reject_t(self, change):
        t=copy.deepcopy(self.t); change(t)
        with self.assertRaises(ValueError): integrate(self.s,t,self.w)
    def test_source_and_digest(self):
        self.reject_w(lambda w:w.update(source_sha256='0'*64))
        with TemporaryDirectory() as d:
            Path(d,'M0R30-source.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'artifact digest'): load(Path(d))
    def test_snapshot_order_missing_duplicate(self):
        self.reject_w(lambda w:w['records'].pop())
        self.reject_w(lambda w:w['records'].__setitem__(1,w['records'][0]))
        self.reject_w(lambda w:w['records'][0].update(source_hash='0'*64))
        self.reject_w(lambda w:w['records'].__setitem__(slice(0,2),w['records'][0:2][::-1]))
    def test_footprint_contract(self):
        self.reject_w(lambda w:w['thresholds_mm'].__setitem__(1,2))
        self.reject_w(lambda w:w['records'][0]['thresholds'][0]['all_wet'].update(area_mm2=1))
        self.reject_w(lambda w:w['records'][0]['thresholds'][0]['all_wet']['cells'].append('invalid'))
        self.reject_w(lambda w:w['summary'][0]['newly_wet'].update(peak_area_mm2=1))
    def test_transect_support_and_values(self):
        self.reject_t(lambda t:t['native']['samples'][0].update(end_ns=1))
        self.reject_t(lambda t:t['native']['samples'][0]['water_ng'].__setitem__(0,-1))
        self.reject_t(lambda t:t['native'].update(peak_windows_ns=[]))
        self.reject_t(lambda t:t.update(water_density_kg_m3=999))
        self.reject_t(lambda t:t['shore_commands'].reverse())
    def test_same_tick_event_order(self):
        self.reject_w(lambda w:w['sea_level_events'].reverse())
        self.reject_w(lambda w:w['sea_level_events'][0].update(after_version=0))
    def test_receipt_binding(self):
        s=copy.deepcopy(self.s); s['raw'][0]['receipt']['state_hash']='0'*64
        with self.assertRaisesRegex(ValueError,'receipt/version'): integrate(s,self.t,self.w)
