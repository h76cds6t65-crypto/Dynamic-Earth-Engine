"""Disjoint regression groups; python -m tools.test_m2c 1 (or 2, 3, 4)."""
import unittest,pathlib,sys
files=sorted(p.name for p in pathlib.Path('tests').glob('test*.py') if p.name not in ('test_m2b_logistics.py','test_m2c_health.py'))
groups=[files[:8],files[8:],['test_m2b_logistics.py'],['test_m2c_health.py']]
if __name__=='__main__':
    for i in ([int(sys.argv[1])-1] if len(sys.argv)>1 else range(4)):
        suite=unittest.TestSuite(unittest.defaultTestLoader.discover('tests',pattern=f) for f in groups[i]);r=unittest.TextTestRunner(verbosity=2).run(suite)
        if not r.wasSuccessful():raise SystemExit(1)
