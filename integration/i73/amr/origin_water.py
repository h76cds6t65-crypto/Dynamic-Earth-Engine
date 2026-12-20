"""Attribute the I73 initial-water discrepancy without modifying the worlds."""
import json
import os
from fractions import Fraction as F
from pathlib import Path

from coastal_amr import CoastalAMR
from run_common import need

WATER = 10**15  # ng/m3 at the original reference density
PHI = (F(21,53),F(2,5),F(1,2))


def inspect(root):
    rows = []
    for f in (1,2,4):
        m = CoastalAMR(root,f)
        from src.m1_authority_coast import geom
        from src.r02_joint_checkpoint import unstock
        from layered import decode_layers
        base = m.base
        s = base.initial
        cells = m.native['physical']['coast']['cells']
        stocks = unstock(s['stocks'])
        layers = decode_layers(s)
        total = surface = exact = F(0)
        deviations = set()
        for k,ar,x,(a,b,pore) in zip(base.keys,base.area,stocks,layers,strict=True):
            cell = cells[base.surface.mapping['parents'][k][0]]
            # Native high-then-low level commands leave the pores filled.
            cap = sum((v*PHI[mat]/(2650*(1-PHI[mat])) for mat,v in a+b),F(0))
            need(cell['water_ng']==x[0]*WATER,'surface')
            need(cell['pore_ng']==pore*WATER==round(cap*WATER)
                 ==round(geom(cell,float(ar))[1]*1000*10**12),'pore projection')
            deviations.add((pore-cap)*WATER)
            total += pore*WATER
            surface += x[0]*WATER
            exact += cap
        need(len(deviations)==1 and surface==46*WATER and exact==F(525,106)
             and total.denominator==1,'origin support')
        rows.append(dict(factor=f,cells=len(stocks),surface_m3=46,pore_ng=int(total),
                         geometric_capacity_m3=str(exact),error_per_cell_ng=str(deviations.pop()),
                         error_ng=str(total-exact*WATER)))
    d = rows[0]['pore_ng']-rows[1]['pore_ng']
    need(d==50 and rows[1]['pore_ng']==rows[2]['pore_ng'],'signed origin difference')
    return dict(inputs=rows,coarse_minus_middle_ng=d,exact_initial_equality=False,
                status='ATTRIBUTED',tolerance_approval='PENDING',changed_history=False)


if __name__=='__main__':
    print(json.dumps(inspect(Path(os.environ['M1_ROOT']).resolve()),indent=2))
