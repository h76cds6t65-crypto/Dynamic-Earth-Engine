"""Offline, diagnostic-only test. No production world or player data are read."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
ENGINE = "6d31221bfcb2c6d7d4821d5522d15a5c3212c1c0"
SEA = "5dded5572f0ed036bef13e3819591454ab6727f2"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def diagnostic(engine):
    sys.path[:0] = [str(ROOT), str(engine.resolve())]
    from src import map_frame_export_candidate as x
    from src.m0 import digest, Rejected
    from tools.experiment_m0r37_timeline import fixture
    from tools.export_map_frames import frames
    full = frames()
    raw = json.dumps([x.compact(f) for f in full], ensure_ascii=False, sort_keys=True,
                     separators=(',', ':')).encode() + b'\n'
    check(raw == (ROOT / 'page/engine.json').read_bytes(), 'compact frame bytes differ')
    check(len(full) == 15, 'frame count')
    with tempfile.TemporaryDirectory() as temp:
        history, views, _ = fixture(Path(temp) / 'isolated.sqlite', reopen=True)
        line = x.timeline(history)
        check(line['forecast'] is None, 'forecast in actual time axis')
        check(line['audience'] == 'privileged-diagnostic', 'audience')
        for i, (f, view) in enumerate(zip(full, views, strict=True)):
            check(f['version'] == i and f['source']['state_hash'] == digest(history.snapshot(i))
                  and f['source']['view_hash'] == digest(view), 'identity mismatch')
            check(f['ledger']['water_residual_ng'] == f['ledger']['solid_residual_ng'] == '0',
                  'imbalance in M0 fixture')
        before = [digest(history.snapshot(i)) for i in range(history.count)]
        times = [0, 1, 249999999, 250000000, 999999999, 1000000000, 1000000001, 3000000000]
        rng = random.Random(265)
        times.extend(rng.randrange(3000000001) for _ in range(1000))
        expected = [history.version_at(t) for t in times]
        check([x.stop_at(line, t) for t in times] == expected, 'exporter time mismatch')
        result = subprocess.run(['node', str(ROOT / 'audit/timeline.mjs')], text=True, check=True,
                                capture_output=True, input=json.dumps([line, list(map(str,times))]))
        check(json.loads(result.stdout) == expected, 'JS time mismatch')
        for call in (lambda: x.frame(views[0], audience='player'),
                     lambda: x.timeline(history, audience='player'),
                     lambda: x.stop_at(line, -1),
                     lambda: x.stop_at(line, 3000000001)):
            try:
                call()
            except Rejected:
                continue
            raise ValueError('diagnostic boundary failed')
        check(before == [digest(history.snapshot(i)) for i in range(history.count)], 'read changed state')
    return dict(reference=ENGINE, test_scope='M0R30 / schema19, synthetic, no UI', frames=len(full),
                frames_with_interval_flux=sum(f['flux'] is not None for f in full),
                cells_per_frame=len(full[0]['ids']), side_mm=full[0]['grid']['side_mm'],
                compact_bytes=len(raw), compact_sha256=hashlib.sha256(raw).hexdigest(),
                reloaded_state_and_view_hashes='MATCH', time_queries=len(times),
                time_mismatches=0, version_at_zero=expected[0], version_at_1s=expected[5],
                player_and_range_rejections=4, admission='NOT_ADMITTED')


def sea_scope(source):
    # Published run summaries, not a database replay. Never fabricate cell fields.
    report = json.loads(source.read_bytes())
    check(report['formal']=='NOT_ADMITTED', 'reassess formal scope')
    rows = {}
    for key, run in report['runs'].items():
        proof = run['verification']
        cells = run.get('cells',run.get('final_cells'))
        check(proof['records_including_genesis']==1+proof['stored_ms']+proof['remaps'],
              'unexpected event cadence')
        check(not set(('ids','fields','grid')).issubset(run),'reassess supplied geometry')
        rows[key] = dict(cells=cells,ms=proof['stored_ms'],remaps=proof['remaps'],
                         records=proof['records_including_genesis'])
    return dict(reference=SEA, input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                summary_only=rows, usable_as_map_frames=False, database_replay='NOT_RUN')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine',type=Path,help='M0R265 repository root, pinned in the review')
    parser.add_argument('--sea',type=Path,help='I73 integration/i73/sea_results.json')
    args=parser.parse_args()
    data={'diagnostic':diagnostic(args.engine)}
    if args.sea:
        data['sea']=sea_scope(args.sea)
    print(json.dumps(data, indent=2))
