import json
from dataclasses import asdict
from src.land_cover_candidate import Cell, World
from src.seasonal_food_candidate import Village, Parameters, advance_pair

CEILINGS=({'A':1000000,'B':500000},{'A':2000000,'B':2000000},
          {'A':750000,'B':400000},{'A':2000000,'B':2000000})


def fixture():
    return (Village('A',10,4,World((Cell('A/0',10000,6000,4000,0,60000000),)),500000),
            Village('B',12,5,World((Cell('B/0',10000,8000,2000,0,80000000),)),100000))


def run():
    villages=fixture(); initial=tuple(asdict(v) for v in villages); seasons=[]
    for ceilings in CEILINGS:
        villages,rows=advance_pair(villages,ceilings)
        seasons.append(rows)
    return dict(scope='offline non-water synthetic four seasons; no calendar or agronomy claim',
                parameters=asdict(Parameters()),initial=initial,seasons=seasons,
                final=tuple(asdict(v) for v in villages))

if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
