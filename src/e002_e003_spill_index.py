"""Optional immutable fixed-bed flood-mask threshold diagnostic, not installed."""
from dataclasses import dataclass
from heapq import heappop, heappush
from src.natural import need

@dataclass(frozen=True)
class SpillIndex:
    thresholds: tuple
    def mask(self, level):
        need(type(level) is int, 'integer level required')
        return sorted(k for k, z in self.thresholds if z <= level)

def compile_index(e, g):
    cells, boundary, _, adjacent, _, _ = g
    need(set(e)==set(cells) and all(type(z) is int for z in e.values()), 'integer grid elevations')
    adj=dict(adjacent); best={k:e[k] for k in boundary}; heap=[(v,k) for k,v in best.items()]
    from heapq import heapify
    heapify(heap)
    while heap:
        cost,k=heappop(heap)
        if best[k]!=cost:continue
        for j in adj[k]:
            v=max(cost,e[j])
            if j not in best or v<best[j]:
                best[j]=v;heappush(heap,(v,j))
    need(set(best)==set(cells),'unreachable grid')
    return SpillIndex(tuple(sorted(best.items())))
