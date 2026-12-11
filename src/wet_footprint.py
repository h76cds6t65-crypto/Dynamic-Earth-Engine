"""Exact read-only grid-cell wet footprint; no subcell geometry inference."""
from fractions import Fraction
from bisect import bisect_right

THRESHOLDS = (0, 1, 10, 100)

class Footprint:
    def __init__(self, ids, area_mm2, density, baseline_water, baseline_sea):
        self.ids = tuple(ids)
        if not self.ids or len(set(self.ids)) != len(self.ids) or any(type(x) is not str for x in self.ids):
            raise ValueError('cell IDs')
        if any(type(x) is not int or x <= 0 for x in (area_mm2, density)):
            raise ValueError('area/density')
        self.area = area_mm2
        self.den = area_mm2*density*1000
        self.cuts = (1, *(k*self.den for k in THRESHOLDS[1:]))
        self.all = (1 << len(self.ids))-1
        self.positions = {k:1 << i for i,k in enumerate(self.ids)}
        initial, sea = self._masks(baseline_water, baseline_sea)
        self.land = self.all ^ sea
        self.base = tuple(x & self.land for x in initial)

    def _validate(self, water, sea):
        if set(water) != set(self.ids) or any(type(v) is not int or v<0 for v in water.values()):
            raise ValueError('invalid stock or grid')
        sea = tuple(sea)
        if len(set(sea))!=len(sea) or not set(sea)<=self.positions.keys():
            raise ValueError('invalid sea mask')
        return sea

    def _masks(self, water, sea):
        sea = self._validate(water, sea)
        wet = [0]*len(self.cuts)
        for key, value in water.items():
            bit = self.positions[key]
            for i in range(bisect_right(self.cuts, value)):
                wet[i] |= bit
        return tuple(wet), sum(self.positions[k] for k in sea)

    def observe(self, water, sea):
        wet, ocean = self._masks(water, sea)
        return tuple(dict(baseline_land_wet=w&self.land, baseline_wet_still=w&b,
                          newly_wet=w&self.land&~b, current_nonsea_wet=w&~ocean,
                          current_sea=ocean, baseline_land_now_sea=self.land&ocean,
                          wet_sea=w&ocean, all_wet=w) for w,b in zip(wet,self.base))

    def cells(self, mask):
        return [k for k in self.ids if mask & self.positions[k]]

    def area_mm2(self, mask):
        return mask.bit_count()*self.area

    def reference(self, water, sea):
        sea=set(self._validate(water,sea)); land=set(self.cells(self.land)); out=[]
        for cut, b in zip(THRESHOLDS,self.base):
            wet={k for k,v in water.items() if (Fraction(v,self.den)>0 if cut==0 else Fraction(v,self.den)>=cut)}
            base=set(self.cells(b))
            groups=dict(baseline_land_wet=wet&land,baseline_wet_still=wet&base,newly_wet=wet&land-base,
                        current_nonsea_wet=wet-sea,current_sea=sea,baseline_land_now_sea=land&sea,
                        wet_sea=wet&sea,all_wet=wet)
            out.append({key:sum(self.positions[k] for k in s) for key,s in groups.items()})
        return tuple(out)

def summarize(observations, area_mm2):
    if not observations: raise ValueError('empty sequence')
    for i,(version,tick,groups) in enumerate(observations):
        if type(version) is not int or type(tick) is not int or min(version,tick)<0 or (i and (version!=observations[i-1][0]+1 or tick<observations[i-1][1])):
            raise ValueError('noncontiguous version/time')
    result=[]
    for k in range(len(THRESHOLDS)):
        summary={}
        for key in observations[0][2][k]:
            union=0; peak=-1; ties=[]
            for version,tick,groups in observations:
                mask=groups[k][key]; union|=mask; count=mask.bit_count()
                if count>peak: peak=count; ties=[]
                if count==peak: ties.append([version,tick])
            summary[key]=dict(peak_area_mm2=peak*area_mm2,union_area_mm2=union.bit_count()*area_mm2,peak_versions_ticks=ties,union_mask=union)
        result.append(summary)
    return result
