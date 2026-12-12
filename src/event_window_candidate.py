"""M210 read-only soil-window calculation. No durable receipt or event setter."""
from decimal import Decimal, localcontext
from fractions import Fraction
from math import isqrt

from src.event_deficit_candidate import audit_column, SCALE
from src.m0 import digest
from src.natural import NS, bounded, need


def window_pin(state, end):
    return digest(['M210/ponded/v1', state, end])


def estimate(s, end, pin, *, bracket=False):
    """Given a trusted M153 projection and external window pin, estimate whole ng.

    No rounding to integer ppm. A fresh event uses the exact capillary scale.
    An active event retains the original M153 forcing and elapsed mass.
    """
    need(type(s) is dict and set(s) == {'support','version','tick','config',
                                       'stocks','event','cumulative'}, 'projection')
    need(type(s['support']) is list and len(s['support']) == 4 and
         all(type(x) is str and x for x in s['support']), 'support')
    bounded(bounded(s['version']) + 1)
    dt = bounded(end) - bounded(s['tick'])
    need(0 < dt <= 10**12 and pin == window_pin(s,end), 'soil window')
    cfg, water = s['config'], s['stocks']
    need(type(cfg) is list and len(cfg)==9 and type(water) is dict and
         set(water)=={'surface','soil','A','B','pumped'}, 'projection schema')
    for value in water.values():
        bounded(value)
    bounded(s['cumulative'])
    area, depth, porosity, suction, k = cfg[:5]
    need(type(suction) is int and 0 <= suction <= 10**9 and
         type(k) is int and 0 <= k <= SCALE, 'coefficients')
    soil = water['soil']
    desc = audit_column(s,soil)
    event = desc['existing_event']
    if event is None:
        done = 0
        pore = area * depth * porosity - soil * SCALE
        a = Fraction(suction * pore, depth * SCALE)
        deficit = Fraction(pore, area * depth)
    else:
        _, done, original = event
        a = Fraction(area * suction * original, SCALE)
        deficit = Fraction(original)
    available = area * depth * porosity // SCALE - soil
    limit = min(water['surface'], available)
    tn = area*k*dt
    if not a or not tn or not limit:
        q = min(limit, tn // NS)
    else:
        with localcontext() as ctx:
            ctx.prec = 70
            alpha = Decimal(a.numerator) / a.denominator
            drive = Decimal(tn) / NS

            def fits(x):
                return Decimal(x) - alpha * (1 + Decimal(x)/(done+alpha)).ln() <= drive

            lo, hi = 0, limit
            if fits(limit):
                lo = limit
            elif bracket:
                # The integral >= x² / (2*(done+a+x)). Round its inverse upward.
                t = (tn+NS-1)//NS
                ac = (a.numerator+a.denominator-1)//a.denominator
                z = t*t+2*t*(done+ac)
                hi = min(hi,t+isqrt(z-1)+1)
            while lo < hi:
                x = (lo+hi+1)//2
                if fits(x):
                    lo = x
                else:
                    hi = x-1
            q = lo
    need(0 <= q <= limit, 'donor')
    bounded(s['cumulative']+q)
    return dict(scope='SOIL_WINDOW_DIAGNOSTIC_ONLY', authority=False, pin=pin,
                interval_ns=[s['tick'],end], version=s['version'], active_event=event,
                deficit_ppm=[deficit.numerator,deficit.denominator],
                capillary_ng=[a.numerator,a.denominator], available_ng=available,
                estimated_ng=q, delta_ng={'surface':-q,'soil':q})
