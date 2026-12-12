"""Isolated W09 synthetic net reaction ledger, NOT a photochemical solver."""
from src.natural import need, bounded
from src.chemistry_candidate import label

FIELDS = ('O2_pmol', 'O3_pmol', 'radiation_nj', 'chemical_nj', 'heat_nj')
EVENT = {'id', 'owner', 'extent_pmol', 'radiation_to_chemical_nj', 'chemical_to_heat_nj'}

def step(stock, events, start, end, *, ordered_fast=False):
    need(type(start) is int and type(end) is int and 0 <= start < end, 'interval')
    need(type(stock) is dict and set(stock) == set(FIELDS), 'stock registry')
    for v in stock.values(): bounded(v)
    need(type(events) in (list, tuple), 'events')
    seen = set(); receipts = []; x = a = b = 0
    for e in events:
        need(type(e) is dict and set(e) == EVENT and label(e['id']) and e['id'] not in seen and e['owner'] == 'CLM', 'event identity/owner')
        seen.add(e['id'])
        n = bounded(e['extent_pmol']); r = bounded(e['radiation_to_chemical_nj']); h = bounded(e['chemical_to_heat_nj'])
        need(n or not (r or h), 'zero extent energy')
        x += n; a += r; b += h
        receipts.append(dict(e, O3_delta_pmol=-2*n, O2_delta_pmol=3*n))
    need(2*x <= stock['O3_pmol'] and a <= stock['radiation_nj'] and b <= stock['chemical_nj'], 'finite start donor')
    after = dict(O2_pmol=bounded(stock['O2_pmol']+3*x), O3_pmol=bounded(stock['O3_pmol']-2*x), radiation_nj=bounded(stock['radiation_nj']-a), chemical_nj=bounded(stock['chemical_nj']+a-b), heat_nj=bounded(stock['heat_nj']+b))
    atom = lambda s: 2*s['O2_pmol']+3*s['O3_pmol']
    energy = lambda s: s['radiation_nj']+s['chemical_nj']+s['heat_nj']
    ar = atom(after)-atom(stock); er = energy(after)-energy(stock)
    need(ar == er == 0, 'conservation')
    if not ordered_fast or any(receipts[i-1]['id'] > receipts[i]['id'] for i in range(1,len(receipts))):
        receipts.sort(key=lambda e:e['id'])
    return dict(start_ns=start,end_ns=end,stock_before=dict(stock),stock_after=after,events=receipts,oxygen_atom_residual_pmol=ar,energy_residual_nj=er,scope='SYNTHETIC_NET_REACTION_NOT_ACTIVATED')
