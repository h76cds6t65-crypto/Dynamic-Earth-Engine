"""Independent analytic diffusion reference for a flat strip, not runtime physics."""
from math import pi, exp, cos, fsum, isfinite
from dataclasses import dataclass

LENGTH = 5.0
DIFFUSIVITY = 0.125
EXCESS_MM = 1000.0
HEAD_MM = 1000.0

@dataclass(frozen=True)
class Reference:
    t: float
    modes: int = 128

    def __post_init__(self):
        if type(self.t) not in (int, float) or not isfinite(self.t) or not 0.01 <= self.t <= 10:
            raise ValueError('reference time outside bounded window')
        if type(self.modes) is not int or not 1 <= self.modes <= 4096:
            raise ValueError('invalid mode count')

    def terms(self):
        return tuple((k, 2 * EXCESS_MM / (LENGTH * k * k) * exp(-DIFFUSIVITY * k * k * self.t))
                     for n in range(self.modes) for k in [(n + .5) * pi / LENGTH])

    def integral(self, lo, hi, *, terms=None):
        if not 0 <= lo < hi <= LENGTH:
            raise ValueError('invalid cell interval')
        return fsum(a * (cos(k * lo) - cos(k * hi)) for k, a in (self.terms() if terms is None else terms))

    def averages(self, cells, *, indexed=True):
        if type(cells) is not int or not 1 <= cells <= 4096:
            raise ValueError('invalid cell count')
        dx = LENGTH / cells
        terms = self.terms() if indexed else None
        return tuple(HEAD_MM + self.integral(i * dx, (i+1)*dx, terms=terms)/dx for i in range(cells))

    def export_kg_per_m(self):
        # 1 mm water over 1 m² = 1 kg; unit strip width.
        return EXCESS_MM * LENGTH - self.integral(0, LENGTH)
