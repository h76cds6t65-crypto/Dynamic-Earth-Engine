# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Operator-only integration fixtures. Keep all outputs in a private location."""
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

    for world, n in (('L1', 5), ('L2', 10)):
        reader = WaterReader(base, manifest, trusted, world)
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
