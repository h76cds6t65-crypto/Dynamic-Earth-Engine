"""M192: SI concentration diagnostics under M155's passive M140 basis."""
from fractions import Fraction
from math import gcd
from src.estuary_interface_candidate import BASIS, FIELDS, stock_row
from src.natural import bounded, need
from src.ocean_layers_candidate import LAYERS

PASSIVE = 'trace_excluded_from_solution_mass'
UNITS = ('kg_water_per_kg', 'kg_bulk_salt_per_kg', 'J_ideal_per_kg',
         'mol_DIC_C_per_kg', 'eq_alkalinity_per_kg', 'mol_O2_per_kg',
         'mol_NO3_per_kg', 'mol_PO4_per_kg')


def _ratio(a, b, reduced):
    if reduced:
        common = gcd(a, b)
        return (a//common, b//common)
    r = Fraction(a, b)
    return r.numerator, r.denominator


def specific(stocks, basis, convention, *, reduced=False):
    """Ratios as normalized integer pairs, one carrier per layer, no mass addition."""
    need(type(basis) is dict and basis == BASIS and convention == PASSIVE, 'explicit passive basis')
    need(type(stocks) is dict and set(stocks) == set(LAYERS), 'layers')
    out = {}
    for name in LAYERS:
        row = stock_row(stocks[name], FIELDS)
        mass = bounded(row['water_ng'] + row['salt_ng'])
        if name == 'river':
            need(row['salt_ng'] == 0, 'freshwater only')
        else:
            need(mass > 0, 'wet upper and lower')
        if not mass:
            need(not any(row.values()), 'dry river carries heat or traces')
            out[name] = None
            continue
        # ng/kg and pmol/mol both scale by 10^12. nJ/J scales by 10^9.
        out[name] = dict(zip(UNITS, (_ratio(row[k]*(1000 if k == 'heat_nj' else 1),
                                            mass, reduced) for k in FIELDS), strict=True))
    return dict(convention=PASSIVE, layers=out, scope='IDEAL_HEAT_PASSIVE_TRACES_NO_EOS')
