"""Run the existing M0R30 experiment in a temporary world and write map frames. Never opens a user world."""
import argparse, json, tempfile
from pathlib import Path
from src import map_frame_export_candidate as x, micro_world_map as m, m0_v19 as rt
from src.m0 import digest
from tools.experiment_m0r30 import run


def frames():
    with tempfile.TemporaryDirectory() as root:
        r = run(root, False)
    ident = rt.identity('natural'); base = r['base']; h = digest(base); flux = {v['version']: v for v in r['views']}
    view = lambda s: m.project(s, ident, digest(s), baseline=base, baseline_hash=h)
    return [x.frame(view(s), flux=flux.get(s['version'])) for s in [base] + [q['snapshot'] for q in r['raw']]]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--full', type=Path); p.add_argument('--page', type=Path); a = p.parse_args()
    fs = frames(); dump = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n'
    if a.full: a.full.write_text(dump(dict(format='map-frame-bundle-v1', frames=fs)), encoding='utf-8')
    if a.page: a.page.write_text(dump([x.compact(f) for f in fs]), encoding='utf-8')
    print(json.dumps([dict(version=f['version'], tick_ns=f['tick_ns'], state_hash=f['source']['state_hash'], frame_hash=digest(f)) for f in fs], indent=1))
