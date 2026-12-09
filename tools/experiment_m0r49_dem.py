import json
from dataclasses import asdict
from test_m0r_dem_intake import manifest, RAW
from src.dem_intake_candidate import intake

if __name__ == '__main__':
    m=manifest(); t=intake(m,RAW)
    print(json.dumps(dict(manifest=asdict(m),csv=RAW.decode('ascii'),values=t.values,summary=t.summary(),
          centers_deg=[[list(map(str,m.center(r,c))) for c in range(m.cols)] for r in range(m.rows)]),sort_keys=True,separators=(',',':')))
