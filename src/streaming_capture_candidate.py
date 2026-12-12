"""M185 opt-in fresh read-only capture; full native prefix, no live cache."""
import hashlib
import json, sqlite3
from pathlib import Path
from src.m0 import canonical, digest
from src.natural import need
from src.physical_durable_candidate import TABLES
from src.streaming_history_candidate import StreamingWorld
from src.committed_map_candidate import Captured, snapshot
from src.aquifer_river_interface import Contact
from src.local_domain_candidate import packet

def _canonical_pin(text):
    """Only for locally emitted canonical JSON or a byte-equal verified receipt."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def capture_streaming(path,contact,genesis,expected_head,*,canonical_wire=False):
    """M201 opt-in for native string-keyed JSON. Always replay in this transaction."""
    need(type(canonical_wire) is bool, 'wire mode')
    need(type(contact) is Contact and type(genesis) is dict and set(genesis)=={'contact','state'},'genesis schema')
    need(canonical(genesis['contact'])==canonical(contact.identity),'genesis contact')
    packet(contact.runoff.land,genesis['state']['land'])
    w=StreamingWorld.__new__(StreamingWorld);w.contact=contact;w.genesis=canonical(genesis)
    w.identity=digest(['physical-durable-v1',contact.identity,w.genesis])
    w.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None)
    try:
        w.db.execute('PRAGMA query_only=ON');w.db.execute('BEGIN')
        need({r[0] for r in w.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}==TABLES,'schema')
        final=w._verify();need(digest(final)==expected_head,'stale head')
        snapshots=[snapshot(genesis,0,False)];timeline=[]
        for seq,raw in w.db.execute('SELECT seq,receipt FROM journal ORDER BY seq'):
            r=json.loads(raw);s=r['native']['state'];snapshots.append(snapshot(s,seq,r['terminal']))
            # _verify compared this exact row to the regenerated native receipt.
            receipt_pin = _canonical_pin(raw) if canonical_wire else digest(r)
            for k,(a,b,v,z) in enumerate(r['native']['stages']):
                timeline.append(dict(seq=seq,stage=k+1,start_tick=a,end_tick=b,start_version=v,end_version=z,receipt_pin=receipt_pin,kind='INTERVAL_EVIDENCE_NOT_SNAPSHOT'))
        need(snapshots[-1]['pin']==expected_head,'head projection')
        b=contact.runoff;edges=[['river/inlet','river/mouth','declared_route'],['land/surface','river/inlet','prescribed_runoff']]
        edges += [['land/'+k,'river/inlet','bidirectional_contact'] for k,on in zip(('A','B'),contact.enabled) if on]
        if b.boundary=='SEA_OUTLET':edges.append(['river/mouth','ocean/upper','declared_outlet'])
        p=canonical(dict(identity=w.identity,head=expected_head,domain=b.land.domain.identity,area_mm2=b.land.domain.area_mm2,geometry=None,boundary=b.boundary,contacts=contact.identity['contacts'],edges=edges,snapshots=snapshots,timeline=timeline,scope='TRUSTED_LOCAL_COMMITTED_TOPOLOGY_NOT_TERRAIN'))
        return Captured(p, _canonical_pin(p) if canonical_wire else digest(json.loads(p)))
    finally:w.db.close()
