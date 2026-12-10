import json,unittest
from pathlib import Path
from tools.experiment_m0r81_thacker import masks,trial,branch_compare,assess
class Trace(unittest.TestCase):
    def test_dry_masks(self):
        self.assertEqual(masks(((0.,0.,0.),)*4,(0.,)*4,2),(15,0,15,0))
    def test_flat_wet(self):
        self.assertEqual(masks(((1.,0.,0.),)*4,(0.,)*4,2),(0,0,0,0))
    def test_trace_original(self):
        r=trial(64);old=json.loads(Path('evidence/m0r80_raw/thacker.json').read_text())['temporal'][0]
        self.assertEqual(json.dumps([x['states'] for x in r['rows']]),json.dumps([x['states'] for x in old['rows']]))
        self.assertEqual(len(r['history']),128)
        self.assertEqual(branch_compare(r,r)['cell_axis_differences'],0)
    def test_reference_archive(self):
        root=Path('evidence/m0r81_raw');runs={n:json.loads((root/f'{n}.json').read_text()) for n in (64,128,256,512,1024,2048)}
        s=assess(runs,json.loads(Path('evidence/m0r80_raw/thacker.json').read_text()));self.assertEqual(s,json.loads((root/'summary.json').read_text()));self.assertFalse(any(v['pass_original_gate'] for v in s['reference_tests'].values()))
