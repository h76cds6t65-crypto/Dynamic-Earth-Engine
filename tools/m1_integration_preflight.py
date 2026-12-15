"""Read-only pinned coastal checkpoint admission preflight; NOT physical replay."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

PINS = {
    1: ('15d2ffd952fbdb3bf6ada74f14920abe82d28262bd89a765d5111da92cac5936', 610000000, 63),
    2: ('5654cb23dcf9eb046e1c25a95efb4f14d348d559032213275412bc767850e191', 360000000, 38),
    4: ('972a23dd4b1659b0944d2f84e562d75efedcd51fa544c42651f1b0a5ce80178c', 250000000, 27),
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical(obj).encode('utf-8')).hexdigest()

def filehash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def audit(path, factor):
    pin, expected_tick, expected_version = PINS[factor]
    require(path.is_file() and not path.is_symlink(), 'database path')
    require(not any(Path(str(path)+s).exists() for s in ('-wal','-shm','-journal')), 'sidecar')
    require(filehash(path) == pin, 'opening database pin')
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)
    try:
        require(db.execute('PRAGMA integrity_check').fetchall() == [('ok',)], 'integrity')
        require(not db.execute('PRAGMA foreign_key_check').fetchall(), 'foreign keys')
        raw, head, ident = db.execute('SELECT state,chain,identity FROM state21').fetchone()
        state = json.loads(raw)
        require(raw == canonical(state) and ident == canonical(json.loads(ident)), 'state encoding')
        require(state['coast']['factor'] == factor, 'factor')
        chain, clock, steps, exported, count = '0'*64, 0, 0, 0, 0
        samples = {}
        for v, actor, key, p, r, h, out in db.execute('SELECT j.version,j.actor,j.key,j.payload,j.receipt,j.chain,o.receipt FROM journal21 j LEFT JOIN outbox21 o ON j.version=o.version ORDER BY j.version'):
            cmd, rec = json.loads(p), json.loads(r)
            count += 1
            require((v,key,p,r,out) == (count,cmd['key'],canonical(cmd),canonical(rec),r), 'journal/outbox')
            require(cmd['expected_version'] == v-1 and rec['version'] == v and rec['actor'] == actor and rec['key'] == key and rec['payload_hash'] == digest(cmd), 'receipt identity')
            chain = digest([chain,actor,cmd,rec])
            require(chain == h, 'chain')
            for e in rec['effects']:
                q = e['receipt']
                if e.get('kind') == 'sea_level':
                    exported += sum(x['solid_out_ng'] for x in q['rows'])
                else:
                    require(e['start'] == clock and e['end'] > clock, 'clock')
                    clock = e['end']
                    steps += 1
                    exported += sum(x['solid_out_ng'] for x in q['coast']['rows'])
                samples[clock] = exported
            require(rec['tick'] == clock, 'receipt clock')
        require((clock,count,chain,exported,rec['state_hash']) == (expected_tick,expected_version,head,state['coast']['solid_out'],digest(state)), 'head')
        require((state['tick'],state['version']) == (clock,count), 'state clock')
        require(db.execute('SELECT COUNT(*) FROM outbox21').fetchone() == (count,) and not db.execute('SELECT 1 FROM checkpoint21').fetchone(), 'inventory')
    finally:
        db.close()
    require(filehash(path) == pin, 'closing database pin')
    return dict(factor=factor, tick=clock, version=count, steps=steps, chain=chain, state_hash=digest(state), db_sha256=pin), samples

def main(root):
    pairs = [audit(root/f'f{f}.sqlite',f) for f in PINS]
    common = set.intersection(*(set(s) for _,s in pairs))
    require(bool(common), 'no common times')
    t = max(common)
    exports = [s[t] for _,s in pairs]
    return dict(scope='PINNED_STRUCTURAL_ONLY', rows=[r for r,_ in pairs], common_samples=len(common), common_tick=t, exports_ng=exports, strict_shrink=abs(exports[2]-exports[1])<abs(exports[1]-exports[0]), relative=abs(exports[2]-exports[1])/exports[2] if exports[2]>0 else None, full_1s_gate='NOT_EVALUATED', physics_replay='NOT_RUN')

if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, indent=2))
