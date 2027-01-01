# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""One isolated producer window only. Full replay uses the plain controller."""
from contextlib import contextmanager
from fractions import Fraction
from threading import active_count
from coastal_amr import decode
from front import Front
from clock_front import ClockFront
from run_common import need


@contextmanager
def window_cache(core):
    """Reuse only identical wire inputs and immutable stock/layer results.
    Keep layers alive so their object identities can't be recycled.
    """
    import layered
    from src.r02_epoch_ledger import canonical
    ns = type(core).__call__.__globals__
    validate,geometry = core.validate,layered.geometry
    need(active_count()==1 and 'validate' not in vars(core) and ns['geometry'] is geometry,
         'cache isolation')
    decoded,shapes = {},{}

    def checked(state):
        key = canonical(state)
        if key not in decoded:
            decoded[key] = validate(state)
        return decoded[key]

    def shape(a,b,datum,area):
        if not (type(a) is tuple and type(b) is tuple
                and type(datum) is Fraction and type(area) is Fraction):
            return geometry(a,b,datum,area)
        key = (id(a),id(b),datum,area)
        if key not in shapes:
            shapes[key] = a,b,geometry(a,b,datum,area)
        return shapes[key][2]

    try:
        core.validate = checked
        layered.geometry = ns['geometry'] = shape
        yield
    finally:
        layered.geometry = ns['geometry'] = geometry
        del core.validate
        decoded.clear()
        shapes.clear()


class CachedFront(Front):
    def __call__(self,s,kind,q):
        if kind!='advance':
            return super().__call__(s,kind,q)
        g = self.coast.grid(decode(s['mask'],5*self.coast.factor))
        with window_cache(g.model.core):
            return super().__call__(s,kind,q)


class CachedClockFront(CachedFront,ClockFront):
    """No changes to the decision, numerical operators, ledger or receipts."""
