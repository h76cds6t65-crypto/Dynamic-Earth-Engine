"""M203. One immutable pair, one signed rounding remainder. Diagnostic only."""
from dataclasses import dataclass
from fractions import Fraction
from math import floor

from src.natural import bounded, need
from src.ocean_basis_candidate import specific


@dataclass(frozen=True, slots=True)
class Pair:
    owner: str
    upper_ng: int
    lower_ng: int
    swap_ng: int

    def __post_init__(self):
        need(type(self.owner) is str and 0 < len(self.owner) <= 128, 'interface')
        need(min(bounded(self.upper_ng), bounded(self.lower_ng)) > 0, 'wet carriers')
        need(bounded(self.swap_ng) <= min(self.upper_ng, self.lower_ng), 'finite swap')

    @property
    def denominator(self):
        return self.upper_ng*self.lower_ng


@dataclass(frozen=True, slots=True)
class Salt:
    pair: Pair
    seq: int
    upper: int
    lower: int
    remainder: int

    def __post_init__(self):
        need(type(self.pair) is Pair, 'pair')
        bounded(self.seq)
        need(bounded(self.upper) <= self.pair.upper_ng and
             bounded(self.lower) <= self.pair.lower_ng, 'salt bounds')
        d = self.pair.denominator
        need(type(self.remainder) is int and -d <= 2*self.remainder < d, 'carry')
        need(self.seq > 0 or self.remainder == 0, 'initial remainder')


def initialize(owner, rows, swap, basis, convention):
    """Start from an accepted M192 post-pulse state. Discard no carrier mass."""
    specific(rows, basis, convention)
    a, b = rows['upper'], rows['lower']
    pair = Pair(owner, a['water_ng']+a['salt_ng'], b['water_ng']+b['salt_ng'], swap)
    return Salt(pair, 0, a['salt_ng'], b['salt_ng'], 0)


def advance(pair, seq, current, *, integer=False):
    """Return an immutable next state and two simultaneous outgoing salt amounts."""
    need(type(current) is Salt and type(pair) is Pair and current.pair == pair, 'pair mismatch')
    need(bounded(seq) == current.seq and type(integer) is bool, 'sequence or mode')
    a, b, m = pair.upper_ng, pair.lower_ng, pair.swap_ng
    u, l, d = current.upper, current.lower, pair.denominator
    if integer:
        amount = current.remainder + m*(u*b-l*a)
        k = (2*amount+d)//(2*d)
        r = amount-k*d
    else:
        amount = Fraction(current.remainder, d) + m*(Fraction(u,a)-Fraction(l,b))
        k = floor(amount+Fraction(1,2))
        carry = (amount-k)*d
        need(carry.denominator == 1, 'nonintegral numerator')
        r = carry.numerator
    # Choose a feasible gross split for this exact k. No change to the net transfer.
    lo = max(0, m-(a-u), k, k+m-(b-l))
    hi = min(m, u, k+m, k+l)
    need(lo <= hi, 'infeasible simultaneous parcels')
    up = min(hi, max(lo, m*u//a))
    down = up-k
    need(0 <= up <= u and 0 <= m-up <= a-u and
         0 <= down <= l and 0 <= m-down <= b-l, 'donor exhausted')
    return Salt(pair, seq+1, u-k, l+k, r), up, down
