"""Optional fresh origin for the I46 passive solid-carbon tracer.

I60 assigns concentration by linear index, which changes geography at f>1.
Keep its original 5 x 5 field fixed in space. No new material, finer
topography, or evolved data. Ancestor archives and I65 pins are untouched.
"""
from fractions import Fraction as F

from resume import model_args, model_for, need
from run_common import source


def groups(f, cells):
    need(type(f) is int and f in (1,2,4) and len(cells) == (5*f)**2, 'native cell count')
    out = [[] for _ in range(25)]
    for i, cell in enumerate(cells):
        r, c = divmod(i, 5*f)
        need(cell['id'] == f'r{r}c{c}', 'native geometry order')
        out[(r//f)*5 + c//f].append(i)
    return out


def project(g, reference):
    """Partition each original physical bin separately using the R02 carrier budget."""
    from src.m1_coast_solid_carbon import carriers
    from src.r02_integer_solid_remap import integer_partition
    f = g['coast']['factor']
    need(g['tick'] == reference['tick'] == 0 and reference['coast']['factor'] == 1, 'time-zero field')
    cells, parents = g['coast']['cells'], reference['coast']['cells']
    groups(1, parents)
    masses, base = carriers(g), carriers(reference)
    tags = [[0,0] for cell in cells]
    for p, ids in enumerate(groups(f, cells)):
        bed, suspended = base[p]
        need(not suspended and sum(masses[i][0] for i in ids) == bed
             and all(not masses[i][1] and cells[i]['base_m'] == parents[p]['base_m']
                     for i in ids), 'incompatible parent carrier or elevation')
        amount = bed*(p%7+1)//100  # original I60 factor-one fixture
        values = integer_partition(amount, {cells[i]['id']:F(masses[i][0]) for i in ids})
        for i in ids:
            tags[i][0] = values[cells[i]['id']]
        need(sum(tags[i][0] for i in ids) == amount, 'spatial carbon closure')
    return tags


def fresh(root, f):
    """Reissue both native sea commands before constructing the unchanged I65 model."""
    a = model_args(root, f)
    original = model_for(a)
    from src import m1_coast_durable as coast
    from src import m1_coast_solid_carbon as carbon
    from src.r02_epoch_ledger import canonical, pin, token
    historical = source(a.source, f)
    g = coast.genesis(f)
    tag = project(g, coast.genesis(1))
    initial = carbon.initial(g, tag)
    ledger = carbon.SolidCarbonLedger(':memory:', initial, carbon.SolidCarbonModel())
    try:
        state, head = initial, token(ledger.genesis())
        for mm in (5000,0):
            head = ledger.commit(head, 'sea_level', dict(opening=pin(state),level_mm=mm))
            state = ledger.verify(head)['state']
        need(head[:3] == (2,0,0) and state['carbon'] == tag
             and state['exported_carbon_ng'] == 0
             and canonical(state['physical']) == canonical(historical['physical']),
             'physical origin changed')
    finally:
        ledger.close()
    candidate = type(original)(state, frozenset())
    omit = {'context','carbon'}
    need({k:v for k,v in original.initial.items() if k not in omit} ==
         {k:v for k,v in candidate.initial.items() if k not in omit}
         and candidate.sea == original.sea and candidate.keys == original.keys
         and candidate.area == original.area and candidate.carbon0 == 752000000000000
         and (candidate.initial['context'] == original.initial['context']) == (f == 1),
         'new origin or physical fixture drift')
    return original, candidate, head
