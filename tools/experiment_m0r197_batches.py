"""Reproduce exact selected identities after a stop and partially corrupted log."""
from pathlib import Path
import json
import resource
import statistics
import sys
import tempfile
from tools.regression_batches import run, checked

NAMES = ['test_m0r'+s for s in ('131_vertical','132_atmosphere','133_gravity','135_support',
    '137_observation','140_dissolved','144_plate','155_estuary','169_nutrient',
    '179_deficit','190_enthalpy','192_basis')]


def execute(folder, names, workers, resume=False):
    r = run(Path.cwd(), folder, names, workers, resume)
    assert not r['problems'],r['problems']
    for k,v in r['modules'].items():
        checked((folder/v['log']).read_bytes(),v,r['input'],k)
    return r


def recovery():
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        partial = execute(root/'a',NAMES[:4],2)
        target = root/'a'/partial['modules'][NAMES[0]]['log']
        target.write_bytes(target.read_bytes()[:-4])
        (root/'a'/(NAMES[4]+'.incomplete.json.part')).write_bytes(b'{')
        resumed = execute(root/'a',NAMES,2,True)
        single = execute(root/'b',NAMES,1)
        assert resumed['reused'] == sorted(NAMES[1:4])
        assert single['identity_sha256'] == resumed['identity_sha256']
        assert single['input'] == resumed['input'] == partial['input']
        assert single['passed'] == resumed['passed']
        assert resumed['modules'][NAMES[0]]['log'] != target.name
        return dict(names=NAMES, identity=single['identity_sha256'], passed=single['passed'],
                    stopped_after=4, reused=resumed['reused'], damaged_reexecuted=NAMES[0],
                    executed_after_resume=len(NAMES)-len(resumed['reused']),
                    output_records=len(list((root/'a').glob('*.json'))))


def cost():
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        pairs = []
        identity = None
        for i in range(5):
            p = {}
            for workers in ((1,4) if i%2 == 0 else (4,1)):
                r = execute(root/str(i)/str(workers),NAMES,workers)
                identity = identity or r['identity_sha256']
                assert r['identity_sha256'] == identity and not r['reused']
                p[str(workers)] = r['wall_ns']
            pairs.append(p)
        ratios = [p['4']/p['1'] for p in pairs]
        med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
        return dict(median_ratio=med, faster_pairs=wins, pairs_ns=pairs,
                    parent_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    child_high_water_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                    adopted=med<=.95 and wins>=4)


if __name__ == '__main__':
    print(json.dumps(cost() if 'cost' in sys.argv else recovery(), sort_keys=True))
