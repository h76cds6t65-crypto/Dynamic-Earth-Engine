"""M249 integration and versioned regression for explicit SQLite closure."""
import tempfile, pathlib, unittest, sqlite3, gc, warnings
from contextlib import closing
from tools.experiment_m0r249_authority import fixture, proposals, negative_cases
from test_m0r_deep_frame import clock_trial, EPOCH

class AuthorityIntegration(unittest.TestCase):
    def test_native_competition(self):
        with tempfile.TemporaryDirectory() as d: x,s=fixture(d)
        self.assertEqual(x['rejections'],76)
        self.assertEqual(x['worlds'][0]['fingerprints'],x['worlds'][1]['fingerprints'])
        self.assertEqual(x['worlds'][0]['stock'],{'water':{'A':69980,'B':30020},'grain':{'A':11996,'B':8004}})
        self.assertEqual(x['worlds'][0]['journal_rows'],3)
        self.assertTrue(x['direct']['trusted_raw_accepts_without_adapter_metadata'])
        self.assertEqual(x['formal'],'NOT_RUN')
    def test_negative_set(self):
        cases=list(negative_cases(proposals(0,0,0)))
        self.assertEqual(len(cases),19);self.assertEqual(len({k for k,v in cases}),19)
    def test_sql_explicit_close(self):
        # Original test_m0r_deep_frame.py:58 uses transaction context only.
        # Preserve identical invalid-encoding assertions and close the handle explicitly.
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter('always',ResourceWarning)
            with tempfile.TemporaryDirectory() as td:
                path=pathlib.Path(td)/'time.db';clock_trial(path)
                with closing(sqlite3.connect(path)) as db, db:
                    for epoch,tick in [('UTC','0'*31),(EPOCH,'0'*30),(EPOCH,'9'*31),(EPOCH,'0'*30+'x')]:
                        with self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO events VALUES(?,?,?)',(epoch,tick,99))
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],6)
                with self.assertRaises(sqlite3.ProgrammingError):db.execute('SELECT 1')
                del db;gc.collect()
            self.assertFalse([w for w in seen if issubclass(w.category,ResourceWarning) and 'unclosed database' in str(w.message)])
