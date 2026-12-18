"""Prescribed sea-level events on a fresh I71 reservoir and I65 uniform coast.

Load the pinned model first. A remap uses the current bed geometry and native
wet connectivity. A newly disconnected cell retains its water. The original
core still rejects spontaneous mask changes inside an advance. No ocean mixing,
free head, interpolation across events, or changes to existing histories.
"""
from copy import copy, deepcopy
from fractions import Fraction as F

from bounded import debt_key
from finite_reservoir import FiniteReservoir, exact, flux
from friction import kinetic
from layered import decode_layers, geometry
from src import spatial
from src.coast_mixed_support import require
from src.r02_epoch_ledger import pin
from src.r02_joint_checkpoint import wire

MODEL = 'i72-prescribed-level-epochs-v1'


def level(mm):
    require(type(mm) is int and spatial.LOW <= mm <= spatial.HIGH, 'sea level range')
    return F(mm, 1000)


def graph_for(core):
    keys = core.keys
    adjacent = {k: [] for k in keys}
    boundary = set()
    for i, j, *_ in core.surface.mesh.faces:
        if j is None:
            boundary.add(keys[i])
        else:
            adjacent[keys[i]].append(keys[j])
            adjacent[keys[j]].append(keys[i])
    return keys, boundary, None, adjacent, None, None


def support(core):
    allowed = set()
    for i, k in enumerate(core.keys):
        if not core.sea[i]:
            for kind, c in [('E', 0), ('D', 1)]:
                allowed.add(debt_key((kind+':'+k, i, i, c, 1-c)))
    for fi, (i, j, *_) in enumerate(core.surface.mesh.faces):
        if j is not None:
            for a, b in [(i, j), (j, i)]:
                allowed.add(debt_key((f'T:{fi}', a, b, 1, 1)))
                if not core.sea[a] and not core.sea[b]:
                    allowed.add(debt_key((f'B:{fi}', a, b, 0, 0)))
    return allowed


class ForcedLevel:
    def __init__(self, core, water):
        require(core.level == 0 and core.allowed_debts == support(core), 'I65 starting support')
        self.base = FiniteReservoir(core, water)
        self.graph = graph_for(core)
        self.context = pin([MODEL, self.base.context])
        self.initial = dict(model=MODEL, context=self.context, tick=0, level_mm=0,
                            system=deepcopy(self.base.initial))
        self.validate(self.initial)

    def view(self, old, mm):
        sea_level = level(mm)
        core = self.base.core
        heights = {k: (geometry(a,b,d,area)[0]*1000)//1 for k, (a,b,_), d, area in
                   zip(core.keys, decode_layers(old), core.datum, core.area, strict=True)}
        wet = set(spatial.ocean_mask(heights, mm, self.graph))
        sea = tuple(k in wet for k in core.keys)
        if not mm and sea == core.sea:
            return self.base
        # All dynamic configuration is state-derived. Never mutate the live
        # model during a transition that could fail or during replay.
        adapter = copy(self.base)
        m = adapter.core = copy(core)
        m.surface = copy(core.surface)
        m.sea = m.surface.sea = sea
        m.level = sea_level
        m.allowed_debts = support(m)
        m.initial = dict(core.initial, context=pin([core.initial['context'], MODEL, mm, sea]))
        return adapter

    def validate(self, s):
        require(type(s) is dict and set(s) == set(self.initial)
                and s['model'] == MODEL and s['context'] == self.context
                and type(s['tick']) is int and s['tick'] == s['system']['tick'], 'forcing identity')
        system = s['system']
        adapter = self.view(system['core'], s['level_mm'])
        return adapter, adapter.validate(system)

    def __call__(self, s, kind, q):
        require(type(q) is dict and q.get('opening') == pin(s), 'opening')
        adapter, inventory = self.validate(s)
        ss = s['system']
        if kind == 'advance':
            require(set(q) == {'opening','dt_ns'}, 'advance request')
            result, receipt = adapter(ss, kind, dict(opening=pin(ss), dt_ns=q['dt_ns']))
            return dict(s, tick=result['tick'], system=result), receipt
        require(kind == 'remap' and set(q) == {'opening','level_mm'}, 'level request')
        mm = q['level_mm']
        level(mm)
        require(mm != s['level_mm'], 'unchanged level')
        old = ss['core']
        target = self.view(old, mm)
        m = target.core
        rows, layers = adapter.core.validate(old)
        stocks, beds, tags = list(rows), list(layers), deepcopy(old['carbon'])
        impulse = [F(0), F(0)]
        wi = wo = exported = loss = F(0)
        carbon = 0
        reset = []
        for i, k in enumerate(m.keys):
            if not m.sea[i]:
                continue
            a, b, pore = layers[i]
            h, cap = geometry(a,b,m.datum[i],m.area[i])
            volume = max(F(0), (m.level-h)*m.area[i])
            v, qx, qy, suspended = rows[i]
            delta = volume+cap-v-pore
            wi += max(F(0), delta)
            wo += max(F(0), -delta)
            impulse[0] -= qx
            impulse[1] -= qy
            loss += kinetic(v, (qx,qy))
            exported += suspended
            carbon += tags[k][1]
            reset.append([k, wire((volume-v, cap-pore, suspended)), tags[k][1]])
            tags[k][1] = 0
            stocks[i] = (volume,F(0),F(0),F(0))
            beds[i] = (a,b,cap)
        w, solid, tag = inventory
        require(wi <= w, 'insufficient opening ocean water')
        # These are sub-ng numerical feedback terms, never physical mass.
        cancelled = {k:v for k,v in old['debts'].items() if k not in m.allowed_debts}
        debts = {k:v for k,v in old['debts'].items() if k in m.allowed_debts}
        core = dict(old, context=m.initial['context'], stocks=wire(stocks), layers=wire(beds),
                    carbon=tags, debts=debts, sea_in=wire(exact(old['sea_in'])+wi),
                    sea_out=wire(exact(old['sea_out'])+wo),
                    solid_out=wire(exact(old['solid_out'])+exported),
                    carbon_out=old['carbon_out']+carbon)
        require(all(sum(v[j]-r[j] for v,r in zip(stocks,rows,strict=True)) == impulse[j-1]
                    for j in (1,2)), 'remap impulse')
        require(flux(m, old, core, dict(reset=reset)) == (wi,wo,exported,carbon), 'remap flux')
        ocean = dict(water_m3=wire(w-wi+wo), solid_kg=wire(solid+exported), carbon_ng=tag+carbon)
        new = dict(s, level_mm=mm, system=dict(ss, core=core, ocean=ocean))
        self.validate(new)
        before = {k for k,v in zip(m.keys,adapter.core.sea,strict=True) if v}
        after = {k for k,v in zip(m.keys,m.sea,strict=True) if v}
        receipt = dict(level_mm=mm, inundated=sorted(after-before), disconnected=sorted(before-after),
                       reset=reset, impulse=wire(impulse), kinetic_loss_J=wire(loss),
                       feedback_cancelled=cancelled, water_in_m3=wire(wi), water_out_m3=wire(wo),
                       solid_to_ocean_kg=wire(exported), carbon_to_ocean_ng=carbon)
        return new, receipt
