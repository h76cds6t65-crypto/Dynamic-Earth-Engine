# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Small delivery failure and vertical-connectivity controls."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from restore_sea import check_parts,unwrap,coverage,CODES
from sea_sections import slices
from range_sea import join


def pin(p):
    return dict(name=p.name,size_bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())


class TestSeaDelivery(unittest.TestCase):
    def manifest(self):
        worlds = {}
        for code in CODES:
            count = {'L4':672,'A1':816}.get(code,1000)
            head = [count,0,count*10**6,'test']
            w = {'windows' if code=='A1' else 'steps':count,'head':head}
            proof = dict(head=head,integrity='PASS',one_second=count==1000)
            if count<1000:
                proof.update(clock_and_stored_chain='PASS',rows=count+1,recovered_copy=True,
                             physics_replay='PENDING',admission='NOT_ADMITTED')
                w['status'] = 'RECOVERED_PENDING_FULL_REPLAY'
            else:
                proof['full_chain'] = 'PASS'
            worlds[code] = dict(world=w,proof=proof)
        return dict(format='i73-sea-recovery-v1',worlds=worlds,incomplete=['A1','L4'])

    def test_never_promote_checkpoint(self):
        doc = self.manifest()
        self.assertEqual(coverage(doc),{'A1','L4'})
        del doc['incomplete']
        with self.assertRaisesRegex(ValueError,'incomplete'):
            coverage(doc)
        doc['format'] = 'i73-sea-full-v1'
        with self.assertRaisesRegex(ValueError,'one second'):
            coverage(doc)

    def test_checkpoint_false_proof(self):
        for change in (dict(rows=2),dict(one_second=True),dict(physics_replay='PASS'),
                       dict(full_chain='PASS'),dict(clock_and_stored_chain='FAIL')):
            doc = self.manifest()
            doc['worlds']['A1']['proof'].update(change)
            with self.assertRaisesRegex(ValueError,'checkpoint proof'):
                coverage(doc)

    def test_full_set_and_bad_clock(self):
        doc = self.manifest()
        doc.update(format='i73-sea-full-v1',incomplete=[])
        for k in ('A1','L4'):
            h = [1000,0,10**9,'test']
            doc['worlds'][k] = dict(world={'windows' if k=='A1' else 'steps':1000,'head':h},
                                    proof=dict(one_second=True,full_chain='PASS',integrity='PASS',head=h))
        self.assertEqual(coverage(doc),set())
        doc['worlds']['C1']['world']['steps'] = 999
        with self.assertRaisesRegex(ValueError,'head or clock'):
            coverage(doc)

    def test_no_unverified_range_seams(self):
        pins = []
        join(pins,(0,2,None,['origin','first']))
        for bad in ((0,2,None,['origin','first']), (1,2,'first',['b']),
                    (2,4,'first',['one']), (2,3,'other',['b']), (3,4,'first',['b'])):
            with self.assertRaisesRegex(ValueError,'range gap'):
                join(pins,bad)
            self.assertEqual(pins,['origin','first'])
        join(pins,(2,3,'first',['b']))
        self.assertEqual(pins,['origin','first','b'])

    def test_all_damaged_files(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            a,b,c = (d/x for x in ('a.zip','b.zip','c.zip'))
            for p in (a,b,c):
                p.write_bytes(b'test')
            doc = dict(runtime=dict(pin(a),parts=[]),worlds={
                'L4':dict(parts=[1,2],envelopes=[pin(b),pin(c)])})
            self.assertEqual(check_parts(d,doc),[])
            b.rename(d/'saved')
            c.write_bytes(b'fail')
            self.assertEqual(check_parts(d,doc),['b.zip','c.zip'])

    def test_envelope_identity(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            p = d/'test.zip.part001'
            p.write_bytes(b'123')
            a = dict(name='test.zip',parts=[dict(pin(p),order=1)])
            z = d/'test_001.zip'
            target = d/'parts'
            target.mkdir()
            with zipfile.ZipFile(z,'x') as out:
                out.writestr(p.name,p.read_bytes())
                out.writestr('unexpected',b'123')
            a['envelopes'] = [pin(z)]
            with self.assertRaisesRegex(ValueError,'payload'):
                unwrap(d,a,target)
            self.assertEqual(list(target.iterdir()),[])
            a['parts'][0]['order'] = 2
            with self.assertRaisesRegex(ValueError,'identity'):
                unwrap(d,a,target)

    def test_connected_horizontal_intervals(self):
        links = [(0,1),(1,2),(2,3)]
        self.assertEqual(slices([(0,1),(1,4),(2,3),(2,2)],links,{0}),{0})
        self.assertEqual(slices([(0,2),(1,4),(2,3),(2,2)],links,{0}),{0,1})
        self.assertEqual(slices([(0,3),(1,4),(2,3),(2,2)],links,{0}),{0,1,2})
        self.assertEqual(slices([(0,1),(1,4),(2,3),(2,2)],links,{0,2}),{0,1,2})


if __name__=='__main__':
    unittest.main(verbosity=2)
