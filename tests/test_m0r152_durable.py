import tempfile,unittest
from pathlib import Path
from src.m0 import Rejected
from src.natural_durable_candidate import World
from tools.experiment_m0r152_durable import setup,science

class NaturalDurable(unittest.TestCase):
    def test_process_exit(self):
        r=science();self.assertEqual(len(r['cases']),4)
        for c in r['cases']:self.assertEqual(c['exit_codes'],[81,82]);self.assertEqual(len(c['corrupt_rejected']),4)
    def test_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'world.db';reg,g,_=setup(152);World(p,reg,g).close();reg,g,_=setup(153)
            with self.assertRaises(Rejected):World(p,reg,g)
    def test_rejection_no_change(self):
        reg,g,rows=setup(152);w=World(':memory:',reg,g);self.addCleanup(w.close)
        c,r,s=rows[0];self.assertEqual(w.execute(c),r);self.assertEqual(w.checkpoint(),w.checkpoint())
        for bad in (dict(c,end=0),dict(c,id='other'),dict(rows[1][0],packets=[dict(rows[1][0]['packets'][0],source_owner='MAP')])):
            with self.assertRaises(Rejected):w.execute(bad)
        self.assertEqual(w.verify(),s)
