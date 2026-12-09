from dataclasses import asdict
import json
from test_m0r_swe_topography import lake
from src.swe_topography_candidate import run

if __name__ == '__main__':
    cases=dict(wet=lake(1.),partial=lake(.5),dry=lake(-.5),dynamic=run((0.,0.,.125,.125),(1.,1.,0.,0.),(0.,)*4,.25,.2))
    print(json.dumps({k:asdict(v) for k,v in cases.items()},sort_keys=True,separators=(',',':')))
