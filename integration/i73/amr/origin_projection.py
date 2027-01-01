# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Compare native t=0 stocks to exact saturation. Never build a new world.

This is valid only for the authenticated 5 m -> 0 m I73 saturated fixture.
Compare the actual active floor and its unrounded third separately.
A matching shadow vector grants no authority to edit the stored origin.
"""
from fractions import Fraction as F
import json
import os
from pathlib import Path

from coastal_amr import CoastalAMR
from origin_water import WATER,PHI
from run_common import need


def capacity(a,b):
    """Pore volume in m³ from the actual ordered material packets in kg."""
    need(a and b and all(type(i) is int and 0<=i<len(PHI) and type(m) is F and m>0
                         for i,m in a+b),'ordered physical packets')
    return sum((kg*PHI[i]/(2650*(1-PHI[i])) for i,kg in a+b),F(0))


def project(a,b,pore,raw,geom):
    cap = capacity(a,b)
    need(cap==geom and type(raw) is int and raw==pore*WATER==round(cap*WATER),
         'unsupported saturation or material')
    return cap


SOLID = 10**12  # ng/kg


def packets(a,b,target):
    """Derive a comparison vector only for the native, one-material bed."""
    need(len(a)==len(b)==1 and a[0][0]==b[0][0]==0,'original homogeneous packets only')
    total = a[0][1]+b[0][1]
    need((total*SOLID).denominator==1 and total>0 and
         target==a[0][1] and target*SOLID==int(total*SOLID)//3,'native active split')
    return ((0,total/3),),((0,2*total/3),)


def compare(left,right,scale=WATER):
    """Report all differences, even if opposing local offsets cancel globally."""
    need(set(left)==set(right)==set(range(25)),'reference footprint')
    errors = [(left[i]-right[i])*scale for i in range(25)]
    return dict(mismatched_bins=sum(bool(e) for e in errors),
                signed_ng=str(sum(errors)),l1_ng=str(sum(map(abs,errors))))


def extract(root,f):
    m = CoastalAMR(root,f)
    from layered import geometry
    from src.r02_epoch_ledger import pin
    from transfer import split_row,restrict,quadrants
    base = m.base
    s = base.initial
    before = pin(s)
    physical = m.native['physical']
    need(physical['tick']==s['tick']==0 and physical['coast']['level']==0
         and not s['debts'],'approved time zero only')
    stocks,beds = base.validate(s)
    cells = physical['coast']['cells']
    owners = set()
    native,ref,fields = {},{},{}
    active,lower = {},{}
    area = [F(0)]*25
    children = {k:F(1,8) for pair in quadrants(1000//f) for k in pair}
    surface = F(0)
    for k,x,(a,b,pore),datum,ar,sea,target in zip(
            base.keys,stocks,beds,base.datum,base.area,base.sea,base.target,strict=True):
        pid,ar0 = base.surface.mapping['parents'][k]
        need(pid not in owners and 0<=pid<len(cells),'unique native support')
        owners.add(pid)
        row,col = divmod(pid,5*f)
        j = row//f*5+col//f
        native_cell = cells[pid]
        need(len(cells)==len(stocks)==25*f*f and ar0==ar==F(1,f*f)
             and native_cell['id']==f'r{row}c{col}' and x[0]*WATER==native_cell['water_ng'],
             'physical support')
        z,v = geometry(a,b,datum,ar)
        exact = project(a,b,pore,native_cell['pore_ng'],v)
        upper,under = packets(a,b,target)
        need(geometry(upper,under,datum,ar)==(z,v),'packet geometry')
        # Compare intensities and ordered strata, so identical scalar totals
        # cannot hide an elevation, composition or local discharge mismatch.
        signature = (datum,z,sea,upper[0][1]/ar,tuple(t/ar for t in x),
                     tuple(tuple((mat,w/ar) for mat,w in group) for group in (upper,under)))
        tag = s['carbon'][k]
        if j not in fields:
            fields[j] = (signature,[0,0])
        old,t = fields[j]
        need(signature==old,'heterogeneous bin cannot be treated as uniform')
        t[0] += tag[0]
        t[1] += tag[1]
        area[j] += ar
        surface += x[0]
        active[j] = active.get(j,0)+target
        lower[j] = lower.get(j,0)+b[0][1]
        native[j] = native.get(j,0)+pore
        ref[j] = ref.get(j,0)+exact
        # T0 packet algebra only. No temporary ledger or mixed physics run.
        parent = x,(upper,under,exact),tag
        leaves = split_row(parent,children)
        need(all(capacity(c,d)==w for _,(c,d,w),_ in leaves.values())
             and restrict(leaves,children)==parent,'Fan8 packet round trip')
    need(area==[1]*25 and surface==46 and sum(ref.values())==F(525,106) and pin(s)==before,
         'reference mass, area or changed input')
    return fields,native,ref,active,lower


def run(root):
    sets = {f:extract(root,f) for f in (1,2,4)}
    pairs = {}
    for a,b in ((1,2),(2,4),(1,4)):
        la,na,ra,aa,ba = sets[a]
        lb,nb,rb,ab,bb = sets[b]
        need(la==lb,'other physical fields differ at the common scale')
        pairs[f'f{a}_f{b}'] = dict(
            native_pore=compare(na,nb),native_active=compare(aa,ab,SOLID),
            native_substrate=compare(ba,bb,SOLID),exact_pore=compare(ra,rb),
            exact_active=compare({i:(aa[i]+ba[i])/3 for i in aa},
                                 {i:(ab[i]+bb[i])/3 for i in ab},SOLID))
    return dict(scope='Time-zero saturated I73 fixture only, all volumes in m3, 10^15 ng/m3',
                common_bins=25,shadow_layers_and_surface='PASS',carbon_totals_per_bin='PASS',
                checks=pairs,fan8_parent_packets=525,fan8_inverse='PASS',
                capacity_m3='525/106',initial_surface_m3='46',
                native_equal=all(not r[k]['mismatched_bins'] for r in pairs.values()
                                 for k in ('native_pore','native_active','native_substrate')),
                shadow_equal=all(not r[k]['mismatched_bins'] for r in pairs.values()
                                 for k in ('exact_pore','exact_active')),
                hypothesis='Capacity and one third of actual bed mass before native rounding',
                changed_world=False,alternate_origin='NOT_RUN',formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(run(Path(os.environ['M1_ROOT']).resolve()),sort_keys=True,indent=2))
