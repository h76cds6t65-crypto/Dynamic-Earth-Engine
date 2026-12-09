from dataclasses import asdict
import json
from src.population_food_candidate import Event, season
from tools.experiment_m0r41_food import fixture

EVENTS = (Event('birth','A',2), Event('mature','A',1), Event('migrate','A',2,'adult','B'), Event('death','B',1))
CEILINGS = {'A':1000000,'B':500000}

if __name__ == '__main__':
    v,r=season(fixture(),EVENTS,CEILINGS)
    print(json.dumps(dict(events=[asdict(e) for e in EVENTS],ceilings=CEILINGS,rows=r,final=[asdict(x) for x in v],enumerated_cases=sum((n+1)*(3*n+1) for n in range(13))),sort_keys=True,separators=(',',':')))
