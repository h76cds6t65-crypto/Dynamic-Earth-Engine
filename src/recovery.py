"""Explicit offline recovery to a new DB; never activate two copies of a world."""
import json, os, pathlib, sqlite3, tempfile
from src.m0_v2 import World, connect, tx, calculate, genesis, Rejected, canonical, digest

def recover_copy(source,destination):
    src=pathlib.Path(source).resolve(strict=True); dst=pathlib.Path(destination).absolute()
    if dst.exists() or dst.is_symlink(): raise FileExistsError(dst)
    fd,rawpath=tempfile.mkstemp(prefix='.recover-',suffix='.db',dir=dst.parent)
    os.close(fd); temp=pathlib.Path(rawpath)
    try:
        original=sqlite3.connect(src.as_uri()+'?mode=ro',uri=True)
        db=connect(temp)
        try:
            original.backup(db)
            with tx(db):
                row=db.execute('SELECT version,state,hash FROM checkpoints ORDER BY version DESC LIMIT 1').fetchone()
                state=genesis()
                if row:
                    state=json.loads(row[1])
                    if row[0]!=state['version'] or row[1]!=canonical(state) or row[2]!=digest(state): raise Rejected('bad recovery checkpoint')
                for v,actor,payload in db.execute('SELECT version,actor,payload FROM events WHERE version>? ORDER BY version',(state['version'],)):
                    state,_=calculate(actor,json.loads(payload),state)
                    if state['version']!=v: raise Rejected('recovery journal discontinuity')
                db.execute('DELETE FROM stock')
                db.executemany('INSERT INTO stock VALUES(?,?)',state['stock'].items())
                db.execute('UPDATE meta2 SET tick=?,version=? WHERE id=1',(str(state['tick']),state['version']))
        finally:
            db.close(); original.close()
        verified=World(temp)
        try:
            result=verified.verify()
        finally: verified.close()
        # Hard-link fails rather than overwrites if another destination appeared.
        os.link(temp,dst)
        return result
    finally:
        temp.unlink(missing_ok=True)
