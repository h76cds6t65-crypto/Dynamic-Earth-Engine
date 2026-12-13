"""Independent analytic fully wet periodic flat-bed translating shear."""
from math import sin, pi, hypot

L = 10.
A = .12


def reference(n, k, sign, time, *, cached=False):
    if type(n) is not int or not 2 <= n <= 64 or k not in ((1, 2), (2, -1)) or type(sign) is not int or sign not in (-1, 1) or not 0 <= time <= .3:
        raise ValueError('outside frozen reference domain')
    x, y = k
    u, v = sign*.3, sign*(-.1)
    norm = hypot(x, y)
    a, b = pi*x/n, pi*y/n
    scale = A*(sin(a)/a)*(sin(b)/b)
    shift = (x*u+y*v)*time/L
    memo = {}
    def value(p):
        if cached and p in memo:
            return memo[p]
        f = scale*sin(2*pi*((p+.5*(x+y))/n-shift))
        result = (1., u+y/norm*f, v-x/norm*f)
        if cached:
            memo[p] = result
        return result
    return tuple(value(x*i+y*j) for j in range(n) for i in range(n))
