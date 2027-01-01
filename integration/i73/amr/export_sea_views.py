# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Operator-only integration fixtures. Keep all outputs in a private location."""
from dataclasses import replace
from pathlib import Path
import json
import sys

from run_basin import MS, need
from sea_player_view import Seat, Notice, WaterReader


def export(base, manifest, trusted, output):
    output.mkdir(mode=0o700)
    frames, evidence = output/'frames', output/'operator'
    frames.mkdir()
    evidence.mkdir()

    def save(name, result):
        view, proof = result
        (frames/(name+'.json')).write_text(json.dumps(view), encoding='utf-8')
        (evidence/(name+'.json')).write_text(json.dumps(proof), encoding='utf-8')
        return view

    def resident(reader):
        # A private scenario. The observation is at 397 ms. Neighbour 11 is
        # only disclosed upon delivery at 423 ms. Other grants must not leak.
        seq=397
        seat=Seat('local','resident',10,'L1',423*MS-1,reader.trust)
        home=Notice('local','resident',10,'L1',seq,10,397*MS,reader.trust)
        ledger=[home,replace(home,cell=11,arrival_ns=423*MS),
                replace(home,actor='other',cell=5),replace(home,role='observer',cell=15),
                replace(home,cell=15,location=15),replace(home,cell=15,world='L2'),
                replace(home,seq=500,cell=15,arrival_ns=500*MS)]
        before=save('resident-before',reader.read(seat,ledger,seq))
        now=replace(seat,now_ns=423*MS)
        after=save('resident-after',reader.read(now,ledger,seq))
        need([c['id'] for c in before['cells']]==[10] and not before['faces'],'early disclosure')
        need([c['id'] for c in after['cells']]==[10,11] and len(after['faces'])==1
             and before['cells'][0]==after['cells'][0],'arrival')
        for who,t,grants in ((now,500,ledger),(replace(now,actor='absent'),seq,ledger),
                             (replace(now,location=9),seq,ledger),(now,seq,[])):
            try:
                reader.read(who,grants,t)
            except PermissionError:
                continue
            raise AssertionError('expected denial')
        need(reader.read(now,[home],seq)[0]==before,'revocation on reconnect')
        # Same event, independent grants at the new seat. Only compare the
        # projected IDs here. Do not export a second user's records.
        for field,value,cell in (('actor','other',5),('role','observer',15),('location',15,15)):
            moved,_ = reader.read(replace(now,**{field:value}),ledger,seq)
            need([c['id'] for c in moved['cells']]==[cell] and not moved['faces'],'seat isolation')
        need(reader.read(now,ledger,seq)[0]==after,'stale seat')

    for world, n in (('L1', 5), ('L2', 10)):
        reader = WaterReader(base, manifest, trusted, world)
        if world=='L1':
            resident(reader)
        for seq in (397, 423):
            # Synthetic test observer and delivery times, actual paid world data.
            now = seq*MS + 100
            actor = Seat('test','observer',0,world,now,reader.trust)
            notices = [Notice('test','observer',0,world,seq,i,now,reader.trust)
                       for i in range(n*n)]
            full = save(f'{world}-{seq}', reader.read(actor, notices, seq))
            need(len(full['cells'])==n*n and len(full['faces'])==2*n*(n-1),'support')
            if world=='L1':
                small = save(f'visible-{seq}', reader.read(actor, notices[:3], seq))
                need(len(small['cells'])==3 and len(small['faces'])==2,'scope')
            else:
                face, = (f for f in full['faces'] if f['id']==46)
                need((face['a'],face['b'])==(71,72) and
                     (face['m3_s'] if seq==397 else -face['m3_s'])>0, 'return')


if __name__=='__main__':
    _,base,manifest,trust,output=sys.argv
    export(base,manifest,trust,Path(output))
