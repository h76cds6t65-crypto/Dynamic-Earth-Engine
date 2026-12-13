"""M226 finite lattice necessary condition; never authorizes a transition."""
from math import gcd
from src.natural import need

SCALE = 10**6


def reach(area, depth, porosity, soil, packet, limit, *, modular=False):
    need(all(type(x) is int for x in (area, depth, porosity, soil, packet, limit)), 'integer domain')
    need(area > 0 and depth > 0 and 0 <= porosity <= SCALE and packet > 0 and limit >= 0, 'range')
    stride, rem = divmod(area*depth, SCALE)
    need(stride > 0 and rem == 0, 'unsupported fractional stride')
    need(0 <= soil <= stride*porosity, 'soil capacity')
    n = min(limit, soil//packet)
    if modular:
        g = gcd(packet, stride)
        period = stride//g
        if soil % g:
            first = last = None; count = 0
        else:
            k = (soil//g * pow(packet//g, -1, period)) % period if period > 1 else 0
            if k > n:
                first = last = None; count = 0
            else:
                first = k; count = (n-k)//period+1; last = k+(count-1)*period
    else:
        first = last = None; count = 0
        for k in range(n+1):
            if (soil-k*packet) % stride == 0:
                if first is None: first = k
                last = k; count += 1
    return dict(max_packets=n, count=count, first=first, last=last, authority=False)
