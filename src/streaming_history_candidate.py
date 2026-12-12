"""M175: exact full native replay, streaming outbox equality, trusted local only."""
import json
from itertools import zip_longest
from src.m0 import canonical, digest
from src.natural import need
from src.physical_durable_candidate import World


def compare_outbox(db):
    """Same ordered tuple comparison as M166, without two receipt lists."""
    missing = object()
    a = db.execute('SELECT seq,receipt FROM journal ORDER BY seq')
    b = db.execute('SELECT * FROM outbox ORDER BY seq')
    try:
        for x, y in zip_longest(a, b, fillvalue=missing):
            need(x == y, 'outbox')
    finally:
        a.close(); b.close()


class StreamingWorld(World):
    """Candidate only. No skipped prefix, no new checkpoint authority or schema."""
    def _verify(self):
        s = json.loads(self.genesis); seq = 0; terminal = 0
        cps = dict(self.db.execute('SELECT * FROM checkpoint'))
        def check():
            if seq in cps:
                need(cps.pop(seq) == digest(s), 'checkpoint')
        check()
        for q,k,p,r,h in self.db.execute('SELECT * FROM journal ORDER BY seq'):
            cmd = json.loads(p); n,rr,end = self._advance(s,seq,terminal,cmd)
            need((q,k,p,r,h) == (seq+1,cmd['id'],canonical(cmd),rr,digest(n)), 'journal')
            s = n; seq = q; terminal = end; check()
        need(not cps and self._head() == (canonical(s),digest(s),seq,terminal), 'head/checkpoint')
        compare_outbox(self.db)
        return s
