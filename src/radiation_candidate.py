"""Isolated normal-beam absorption and ideal normal return, J/m²."""
import math
from dataclasses import dataclass


def bounded(value, upper):
    if type(value) not in (float, int) or not 0 <= value <= upper:
        raise ValueError('out of domain')
    return float(value)


@dataclass(frozen=True)
class Column:
    depths: tuple
    albedo: float

    def __post_init__(self):
        if type(self.depths) is not tuple or len(self.depths) > 256:
            raise ValueError('layer support')
        object.__setattr__(self, 'depths', tuple(bounded(x, 100) for x in self.depths))
        object.__setattr__(self, 'albedo', bounded(self.albedo, 1))

    def prepare(self):
        return Prepared(self)

    def solve(self, incident):
        return self.prepare().solve(incident)


@dataclass(frozen=True)
class Prepared:
    column: Column

    def __post_init__(self):
        if type(self.column) is not Column:
            raise ValueError('column required')
        object.__setattr__(self, '_coeff', tuple((math.exp(-x), -math.expm1(-x)) for x in self.column.depths))

    def solve(self, incident):
        initial = bounded(incident, 1e12)
        e = initial
        down = []
        for t, a in self._coeff:
            down.append(e*a)
            e *= t
        surface = e*(1-self.column.albedo)
        e *= self.column.albedo
        up = []
        for t, a in reversed(self._coeff):
            up.append(e*a)
            e *= t
        up.reverse()
        return (tuple(down), tuple(up), surface, e,
                math.fsum((*down, *up, surface, e, -initial)))
