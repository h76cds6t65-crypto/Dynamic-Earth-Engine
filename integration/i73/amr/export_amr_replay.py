# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Public synthetic geometry, event order and depths only. No input DB or user file."""
from contextlib import closing
from fractions import Fraction as F
import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from amr_transport import layout, prepare, Trial, need, MODEL
from e018_reference import C
from run_amr_transport import sequence, first_release, continue_batch

HEAD = (21, 5, 32_000_000, 'ebbde544e60d23260a3db384177d88cf6662ac10967fa19a6bec1de93915ebb2')


def replay():
    from src.r02_epoch_ledger import Ledger, token
    from src.mixed_mesh_candidate import multistrip_cells
    model = Trial(2, 1, True)
    frames, polygons = [], {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'strip.sqlite'
        with closing(Ledger(path, model.initial, model)) as db:
            opening = db.genesis()
            chain = [token(opening), *(k for k, _ in sequence(db, opening))]
            head = first_release(db, model)
        with closing(Ledger(path, model.initial, model)) as db:
            need(continue_batch(db, head, chain) == HEAD, 'unrecognized synthetic run')
            db.verify(HEAD)
            for raw, in db.db.execute('SELECT body FROM epoch_events ORDER BY seq'):
                e = json.loads(raw)
                s = e['state']
                g = layout(2, tuple(s['columns']))
                x = g.model.validate(s['core'])[0]
                cells = multistrip_cells(2, 8, 500, g.mask)
                need(tuple(cells) == g.mesh.keys and sum(a[0] for a in x) == 2, 'snapshot')
                z = []
                for k, area, stock in zip(g.mesh.keys, g.mesh.areas, x, strict=True):
                    # Coordinates in east/south mm. Remove collinear coarse hanging
                    # nodes for display only. Use the original T01 triangle order.
                    owner, poly = cells[k]
                    if k == owner:
                        poly = multistrip_cells(2, 8, 500, set())[owner][1]
                    need(all(u % 2 == v % 2 == 0 for u,v in poly), 'millimetre grid')
                    vertices = [[u//2, -v//2] for u,v in poly]
                    need(polygons.setdefault(k, vertices) == vertices, 'moving key')
                    depth = float(stock[0]/F(area))
                    need(isfinite(depth) and bool(depth) == bool(stock[0]), 'depth range')
                    z.append(depth)
                frames.append(dict(seq=e['seq'], tick_ns=e['tick'], epoch=e['epoch'],
                                   ritter_front_mm=2000+2*C*e['tick']/1e6,
                                   action='initial' if not e['receipt'] else e['receipt']['action'],
                                   columns=s['columns'], depth_m=z))
    return dict(model=MODEL, scale=2, direction=1, head=HEAD,
                shapes_mm=polygons, frames=frames)


if __name__ == '__main__':
    prepare()
    print(json.dumps(replay(), separators=(',', ':'), sort_keys=True, allow_nan=False))
