import sqlite3, tempfile, unittest
from contextlib import closing
from src.m0 import Rejected
from src.physical_durable_candidate import World
from src.streaming_history_candidate import StreamingWorld, compare_outbox
from tools.experiment_m0r175_history import make_history, science
from tools.experiment_m0r166_physical_durable import dump, case

class HistoryTests(unittest.TestCase):
    def test_actual_recovery_and_long_histories(self):
        r=science()
        self.assertEqual([x['commits'] for x in r['records']],[2,9,33,65])
        self.assertEqual((len(r['process_exits']),r['corruption_rejected'],r['command_rejected'],r['retries']),(8,64,32,24))
    def test_empty_history(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,_=case(0);p=d+'/empty';w=StreamingWorld(p,c,s)
            self.assertEqual(w.verify(),s);self.assertEqual(w.checkpoint(),w._head()[1]);w.close()
            w=World(p,c,s);self.assertEqual(w.verify(),s);w.close()
    def test_streaming_equality_controls(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.executescript('CREATE TABLE journal(seq INTEGER PRIMARY KEY,receipt TEXT); CREATE TABLE outbox(seq INTEGER PRIMARY KEY,receipt TEXT);')
            compare_outbox(db)
            db.execute("INSERT INTO journal VALUES(1,'a'),(2,'b'),(3,'c')")
            for sql in ["INSERT INTO outbox VALUES(1,'a'),(2,'b')","INSERT INTO outbox VALUES(1,'a'),(2,'b'),(3,'C')","INSERT INTO outbox VALUES(1,'a'),(2,'b'),(3,'c'),(4,'d')","INSERT INTO outbox VALUES(1,'a'),(2,NULL),(3,'c')","INSERT INTO outbox VALUES(1,'a'),(3,'c')"]:
                db.execute('DELETE FROM outbox');db.execute(sql)
                with self.assertRaises(Rejected):compare_outbox(db)
            db.execute('DELETE FROM outbox');db.execute('INSERT INTO outbox SELECT * FROM journal');compare_outbox(db)
    def test_unchanged_schema_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=d+'/db';c,s,final,_,_,rows=make_history(p,0,3,StreamingWorld)
            w=World(p,c,s);self.assertEqual(w.verify(),final);self.assertEqual(dump(w),rows);w.close()
