"""Fail early on a runtime that diverges from the pinned R8 journal."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_rebuild import pins
from m1_coast_transport import Transport

# Exact R8 chain at 50 ms, includes all 7 commands. The writer is never opened.
EXPECTED = {
    1: '10fb14bb0f8f574595f545803224e5b2ca614df008cb3eabe3c62f46be99295d',
    2: '4367dccc9c378e55f847042a446efb7005c584620b54ec584310dd5b35b55435',
    4: '291bf5196f14b7ba3603882f3db22cc3f2588bf076bbc223e403f878843f5d21',
}


def verify_source(root):
    import hashlib
    for row in pins()['rows']:
        f = row['factor']
        p = (root/f'f{f}.sqlite').resolve()
        with p.open('rb') as stream:
            d.need(hashlib.file_digest(stream, 'sha256').hexdigest() == row['db_sha256'],
                   'R8 database pin')
        db = sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1', uri=True)
        try:
            chain, = db.execute('SELECT chain FROM journal21 WHERE version=7').fetchone()
            d.need(chain == EXPECTED[f], 'R8 50 ms chain')
        finally:
            db.close()


def check():
    pins()
    outcomes = []
    for f, expected in EXPECTED.items():
        state = d.genesis(f)
        chain = d.ZERO
        with Transport():
            commands = [d.command(f, f'sea-{k}', n, 'sea_level', level_mm=k)
                        for n, k in enumerate((5000, 0))]
            commands.extend(d.command(f, f'step-{t}', n+2, 'step', to=t)
                            for n, t in enumerate(range(10**7, 50000001, 10**7)))
            for command in commands:
                state, receipt = d.apply('coordinator', command, state, f)
                chain = digest([chain, 'coordinator', command, receipt])
        outcomes.append(dict(factor=f, chain=chain, state_hash=digest(state),
                             compatible=expected == chain and state['tick'] == 50_000_000))
    return dict(python=sys.version.split()[0], node=subprocess.check_output(
                    ['node', '--version'], text=True).strip(), grids=outcomes,
                compatible=all(x['compatible'] for x in outcomes))


if __name__ == '__main__':
    if len(sys.argv) == 2:
        verify_source(Path(sys.argv[1]))
    out = check()
    print(json.dumps(out, sort_keys=True))
    if not out['compatible']:
        raise SystemExit('Incompatible command chain. Reproduce with Node 22.23.5 before continuing.')
