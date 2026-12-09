"""Read-only schema19 recovery evidence helpers; not an authority or migration."""
from src.m0 import digest

def snapshot(world):
    state=world.verify()
    return dict(state=state,journal=list(world.db.execute('SELECT * FROM journal19 ORDER BY version')),outbox=list(world.db.execute('SELECT * FROM outbox19 ORDER BY version')),checkpoints=list(world.db.execute('SELECT * FROM checkpoint19 ORDER BY version')))

def outbox_equal_reference(db):
    return list(db.execute('SELECT version,receipt FROM journal19 ORDER BY version'))==list(db.execute('SELECT version,receipt FROM outbox19 ORDER BY version'))

def outbox_equal_sql(db):
    return db.execute('''SELECT 1 FROM journal19 j LEFT JOIN outbox19 o ON j.version=o.version WHERE o.version IS NULL OR j.receipt<>o.receipt UNION ALL SELECT 1 FROM outbox19 o LEFT JOIN journal19 j ON o.version=j.version WHERE j.version IS NULL LIMIT 1''').fetchone() is None

def fingerprints(world):
    return {k:digest(v) for k,v in snapshot(world).items()}
