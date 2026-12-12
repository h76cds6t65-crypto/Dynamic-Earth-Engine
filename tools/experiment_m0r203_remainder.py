"""Independent cumulative-error checks and same-fixture original salt outcomes."""
from fractions import Fraction as F
from dataclasses import astuple
from itertools import product
from math import floor

from src.estuary_interface_candidate import BASIS
from src.ocean_basis_candidate import PASSIVE
from src.ocean_remainder_candidate import Pair, Salt, advance, initialize
from tools.experiment_m0r192_basis import fixtures, native
from tools.experiment_m0r199_affine import main, paired, signature


def seeds():
    for i, (rows, air, pulse, swap, heat) in enumerate(fixtures()):
        init, air, _ = native(rows, air, 0, pulse, 0, heat)
        state = initialize('M192-'+str(i), init, swap, BASIS, PASSIVE)
        yield state, init, air


def examples():
    # capacities, swap, salt inventories, step count
    for i, (a,b,m,u,l,count) in enumerate((
        (100,100,1,1,0,512), (5,8,5,5,0,96), (8,8,8,8,0,64),
        (4,4,2,1,0,32), (4,4,2,0,1,32), (12,9,0,10,3,64),
        (9,15,3,3,5,32), (52,90,1,1,1,512), (13,14,12,10,2,128),
    )):
        yield Salt(Pair('control-'+str(i), a,b,m), 0, u,l,0), count


def feasible():
    checked = 0
    for a,b in product(range(1, 6), repeat=2):
        d = a*b
        for m in range(min(a,b)+1):
            p = Pair('grid',a,b,m)
            for u,l in product(range(a+1), range(b+1)):
                options = {(x,y) for x,y in product(range(m+1),repeat=2)
                           if x<=u and m-x<=a-u and y<=l and m-y<=b-l}
                for r in range(-(d//2), (d+1)//2):
                    st = Salt(p,1,u,l,r)
                    new, up, down = advance(p,1,st,integer=True)
                    assert (up,down) in options
                    q = m*(F(u,a)-F(l,b))+F(r,d)
                    assert up-down == floor(q+F(1,2)) and F(new.remainder,d) == q-up+down
                    checked += 1
    return checked


def check(start, count, original=None):
    p = start.pair
    a,b,m = p.upper_ng,p.lower_ng,p.swap_ng
    f = 1-F(m,a)-F(m,b)
    equilibrium = F(a*(start.upper+start.lower),a+b)
    requested, delivered, bound_sum = F(0), 0, F(0)
    worst, total, old_total, old_worst = F(0), F(0), F(0), F(0)
    idle = old_idle = exhausted = worse = ties = 0
    prev = start
    frames = []
    for i in range(count):
        next_state, up, down = advance(p,i,prev,integer=True)
        assert (next_state,up,down) == advance(p,i,prev)
        u,l = prev.upper, prev.lower
        d = m*(F(u,a)-F(l,b))
        requested += d
        delivered += up-down
        rem = F(next_state.remainder,a*b)
        assert requested-delivered == rem and -F(1,2) <= rem < F(1,2)
        assert next_state.upper == u-up+down and next_state.lower == l-down+up
        assert next_state.upper+next_state.lower == start.upper+start.lower
        assert a-next_state.upper == a-u-(m-up)+(m-down)
        assert b-next_state.lower == b-l-(m-down)+(m-up)
        assert 0<=up<=u and 0<=down<=l and 0<=m-up<=a-u and 0<=m-down<=b-l
        exhausted += (up > 0 and up == u) or (down > 0 and down == l)
        idle += int(d != 0 and up == down)
        ties += rem == -F(1,2)
        exact = equilibrium + (start.upper-equilibrium)*f**(i+1)
        error = abs(next_state.upper-exact)
        assert error <= (1+(1-f)*bound_sum)/2
        if f >= 0:
            assert error <= 1
        bound_sum = 1+abs(f)*bound_sum
        worst, total = max(worst,error), total+error
        baseline = None
        if original is not None:
            rows, air = original
            base = rows['upper']['salt_ng']
            updated, air, _ = native(rows, air, i+1, 0, m, 0)
            original = updated, air
            baseline = updated['upper']['salt_ng']
            old_idle += int(m>0 and base==baseline and base*b!=updated['lower']['salt_ng']*a)
            old_err = abs(baseline-exact)
            old_total, old_worst = old_total+old_err, max(old_worst,old_err)
            worse += error > old_err
        frames.append((next_state.upper, next_state.lower, up, down, next_state.remainder, baseline))
        prev = next_state
    return dict(initial=astuple(start), factor=str(f), steps=count, stationary=idle,
                original_stationary=old_idle, exhausted=exhausted, ties=ties, worse_steps=worse,
                max_error=str(worst), original_max_error=str(old_worst), sum_error=str(total),
                original_sum_error=str(old_total), final_remainder=str(requested-delivered),
                frames=frames)


def science():
    rows = [check(st, 12, (init,air)) for st, init, air in seeds()]
    extra = [check(st,count) for st,count in examples()]
    def total(key):
        return sum(r[key] for r in rows)
    assert total('original_stationary') == 153 and len(rows) == 68
    assert sum(r['exhausted'] for r in extra) > 0 and sum(r['ties'] for r in extra) > 0
    stats = {k:total(k) for k in ('steps','original_stationary','stationary','worse_steps')}
    for prefix in ('original_', ''):
        stats[prefix+'mean_abs_ng'] = float(sum(F(r[prefix+'sum_error']) for r in rows)/total('steps'))
        stats[prefix+'max_abs_ng'] = float(max(F(r[prefix+'max_error']) for r in rows))
    return dict(matched=stats, cases=len(rows), exhaustive=feasible(), controls=len(extra),
                control_steps=sum(r['steps'] for r in extra),
                exhausted=sum(r['exhausted'] for r in extra), ties=sum(r['ties'] for r in extra),
                controls_max_abs_ng=max(float(F(r['max_error'])) for r in extra),
                witness_hash=signature([r['frames'] for r in rows+extra]), outputs=rows+extra)


def cost():
    cases = [(st,12) for st,_,_ in seeds()] + list(examples())
    def run(mode):
        logs = []
        for st,n in cases:
            frames = []
            for i in range(n):
                st, up, down = advance(st.pair, i, st, integer=mode == 'integer')
                frames.append((st,up,down))
            logs.append(frames)
        return logs
    return dict(paired(run, 'fraction', 'integer'), cases=len(cases), steps=sum(n for _,n in cases))


if __name__ == '__main__':
    main(science, cost)
