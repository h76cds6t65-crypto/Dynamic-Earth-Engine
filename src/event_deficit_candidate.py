"""M179 isolated fixed-support deficit representation; no transition authority."""
from fractions import Fraction
from src.natural import need
from src.reentry_audit_candidate import deficit_range

SCALE = 10**6


def describe(area, depth, porosity, soil, *, integer=True):
    """Fresh-event hypothesis only. Fractional pore capacity is not water stock.

    A mm² × depth nm of water at the declared 1000 kg/m³ is 1 ng.
    Store the exact deficit in ppm with denominator area*depth (unreduced).
    Do not use this output as an M153 forcing or replace an existing event.
    """
    for value, lo, hi in ((area, 1, 10**6), (depth, 1, 10**9),
                          (porosity, 0, SCALE)):
        need(type(value) is int and lo <= value <= hi, 'column domain')
    volume = area * depth
    cap = volume * porosity // SCALE
    need(type(soil) is int and 0 <= soil <= cap, 'soil capacity')
    if integer:
        numerator = volume * porosity - soil * SCALE
        available, subunit = divmod(numerator, SCALE)
    else:
        deficit = Fraction(porosity) - Fraction(soil * SCALE, volume)
        exact = deficit * volume / SCALE
        available = exact.numerator // exact.denominator
        numerator = int(deficit * volume)
        subunit = int((exact - available) * SCALE)
    need(available == cap - soil and 0 <= subunit < SCALE, 'capacity closure')
    return dict(deficit_ppm_num=numerator, deficit_ppm_den=volume,
                capacity_ng=cap, available_ng=available,
                fractional_pore_ng_num=subunit, fractional_pore_ng_den=SCALE,
                legacy_interval=deficit_range(area, depth, porosity, soil),
                authority=False, scope='FRESH_EVENT_HYPOTHESIS_ONLY')


def audit_column(column, soil):
    """Preserve active event identity; never generate a replacement for it."""
    area, depth, porosity = column['config'][:3]
    row = describe(area, depth, porosity, soil)
    event = column['event']
    if event is not None:
        need(type(event) is list and len(event) == 3, 'event schema')
        base, done, df = event
        need(all(type(x) is int and x >= 0 for x in event) and df <= porosity
             and base + done == soil and base + area*depth*df//SCALE == row['capacity_ng']
             and done <= column['cumulative'], 'existing event identity')
        return dict(existing_event=list(event), hypothesis=None, authority=False)
    return dict(existing_event=None, hypothesis=row, authority=False)
