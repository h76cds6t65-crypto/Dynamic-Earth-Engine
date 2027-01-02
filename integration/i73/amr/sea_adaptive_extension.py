# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Rebuild a pinned control to 50 ms, reopen at that head, extend only the isolated case."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

from sea_adaptive_cycle import Adaptive, Bridge, NS, SeaFront, batch, check, need

EXPECTED = (53, 3, 50*NS, 'a5d059fb55a88f17cb70527690d19426cb21b5b7e30dd3e125b3d0c065d1f298')


class Extended(Adaptive):
    end = 128*NS


def run(root):
    model = Adaptive(root, cached=True)
    from session_ledger import SessionLedger
    from src.r02_epoch_ledger import Ledger, token
    with TemporaryDirectory() as folder, Bridge(root).installed():
        path = Path(folder)/'control.sqlite'
        with closing(SessionLedger(path,model.initial,model)) as db:
            need(batch(db,token(db.genesis()),50) == EXPECTED, '50 ms mismatch')
        resumed = Extended(root,cached=True)
        with closing(SessionLedger(path,resumed.initial,resumed)) as db:
            head = batch(db,EXPECTED,40)
            head = batch(db,head,38)
        need(path.stat().st_size < 100_000_000, 'disk budget')
        fresh = Extended(root)
        with closing(Ledger(path,fresh.initial,fresh)) as db:
            need(db.db.execute('pragma integrity_check').fetchall()==[('ok',)], 'SQLite')
            db.verify(head)
            result = check(fresh,db,head,SeaFront(root,1))
            return dict(result, resume_at=EXPECTED, uncached_replay='PASS')


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True,allow_nan=False))
