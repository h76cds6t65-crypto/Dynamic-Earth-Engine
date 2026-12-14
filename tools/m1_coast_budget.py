"""Research-only projection. The published schema21 adapter is always tried first."""
from contextlib import contextmanager
from fractions import Fraction as F
import math
from unittest.mock import patch

from src import m1_authority_coast as c
from src.m0 import Rejected, digest

ORIGINAL = c.project
POLICY = 'isolated-donor-rounding-v1'


def allocate(stock, rows):
    """Limit only integer rounding excess. Stock is ordered integer ng packets."""
    available = sum(stock)
    parts = [m/c.KG for m in stock]
    remaining = 0.
    for part in parts:
        remaining += part  # match binary64 additions in the original JS bin
    opening = remaining
    exact = F(0)
    candidates = []
    for index, row in rows:
        paid = row['paid']
        c.need(math.isfinite(paid) and 0 <= paid <= remaining and paid <= row['v'],
               'raw donor budget')
        remaining -= paid
        ng = paid*c.KG
        exact += F(paid)*c.KG
        if round(ng) > ng:
            candidates.append((F(paid)*c.KG-round(ng), row['kind'], row['j'],
                               row['axis'], index))
    # A conservative binary representation bound, never one full ng.
    bound = F(math.ulp(opening))*c.KG*(len(parts)+len(rows)+1)
    c.need(exact-available <= bound and exact-available < 1, 'unrounded overdraft')
    over = sum(round(v['paid']*c.KG) for _, v in rows)-available
    c.need(0 < over <= len(candidates), 'ineligible excess')
    edits = [x[-1] for x in sorted(candidates)[:over]]
    return edits, dict(available_ng=available, excess_ng=over,
                       raw_minus_stock_ng=float(exact-available),
                       raw_difference_ratio=[exact.numerator-available*exact.denominator,
                                             exact.denominator],
                       upward_candidates=len(candidates))


def correct(state, result):
    groups = {}
    seen = set()
    for index, row in enumerate(result['rows']):
        i = row['i']
        kind = row['kind']
        key = (i, row['j'], kind, row['axis'])
        c.need(key not in seen and kind in ('E','B','D','T') and row['k'] == 0,
               'payment identity')
        seen.add(key)
        groups.setdefault((i, 'active' if kind in ('E', 'B') else 'susp'), []).append((index,row))
    entries = list(result['rows'])
    changes = []
    for (i, account), group in groups.items():
        cell = state['cells'][i]
        stock = [m for _, m in cell['active']] if account == 'active' else [cell['susp_ng']]
        if sum(round(v['paid']*c.KG) for _, v in group) <= sum(stock):
            continue
        indices, detail = allocate(stock, group)
        detail.update(cell=cell['id'], account=account, edits=[])
        for index in indices:
            row = entries[index]
            q = round(row['paid']*c.KG)-1
            entries[index] = dict(row, paid=q/c.KG)
            c.need(0 <= q and round(entries[index]['paid']*c.KG) == q and
                   entries[index]['paid'] < row['paid'], 'rounding encoding')
            detail['edits'].append(dict(index=index, before_ng=q+1, after_ng=q))
        c.need(sum(round(entries[k]['paid']*c.KG) for k, _ in group) == sum(stock),
               'unbalanced edit')
        detail['payments'] = [[k, v['kind'], v['j'], v['axis'], v['paid']] for k, v in group]
        changes.append(detail)
    c.need(changes, 'no eligible solid overdraft')
    return dict(result, rows=entries), changes


def project(state, result):
    try:
        return ORIGINAL(state, result)
    except Rejected as exc:
        if str(exc) != 'opening budget':
            raise
    adjusted, changes = correct(state, result)
    cells, receipt = ORIGINAL(state, adjusted)
    receipt['projection_hash'] = receipt['raw_hash']
    receipt['raw_hash'] = digest({k:v for k,v in result.items() if k != 'calls'})
    receipt['donor_rounding'] = dict(policy=POLICY, changes=changes)
    return cells, receipt


@contextmanager
def isolated():
    """For a fresh single-experiment process only. Never attach to live worlds."""
    c.need(c.project is ORIGINAL, 'projection already wrapped')
    with patch.object(c, 'project', project):
        yield
