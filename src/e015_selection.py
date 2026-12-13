"""Read-only selection of synthetic GEO10 points in an explicitly pinned catalog."""
import math
from src import globe_local_candidate as geo
from src.m0 import digest
from src.micro_world_map import require

EPS=1e-7

class Picker:
    def __init__(self,publisher,expected):
        pin,catalog=publisher.read()
        require(pin==expected and digest(catalog)==pin,'snapshot pin')
        self._pin=pin
        self._catalog=catalog

    def select(self,patch,view,point,expected):
        require(expected==self._pin,'snapshot pin')
        require(type(patch) is str and patch in self._catalog['patches'],'patch')
        require(view in ('plane','globe'),'view')
        require(type(point) in (tuple,list) and len(point)==3 and all(geo.finite(x) for x in point),'point')
        p=self._catalog['patches'][patch]; q=p['projection']
        m=p['local']['terrain']['layers']['mesh']['content']
        enu=tuple(point) if view=='plane' else geo.inverse(q['frame'],point)
        rows,cols,side=m['rows'],m['cols'],m['side_mm']/1000
        a=enu[0]+cols*side/2; b=rows*side/2-enu[1]
        require(EPS<a<cols*side-EPS and EPS<b<rows*side-EPS,'outside grid')
        require(abs(a-round(a/side)*side)>EPS and abs(b-round(b/side)*side)>EPS,'ambiguous edge')
        r,c=math.floor(b/side),math.floor(a/side)
        item=q['cells'][f'r{r}c{c}']; binding=q['binding']
        return (self._pin,patch,item['id'],digest(q['identity']),binding['source_hash'],binding['version'],binding['tick_ns'],enu)
