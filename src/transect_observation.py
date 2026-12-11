"""Read-only gross and net crossings on a fixed section of a rectangular grid."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Window:
    start_ns: int
    end_ns: int
    water_ng: tuple[int, int]
    sediment_ng: tuple[int, int]

    def __post_init__(self):
        if not all(type(t) is int for t in (self.start_ns, self.end_ns)) or not 0 <= self.start_ns < self.end_ns:
            raise ValueError("invalid time interval")
        for pair in (self.water_ng, self.sediment_ng):
            if type(pair) is not tuple or len(pair) != 2 or not all(type(m) is int and m >= 0 for m in pair):
                raise ValueError("expected two nonnegative integer masses")

    @property
    def mean_water_kg_s(self):
        return Fraction(self.water_ng[0] - self.water_ng[1], 1000 * (self.end_ns - self.start_ns))


def vertical_faces(rows, cols, west_col):
    """Map a directed face to 0 for westward or 1 for eastward crossings."""
    if not all(type(i) is int for i in (rows, cols, west_col)) or rows < 1 or not 0 <= west_col < cols - 1:
        raise ValueError("invalid section")
    result = {}
    for row in range(rows):
        west = f"r{row}c{west_col}"
        east = f"r{row}c{west_col+1}"
        result[east, west] = 0
        result[west, east] = 1
    return result


def _gross(moves, faces):
    mass = [0, 0]
    for move in moves:
        quantity = move["amount_ng"]
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("invalid transfer amount")
        direction = faces.get((move["source"], move["destination"]))
        if direction is not None:
            mass[direction] += quantity
    return tuple(mass)


def observe(step, faces):
    """Use transfers on a validated accepted substep. Exclude coast reconciliation."""
    return Window(step["start"], step["end"], _gross(step["transfers"], faces),
                  _gross(step["sediment_transfers"], faces))


def rebin(samples, edges):
    """Exact mass aggregation with complete coverage and no split substeps."""
    if len(edges) < 2 or any(type(e) is not int for e in edges) or any(b <= a for a, b in zip(edges, edges[1:])):
        raise ValueError("expected increasing integer boundaries")
    windows = []
    cursor = edges[0]
    totals = [0, 0, 0, 0]
    for sample in samples:
        index = len(windows)
        if index + 1 >= len(edges) or sample.start_ns != cursor or sample.end_ns > edges[index + 1]:
            raise ValueError("unaligned, overlapping or missing substep")
        for i, amount in enumerate((*sample.water_ng, *sample.sediment_ng)):
            totals[i] += amount
        cursor = sample.end_ns
        if cursor == edges[index + 1]:
            windows.append(Window(edges[index], cursor, tuple(totals[:2]), tuple(totals[2:])))
            totals = [0, 0, 0, 0]
    if len(windows) + 1 != len(edges):
        raise ValueError("incomplete coverage")
    return windows


def peak_water(samples):
    if not samples:
        raise ValueError("no intervals")
    peak = max(s.mean_water_kg_s for s in samples)
    return peak, [(s.start_ns, s.end_ns) for s in samples if s.mean_water_kg_s == peak]
