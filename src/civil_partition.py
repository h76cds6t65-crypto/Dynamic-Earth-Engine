"""Trusted-host E049 row proposals; coordinator alone publishes staged state."""
from copy import deepcopy
from src import demography as demo, road_villages as v
from src.natural import bounded, need
from src.partition_reference import gather, policy


def _row(item):
    key, old, share, cap, load, reserved, flooded, cycle = item
    # Input is already isolated by the coordinator. Copy only the mutated map.
    row = dict(old, demography=dict(old['demography']))
    harvested = share * v.FOOD
    required = old['population'] * v.FOOD
    served = min(required, old['grain_g'] + harvested - reserved)
    increments = dict(grain_g=harvested-served, harvest_g=harvested,
        consumed_g=served, shortage_g=required-served, work_ns=share*v.WORK,
        irrigation_ng=share*v.WATER, capacity_slots=cap, loading_slots=load)
    for field, delta in increments.items():
        row[field] = bounded(old[field] + delta)
    row['demography']['person_cycles'] = bounded(old['demography']['person_cycles'] + old['population'])
    row['demography']['adult_cycles'] = bounded(old['demography']['adult_cycles'] + demo.adults(old))
    row['health'], row['dependents'], fed = demo.feed(old, served, cycle)
    receipt = dict(health_before=demo.distribution(old), health_after=demo.distribution(row),
        named_fed=fed, capacity_slots=cap, loading_slots=load, harvest_g=harvested,
        consumed_g=served, shortage_g=required-served, work_ns=share*v.WORK,
        irrigation_ng=share*v.WATER, plot_flooded=flooded)
    return key, row, receipt


def propose(villages, shares, caps, loads, reserved, sea, cycle, partition):
    partitions, workers = policy(partition)
    keys = sorted(villages)
    need(set(keys)==set(shares)==set(caps)==set(loads)==set(reserved), 'CIV proposal coverage')
    # Isolated inputs; no mutable shared village or cross-domain object reaches workers.
    items = [(k, deepcopy(villages[k]), shares[k], caps[k], loads[k], reserved[k],
              villages[k]['plot'] in sea, cycle) for k in keys]
    proposals = gather(items, partitions, workers, lambda batch: [_row(x) for x in batch])
    need(all(type(x) is tuple and len(x)==3 and type(x[0]) is str for x in proposals), 'CIV proposal shape')
    need(sorted(x[0] for x in proposals)==keys, 'CIV proposal coverage')
    ordered = sorted(proposals, key=lambda x:x[0])
    return {k:row for k,row,_ in ordered}, {k:rec for k,_,rec in ordered}
