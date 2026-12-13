"""Isolated synchronous, demand-only GEO10 observation candidate, not a scheduler."""
from src import globe_local_candidate as geo
from src.e015_selection import Picker
from src.m0 import digest
from src.micro_world_map import require
from src.terrain_bundle_candidate import Builder
from tools.experiment_m0r79_global_local import local

class Observer:
    def __init__(self, source, state, identity, frame, *, demand_only=False):
        self.builder=Builder(state,identity,digest(state))
        self.publisher=geo.Publisher(source)
        self.identity=identity.copy()
        self.frame=frame.copy()
        self.demand_only=demand_only
        self.pin=None
        self.publications=0
        self.last_version=-1

    def capture(self,state,queries):
        require(state['version']>self.last_version,'observation version order')
        queries=tuple(queries)
        require(all(q in ('globe','plane') for q in queries),'unknown view')
        if self.demand_only and not queries:
            self.last_version=state['version'];return ()
        h=digest(state)
        catalog=geo.assemble(self.publisher.source,[(self.frame,local(self.builder,state,self.identity))],str(state['tick']))
        self.pin=self.publisher.publish(catalog,self.pin)
        self.publications+=1
        self.last_version=state['version']
        if not queries:return ()
        patch=self.frame['patch'];q=catalog['patches'][patch]['projection'];center=q['vertices'][q['cells']['r4c4']['center_vertex']]
        picker=Picker(self.publisher,self.pin)
        out=[]
        for mode in queries:
            view=self.publisher.view(None if mode=='globe' else patch)
            point=center['ecef_m' if mode=='globe' else 'enu_m']
            pick=picker.select(patch,mode,point,self.pin)
            require(pick[4]==h and pick[5]==state['version'] and pick[6]==str(state['tick']),'source mismatch')
            require(view['catalog_hash']==self.pin and view['tick_ns']==str(state['tick']),'view mismatch')
            out.append((mode,digest(view),pick[:7],pick[7]))
        require(digest(state)==h,'authority mutation')
        return tuple(out)
