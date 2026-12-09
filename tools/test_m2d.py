"""Disjoint historical and new suites; python -m tools.test_m2d 1..4."""
import unittest,sys
from pathlib import Path
files=sorted(p.name for p in Path('tests').glob('test*.py') if p.name!='test_m2d_land.py')
groups=[files[:10],files[10:15],files[15:],['test_m2d_land.py']]
if __name__=='__main__':
    for i in ([int(sys.argv[1])-1] if len(sys.argv)>1 else range(4)):
        print('GROUP',i+1,groups[i],flush=True)
        r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(unittest.defaultTestLoader.discover('tests',pattern=f) for f in groups[i]));
        if not r.wasSuccessful():raise SystemExit(1)
