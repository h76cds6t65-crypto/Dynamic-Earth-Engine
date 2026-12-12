"""Pinned return controls from actual native histories and independent geometry."""
import copy
from dataclasses import replace
import tempfile

from src.m0 import digest
from src.multi_domain_geometry_candidate import layout
from src.physical_durable_candidate import clock
from src.regional_revisit_candidate import revisits
from tools.experiment_m0r172_geometry import oracle_view, reject
from tools.experiment_m0r182_multidomain import fixture, requests
from tools.experiment_m0r193_scale import group, setup, unchanged
from tools.experiment_m0r199_affine import main, paired


def entries(data, mem, sources, plan):
    rr = requests(data, mem)
    order = (0,1,0,2,3,4,5,4,6,7,8,9,10,11,6,12,13,14,15,16,17,12)
    return tuple((replace(plan), copy.deepcopy(sources), rr[i]) for i in order)


def verify(data, mem, batch, result):
    counts = dict(visible=0, hidden=0, unknown=0, same=0, later=0, changed=0)
    rows = result['frames']
    for index, (entry, frame) in enumerate(zip(batch, rows, strict=True)):
        tick, seqs, rect = entry[-1]
        previous = next((k for k in reversed(range(index)) if batch[k][-1][2] == rect), None)
        assert frame['previous_index'] == previous
        assert frame['tick'] == tick and frame['viewport_nm'] == tuple(rect)
        assert frame['previous_pins'] == (rows[previous]['pins'] if previous is not None else None)
        if previous is not None:
            counts['same' if rows[previous]['tick'] == tick else 'later'] += 1
        actual = {}
        for member, domain, pin in zip(mem, data, frame['pins'], strict=True):
            ident, states = domain[6], domain[9]
            seq = seqs[ident]
            st = states[seq]
            v, t = clock(st)
            assert tick == t and pin == (ident,seq,v,digest(st),seq == 2)
            dx, dy, _ = member['offset_nm']
            x, y, w, h = rect
            local = [x-dx,y-dy,w,h]
            visible, unknown, all_stocks = oracle_view(domain[2], st, local)
            if previous is not None:
                old = states[batch[previous][-1][1][ident]]
                old_stocks = oracle_view(domain[2], old, local)[2]
            for key, water in all_stocks.items():
                flag = None if key in unknown else key in visible
                delta = water-old_stocks[key] if previous is not None else None
                counts[{None:'unknown', True:'visible', False:'hidden'}[flag]] += 1
                counts['changed'] += int(delta not in (None, 0))
                actual[ident,key] = water, flag, delta
        assert len(actual) == len(frame['rows'])
        for ident, key, water, flag, delta in frame['rows']:
            values = actual.pop((ident,key))
            assert (water,delta) == (values[0],values[2]) and flag is values[1]
    assert min(counts.values()) > 0
    return counts


def controls(plan, mem, batch):
    _, s, (t, seq, rect) = batch[-1]
    a, b = list(s)[:2]
    decl, cap = s[a]
    moved = copy.deepcopy(mem)
    moved[-1]['offset_nm'][0] += 123
    changed = layout('m182-explicit-shared-frame', moved)
    bad = [(), batch*3, (batch[-1], batch[0])]
    for alt in (changed, replace(plan, payload=changed.payload)):
        bad.append((*batch[:-1], (alt, s, batch[-1][-1])))
    for source in ({}, {**s, a:s[b]}, {**s, a:(replace(decl, payload='{}'),cap)},
                   {**s, a:(decl, replace(cap, payload='{}'))},
                   {**s, a:(decl, replace(cap, pin='f'*64))}, {**s, a:list(s[a])}):
        bad.append((*batch[:-1], (plan, source, batch[-1][-1])))
    for query in ((None,seq,rect), (False,seq,rect), (t+1,seq,rect), (t,{},rect),
                  (t,{**seq,a:1},rect), (t,{**seq,a:True},rect), (t,seq,[]), (t,rect)):
        bad.append((*batch[:-1], (plan,s,query)))
    for fast in (False, True):
        for invalid in bad:
            reject(lambda:revisits(plan.pin, invalid, batched=fast))
        reject(lambda:revisits('0'*64,batch,batched=fast))
    return len(bad)+1


def science():
    cases = []
    with tempfile.TemporaryDirectory() as root:
        data, mem, sources, plan = fixture(root)
        for n in (4, 8, 32):
            if n != 4:
                data.extend(setup(root, i) for i in range(len(data), n))
                mem, (plan, _, sources, _) = group(data, 2)
            batch = entries(data, mem, sources, plan)
            ref = revisits(plan.pin, batch)
            assert ref == revisits(plan.pin, batch, batched=True)
            counts = verify(data, mem, batch, ref)
            if n == 4:
                rejected = controls(plan, mem, batch)
                assert ref == revisits(plan.pin, batch, batched=True)
            cases.append(dict(domains=n, frames=len(batch), pin=digest(ref), **counts))
        unchanged(data)
    return dict(cases=cases, rejected_per_arm=rejected, db_unchanged=len(data))


def cost():
    with tempfile.TemporaryDirectory() as root:
        data, mem, sources, plan = fixture(root)
        batch = entries(data, mem, sources, plan)
        def run(kind):
            return revisits(plan.pin, batch, batched=kind == 'batch')
        result = paired(run, 'single', 'batch')
        unchanged(data)
        return dict(result, pin=digest(run('batch')), domains=4, frames=len(batch))


if __name__ == '__main__':
    main(science, cost)
