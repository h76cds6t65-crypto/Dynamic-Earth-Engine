"""Isolated stationary periodic tracer benchmark; no runtime imports this candidate."""
from src import natural as n, coastal_reference as ref


def plan(size, water, flux):
    n.need(type(size) is int and 3 <= size <= 1024, 'ring size')
    n.bounded(water); n.bounded(flux)
    n.need(0 < flux < water, 'ring flux')
    keys=tuple(f'c{i:04d}' for i in range(size))
    next_keys=keys[1:]+keys[:1]
    faces=tuple(tuple(sorted((a,b))) for a,b in zip(keys,next_keys))
    moves=tuple(dict(source=a,destination=b,amount_ng=flux,mode='internal') for a,b in zip(keys,next_keys))
    return keys,faces,moves


def evolve(stock, water, flux, steps, *, indexed=True):
    n.need(type(steps) is int and 0 <= steps <= 4096, 'ring steps')
    n.need(isinstance(stock,(list,tuple)), 'ring stock')
    keys,faces,moves=plan(len(stock),water,flux)
    for v in stock:n.bounded(v)
    total=sum(stock);n.bounded(total)
    amounts=tuple(stock); history=[]
    if indexed:
        for _ in range(steps):
            sent=tuple(v*flux//water for v in amounts)
            amounts=tuple(v-q+incoming for v,q,incoming in zip(amounts,sent,sent[-1:]+sent[:-1]))
            n.need(sum(amounts)==total and all(0<=v<=n.MAX for v in amounts),'ring balance')
            history.append((amounts,tuple((a,m['destination'],q) for a,m,q in zip(keys,moves,sent) if q)))
    else:
        w=dict.fromkeys(keys,water); state=dict(zip(keys,amounts))
        for _ in range(steps):
            state,receipt=ref.tracer(w,w,state,moves,(),faces)
            amounts=tuple(state[k] for k in keys)
            n.need(sum(amounts)==total,'ring balance')
            history.append((amounts,tuple((m['source'],m['destination'],m['amount_ng']) for m in receipt['transfers'])))
    return amounts,history
