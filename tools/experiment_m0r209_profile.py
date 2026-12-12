"""Exclusive wall times for M208, including full independent and native checks."""
import json
import platform
import sqlite3
from contextlib import ExitStack
from unittest.mock import patch
from src import physical_durable_candidate as durable
from src.streaming_history_candidate import StreamingWorld
from tools import experiment_m0r172_geometry as geometry
from tools import experiment_m0r208_integrated as workflow
from tools.experiment_m0r201_profile import Meter


def one(count):
    meter = Meter()
    original = sqlite3.connect

    class Cursor(sqlite3.Cursor):
        __next__ = meter.wrap('sqlite.read',sqlite3.Cursor.__next__)
        fetchone = meter.wrap('sqlite.read',sqlite3.Cursor.fetchone)
        close = meter.wrap('sqlite.close',sqlite3.Cursor.close)

    class DB(sqlite3.Connection):
        def execute(self, sql, *args):
            op = sql.split(None,1)[0].upper()
            phase = {'SELECT':'read', 'INSERT':'write', 'UPDATE':'write',
                     'BEGIN':'begin', 'PRAGMA':'setup','CREATE':'setup'}[op]
            return meter.wrap('sqlite.'+phase,self.cursor(factory=Cursor).execute)(sql,*args)
        close = meter.wrap('sqlite.close',sqlite3.Connection.close)
        commit = meter.wrap('sqlite.commit',sqlite3.Connection.commit)
        rollback = meter.wrap('sqlite.rollback',sqlite3.Connection.rollback)

    def connect(*args, **kwargs):
        return original(*args, factory=DB, **kwargs)

    def instrument(fn, label):
        def measured(*args, **kwargs):
            phase = next(k for k in reversed(meter.stack) if k in (
                'execute','checkpoint','capture1','capture2','open'))
            return meter.wrap(phase+'.'+label,fn)(*args,**kwargs)
        return measured

    with ExitStack() as stack:
        stack.enter_context(patch.object(sqlite3,'connect',meter.wrap('sqlite.connect',connect)))
        for obj, name, label in (

            (durable.World,'__init__','open'),
            (durable.World,'execute','execute'),
            (durable.World,'checkpoint','checkpoint'),
            (geometry,'independent_native','independent'),
            (geometry,'capture','capture1'),
            (workflow,'capture_streaming','capture2'),
            (workflow,'render','render'),
            (workflow,'unchanged','reopen_audit')):
            stack.enter_context(patch.object(obj,name,meter.wrap(label,getattr(obj,name))))
        for obj, name, label in (
            (durable.World,'_verify','verify'),(StreamingWorld,'_verify','verify'),
            (durable.World,'_advance','transition'),
            (durable,'water_step','water'),(durable,'bio_step','biomass')):
            stack.enter_context(patch.object(obj,name,instrument(getattr(obj,name),label)))
        out, _ = meter.wrap('workflow', workflow.run)(count,'joined')
    assert sum(meter.exclusive.values()) == meter.inclusive['workflow']
    assert min(meter.exclusive.values()) >= 0 and meter.calls['sqlite.commit'] == 6*count, (meter.calls, meter.exclusive)
    for name, times in [('execute',2),('checkpoint',3),('capture1',2),('capture2',2),('open',2)]:
        assert meter.calls[name+'.transition'] == count*times
        assert meter.calls[name+'.water'] + meter.calls[name+'.biomass'] == count*times
    assert out == workflow.run(count, 'joined', verify=True)[0]
    return dict(domains=count, output_sha256=list(map(workflow.sha,out)), calls=meter.calls,
                exclusive_ns=meter.exclusive, inclusive_ns=meter.inclusive)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    print(json.dumps(dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,
                          profiles=[one(n) for n in (4,8)]),sort_keys=True))
