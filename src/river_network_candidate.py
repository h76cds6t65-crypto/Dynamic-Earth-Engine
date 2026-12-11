"""Offline linear-reservoir DAG routing; not calibrated hydraulic travel time."""
from dataclasses import dataclass
from collections import deque
from src.natural import need, bounded
from src.catchment_exchange import exchange

@dataclass(frozen=True, slots=True, init=False)
class RiverPlan:
    nodes: tuple
    arcs: tuple
    min_tau_ns: int | None

    def __init__(self, rows):
        need(type(rows) in (tuple,list) and bool(rows), 'network rows')
        mapping={}
        for row in rows:
            need(type(row) in (tuple,list) and len(row)==3,'network row')
            k,d,tau=row
            need(type(k) is str and k and k not in mapping,'node id')
            need((d is None and tau is None) or (type(d) is str and d and d!=k and type(tau) is int and 0<tau<=2**63-1),'route/tau')
            mapping[k]=(d,tau)
        nodes=tuple(sorted(mapping)); arcs=tuple((k,*mapping[k]) for k in nodes if mapping[k][0] is not None)
        indegree=dict.fromkeys(nodes,0)
        for k,d,tau in arcs:
            need(d in mapping,'unknown downstream');indegree[d]+=1
        q=deque(k for k in nodes if indegree[k]==0);seen=0
        while q:
            k=q.popleft();seen+=1;d,_=mapping[k]
            if d is not None:
                indegree[d]-=1
                if indegree[d]==0:q.append(d)
        need(seen==len(nodes),'cyclic river network')
        object.__setattr__(self,'nodes',nodes);object.__setattr__(self,'arcs',arcs)
        object.__setattr__(self,'min_tau_ns',min((t for _,_,t in arcs),default=None))

    def step(self, stocks, start_ns, end_ns):
        need(type(start_ns) is int and type(end_ns) is int and 0<=start_ns<end_ns,'interval')
        dt=end_ns-start_ns
        need(self.min_tau_ns is None or dt<=self.min_tau_ns,'linear step bound')
        need(type(stocks) is dict and set(stocks)==set(self.nodes),'network stock IDs')
        for v in stocks.values():bounded(v)
        edges=[(k,k,d,stocks[k]*dt//tau) for k,d,tau in self.arcs]
        return exchange(stocks,edges,start_ns,end_ns)

def step(rows, stocks, start_ns, end_ns):
    return RiverPlan(rows).step(stocks,start_ns,end_ns)
