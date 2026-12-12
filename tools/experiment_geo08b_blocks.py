"""Byte-exact, uncompressed GDF parser comparison. No file or archive cache."""
from hashlib import sha256
import gc
import json
import lzma
from pathlib import Path
import statistics
import time
import tracemalloc
import numpy as np
from src.earth_relief_candidate import ETOPO1_ICGEM as SPEC, parse, decode


def run():
    raw = Path('evidence/geo08b_raw/sources/etopo1.gdf.xz').read_bytes()
    reference = decode(raw, SPEC)
    assert np.array_equal(reference, decode(raw, SPEC, blocked=True))
    gdf = lzma.decompress(raw)
    assert sha256(gdf).hexdigest() == SPEC.gdf_sha256
    sig = sha256(reference).hexdigest()
    def compute(arm):
        return parse(gdf, SPEC, blocked=arm == 'block')
    pairs, peaks = [], {}
    for i in range(5):
        pair = {}
        for name in (('whole','block') if i%2 == 0 else ('block','whole')):
            gc.collect()
            start = time.perf_counter_ns()
            z = compute(name)
            pair[name] = time.perf_counter_ns()-start
            assert sha256(z).hexdigest() == sig
            del z
        pairs.append(pair)
    for name in ('whole','block'):
        gc.collect()
        tracemalloc.start()
        z = compute(name)
        peaks[name] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert sha256(z).hexdigest() == sig
        del z
    ratios = [p['block']/p['whole'] for p in pairs]
    med = statistics.median(ratios)
    wins = sum(r<1 for r in ratios)
    mem = peaks['block']/peaks['whole']
    return dict(grid_sha256_f64=sig, inputs=len(gdf), shape=reference.shape, pairs_ns=pairs,
                peak_bytes=peaks, median_ratio=med, wins=wins, peak_ratio=mem,
                eligible=med <= .95 and wins >= 4 and mem <= 1.05 or mem <= .75 and med <= 1.05)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('requires assertions')
    print(json.dumps(run(),sort_keys=True))
