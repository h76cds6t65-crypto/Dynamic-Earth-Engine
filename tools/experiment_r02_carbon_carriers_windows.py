"""Additional nonpersistent all-fixture carbon window and denominator diagnostics."""
import json
from fractions import Fraction as F
from src.r02_epoch_morph import encode
from src.r02_nonflat_feedback import advance_wetdry
from src.r02_carbon_carriers import advect,exchange
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import fixtures
from tools.experiment_r02_coarsen_screen import compatible


def bits(c):return max(v.denominator.bit_length() for r in c for v in r)


def science():
    rows=[]
    for mode,fs in (('morph',fixtures()),('amr',compatible())):
        for i,(pair,m,x,b,p,d) in enumerate(fs):
            c=tags(x,b,p);raw=encode(advance_wetdry(m,x,b,p,d,F(1,4000)))
            a,log=advect(c,raw[3],b,p);assert (a,log)==advect(c,raw[3],b,p,cached=True)
            out,r=exchange(a,m.keys,b,p,raw);assert sum(map(sum,out))==sum(map(sum,c))
            rows.append(dict(mode=mode,case=i,opening_bits=bits(c),transport_bits=bits(a),final_bits=bits(out)))
    return dict(rows=rows,windows=len(rows),microsteps=2*len(rows),scope='nonpersistent original closed dynamic-bed windows; exact denominator bit length, not causal timeout profiling')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
