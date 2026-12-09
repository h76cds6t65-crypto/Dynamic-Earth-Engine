"""Offline C04/ECO dry-mass and area candidate; no runtime authority."""
from dataclasses import dataclass, replace


def integer(v):
    if type(v) is not int or v < 0:
        raise ValueError('nonnegative integer required')
    return v


@dataclass(frozen=True)
class Cell:
    id: str
    area_m2: int
    forest_m2: int
    crop_m2: int
    fallow_m2: int
    standing_g: int

    def __post_init__(self):
        if type(self.id) is not str or not self.id or len(self.id)>80:
            raise ValueError('cell id')
        for v in (self.area_m2,self.forest_m2,self.crop_m2,self.fallow_m2,self.standing_g):
            integer(v)
        if not self.area_m2 or self.forest_m2+self.crop_m2+self.fallow_m2 != self.area_m2:
            raise ValueError('cell area ledger')
        if not self.forest_m2 and self.standing_g:
            raise ValueError('standing stock without forest')


@dataclass(frozen=True)
class World:
    cells: tuple
    wood_g: int=0
    slash_g: int=0
    work_left: int=0
    version: int=0

    def __post_init__(self):
        for v in (self.wood_g,self.slash_g,self.work_left,self.version): integer(v)
        if type(self.cells) is not tuple or not self.cells or len(self.cells)>4096 or any(type(c) is not Cell for c in self.cells):
            raise ValueError('cell tuple')
        ids=tuple(c.id for c in self.cells)
        if ids != tuple(sorted(set(ids))): raise ValueError('unique sorted ids')


def totals(w):
    return {k:sum(getattr(c,k) for c in w.cells) for k in ('area_m2','forest_m2','crop_m2','fallow_m2','standing_g')} | {'wood_g':w.wood_g,'slash_g':w.slash_g,'dry_total_g':sum(c.standing_g for c in w.cells)+w.wood_g+w.slash_g}


def convert(w, cell_id, operation, area_m2):
    """Pure candidate transition; caller must supply accepted request, not authorization."""
    integer(area_m2)
    if not area_m2 or type(cell_id) is not str or operation not in ('clear','abandon'):
        raise ValueError('invalid request')
    i=next((i for i,c in enumerate(w.cells) if c.id==cell_id),None)
    if i is None: raise ValueError('unknown cell')
    c=w.cells[i]; cost=area_m2*(2 if operation=='clear' else 1)
    if cost>w.work_left: raise ValueError('work budget')
    removed=wood=slash=0
    if operation=='clear':
        if area_m2>c.forest_m2: raise ValueError('forest area overdraw')
        removed=c.standing_g*area_m2//c.forest_m2
        wood=removed*3//5; slash=removed-wood
        nxt=replace(c,forest_m2=c.forest_m2-area_m2,crop_m2=c.crop_m2+area_m2,standing_g=c.standing_g-removed)
    else:
        if area_m2>c.crop_m2: raise ValueError('crop area overdraw')
        nxt=replace(c,crop_m2=c.crop_m2-area_m2,fallow_m2=c.fallow_m2+area_m2)
    out=World(w.cells[:i]+(nxt,)+w.cells[i+1:],w.wood_g+wood,w.slash_g+slash,w.work_left-cost,w.version+1)
    # Enforced local balance; global aggregate verified independently by caller/tests.
    if nxt.area_m2!=c.area_m2 or c.standing_g!=nxt.standing_g+wood+slash or out.work_left+cost!=w.work_left:
        raise ArithmeticError('ledger failure')
    receipt={'version_before':w.version,'version_after':out.version,'cell_id':cell_id,'operation':operation,'area_m2':area_m2,'work_units':cost,'removed_g':removed,'wood_g':wood,'slash_g':slash}
    return out,receipt
