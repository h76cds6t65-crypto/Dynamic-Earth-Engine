"""Run disjoint suites individually: python -m tools.test_m2b [1|2|3]."""
import unittest, pathlib, sys
files=sorted(p.name for p in pathlib.Path('tests').glob('test*.py') if p.name!='test_m2b_logistics.py')
groups=[files[:8],files[8:],['test_m2b_logistics.py']]
if __name__=='__main__':
    ids=[int(sys.argv[1])-1] if len(sys.argv)>1 else range(3)
    for i in ids:
        suite=unittest.TestSuite(unittest.defaultTestLoader.discover('tests',pattern=f) for f in groups[i]);r=unittest.TextTestRunner(verbosity=2).run(suite)
        if not r.wasSuccessful():raise SystemExit(1)
