"""Isolated M209 method for the M166 protocol. Never selected by default."""
from src import physical_durable_candidate as db
from src.m0 import canonical, digest
from src.natural import need


class PinWorld(db.World):
    def _advance(self, state, seq, terminal, cmd):
        self._command(cmd)
        v, t = db.clock(state)
        need(not terminal, 'terminal biomass state; reentry blocked')
        need((cmd['seq'],cmd['before'],cmd['version'],cmd['tick']) ==
             (seq,digest(state),v,t), 'stale state')
        is_water = cmd['kind'] == 'water'
        native = (db.water_step if is_water else db.bio_step)(self.contact, state, cmd['forcing'])
        final = native['state']
        nv, nt = db.clock(final)
        stages = native['stages']
        need(len(stages) == (6 if is_water else 8)
             and (stages[0][0],stages[0][2]) == (t,v)
             and (stages[-1][1],stages[-1][3]) == (nt,nv), 'stage bounds')
        need(all(a[0] < a[1] and a[3] == a[2]+1 for a in stages)
             and all(a[1] == b[0] and a[3] == b[2] for a,b in zip(stages,stages[1:])),
             'stage chain')
        # Re-hash the input after physics. The precondition alone cannot detect mutation.
        before = digest(state)
        need(native['start_pin'] == before, 'native pins/residual')
        after = digest(final)
        need(native['end_pin'] == after and not any(native['residual'].values()),
             'native pins/residual')
        terminal = not is_water
        wire = canonical(dict(identity=self.identity, seq=seq+1, command_pin=digest(cmd),
                              before=before, after=after, start_version=v, end_version=nv,
                              start_tick=t, end_tick=nt, terminal=terminal, native=native))
        return final, wire, int(terminal)
