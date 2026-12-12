"""M158 equal-output and negative controls for source-isolated diagnostic batching."""
import copy, unittest
from dataclasses import replace
from pathlib import Path
from src import map_snapshot_candidate as maps
from src.profile_workload_candidate import map_timeline
from tools.experiment_m0r157_timeline import archive_rows, oracle
from dataclasses import asdict

class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=archive_rows()
        cls.h=maps.load('114',Path('evidence/M0R114-evolution.json').read_bytes())
        cls.p=maps.load('125',Path('evidence/M0R125-subsurface.json').read_bytes())

    def test_same_complete_views_and_reference(self):
        a=map_timeline(self.rows,self.h,self.p,batched=False)
        b=map_timeline(reversed(self.rows),self.h,self.p,batched=True)
        self.assertEqual(a,b);self.assertEqual(len(b),6)
        for x in b:
            q=(('M114',maps.PINS['114'],x['stream'],'native-ns'),x['tick'])
            r=oracle(self.rows,[q])[0];v=[asdict(t) for t in r] if r is not None else None
            self.assertEqual(x['before'],v)
            self.assertEqual([i['records'] for i in x['views']],[v]*3)
            self.assertEqual(x['views'][0],x['views'][2]);self.assertNotEqual(x['views'][0],x['views'][1])

    def test_duplicate_and_bad_support_rejected(self):
        for bad in [self.rows+(self.rows[0],),(replace(self.rows[0],support='{}'),)+self.rows[1:]]:
            for mode in (False,True):
                with self.assertRaises(ValueError):map_timeline(bad,self.h,self.p,batched=mode)

    def test_stale_frame_rejected_and_missing_not_filled(self):
        h=copy.deepcopy(self.h)
        h['streams']['natural']['frames'][0]['map']['source_hash']='a'*64
        for mode in (False,True):
            with self.assertRaises(ValueError):map_timeline(self.rows,h,self.p,batched=mode)
        # Remove one source stream rather than substituting its records from the other.
        rows=tuple(r for r in self.rows if not (r.stream[0]=='M114' and r.stream[2]=='natural'))
        a=map_timeline(rows,self.h,self.p,batched=True)
        self.assertTrue(all(x['before'] is None for x in a if x['stream']=='natural'))
        self.assertTrue(all(x['before'] is not None for x in a if x['stream']=='civil'))
