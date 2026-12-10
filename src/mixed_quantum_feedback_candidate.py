"""Bounded fixed-scale diagnostic for prescribed nonnegative solid transfers.
Remainder is numerical history, not mass. No runtime/authority integration.
"""
from fractions import Fraction as F
from src.mixed_quantum_candidate import floor


def integer_proposals(stock, demands, debts, scale):
    if type(scale) is not int or scale <= 0 or type(stock) is not int or stock < 0:
        raise ValueError('scale/stock')
    if set(demands)!=set(debts) or any(type(v) is not int or v<0 for v in demands.values()) or any(type(v) is not int or not 0<=v<scale for v in debts.values()):
        raise ValueError('demand/debt')
    if sum(demands.values())>stock*scale:
        raise ValueError('prescribed donor budget')
    transfers={}; remainder={}
    for k in sorted(demands):
        transfers[k],remainder[k]=divmod(demands[k]+debts[k],scale)
    if sum(transfers.values())>stock:
        raise ValueError('feedback donor budget; caller retains old snapshot')
    return transfers,remainder


def fraction_proposals(stock, demands, debts, scale):
    """Slow reference using exact rational arithmetic for same domain."""
    if sum(demands.values())>stock*scale:
        raise ValueError('prescribed donor budget')
    x={k:F(v,scale)+F(debts[k],scale) for k,v in demands.items()}
    transfers={k:floor(v) for k,v in x.items()}
    if sum(transfers.values())>stock:
        raise ValueError('feedback donor budget; caller retains old snapshot')
    rem={k:(v-transfers[k])*scale for k,v in x.items()}
    assert all(v.denominator==1 for v in rem.values())
    return transfers,{k:int(v) for k,v in rem.items()}


def cancel(debts, keys, reason):
    """Explicit cancellation; no stock change. Caller logs receipt."""
    if reason not in ('dry','exhausted','reversal') or not set(keys)<=set(debts):
        raise ValueError('reset reason/key')
    result=dict(debts); receipt={}
    for k in sorted(set(keys)):
        receipt[k]=result[k];result[k]=0
    return result,{'reason':reason,'cancelled_subunits':receipt}
