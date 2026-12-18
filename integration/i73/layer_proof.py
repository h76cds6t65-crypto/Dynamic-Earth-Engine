"""Exact, independent ordered profiles for both unaltered and I72 layer movers."""
from fractions import Fraction as F
from itertools import groupby
from pathlib import Path
import json
import os
from random import Random

from cases import case
from compact import runs
from exact_writer import move
from resume import need


def profile(group):
    return [(k,sum((x[1] for x in row),F(0))) for k,row in groupby(group,lambda x:x[0])]


def run(root):
    (l,old,_,_) = case(root,2,1000)
    from layered import layers,mass
    rand = Random(7301)
    _,live = l.model.validate(old['state'])
    peak = compact_peak = 0
    def compare(a,b,out,inc,target):
        nonlocal peak, compact_peak
        ca,cb = runs(a),runs(b)
        ar,br = layers(a,b,out,inc,target)
        ax,bx = move(a,b,out,inc,target)
        need((ar,br)==(ax,bx), 'writer diverged')
        for solve in (layers,move):
            y,z = solve(ca,cb,out,inc,target)
            need(profile(y)==profile(ar) and profile(z)==profile(br)
                 and runs(y)==runs(ar) and runs(z)==runs(br), 'ordered profile')
            need(mass(y+z)==mass(a+b)-out+inc and mass(y)==min(target,mass(y+z)), 'mass')
        peak = max(peak,len(ar)+len(br))
        compact_peak = max(compact_peak,len(runs(ar))+len(runs(br)))
        return ar,br
    for (a,b,_),target in zip(live,l.model.target,strict=True):
        for q in (F(0),F(1,7),F(1)):
            compare(a,b,mass(a)*q,F(1,10**12),target)
    for _ in range(300):
        def material():
            return tuple((rand.randrange(3),F(rand.randrange(1,100),17))
                         for _ in range(rand.randrange(9)))
        a,b = material(),material()
        t = F(rand.randrange(1000),19)
        for i in range(120):
            out = min(mass(a),F(rand.randrange(20),23))
            inc = F(rand.randrange(100),29)
            a,b = compare(a,b,out,inc,t)
    print(json.dumps(dict(seed=7301,random_trials=300,steps=120,real_cell_trials=3*len(live),
                          mass_error=0,ordered_profiles_equal=True,max_rows=peak,
                          max_runs=compact_peak,scope='layer laws only')))


if __name__=='__main__':
    run(Path(os.environ['M1_ROOT']).resolve())
