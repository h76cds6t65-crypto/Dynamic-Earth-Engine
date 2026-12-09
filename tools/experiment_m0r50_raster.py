import json
from hashlib import sha256
from test_m0r_dem_raster import fixture, run

if __name__ == '__main__':
    raw=fixture(); t,csv=run(raw); w,sub=run(raw,1,1,1,2)
    print(json.dumps(dict(source='SYNTHETIC',raw_sha256=sha256(raw).hexdigest(),normalized_sha256=sha256(csv).hexdigest(),summary=t.summary(),window=w.summary(),window_center=[str(x) for x in w.manifest.center(0,0)],real_acquisition='BLOCKED_NETWORK'),sort_keys=True,separators=(',',':')))
