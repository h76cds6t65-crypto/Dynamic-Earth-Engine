from dataclasses import asdict
import json
from test_m0r_cohort_refinement import fixture, seeded
from src.cohort_refinement_candidate import split, merge, age_inventory
from src.ecological_recovery_candidate import dry_total
from src.land_cover_candidate import totals
from dataclasses import replace

if __name__ == '__main__':
    s=fixture(); n,r=split(s,'p'); m,_=merge(n,r)
    count=0
    for a in seeded():
        b,q=split(a,'p'); c,_=merge(b,q)
        assert age_inventory(a.cohorts)==age_inventory(b.cohorts)
        assert dry_total(a)==dry_total(b) and totals(a.land)==totals(b.land)
        assert replace(c,land=replace(c.land,version=a.land.version))==a
        count+=1
    print(json.dumps(dict(initial=asdict(s),split=asdict(n),merged=asdict(m),seed=480,seeded_cases=count,
                          area_residual_m2=totals(n.land)['area_m2']-totals(s.land)['area_m2'],
                          dry_residual_g=dry_total(n)-dry_total(s),age_inventory_equal=age_inventory(s.cohorts)==age_inventory(n.cohorts)),sort_keys=True,separators=(',',':')))
