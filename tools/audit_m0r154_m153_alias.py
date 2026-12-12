"""Independently reproduce historical input-alias defect without changing M153."""
from pathlib import Path
from copy import deepcopy
import json
from src.m0 import digest
from tools import experiment_m0r153_soil_aquifer as old


def main():
    archived=json.loads(Path('evidence/M0R153-soil-aquifer.json').read_bytes())
    original=json.loads(json.dumps(old.science())); assert original==archived
    source=Path(old.__file__).read_text()
    needle='rows.append(dict(inputs=[s,f],result=a))'
    assert source.count(needle)==1
    # Isolated experiment: retain input snapshots at the instant of acceptance.
    ns={'__name__':'m154_alias_control','deepcopy':deepcopy}
    exec(compile(source.replace(needle,'rows.append(dict(inputs=deepcopy([s,f]),result=deepcopy(a)))'),old.__file__,'exec'),ns)
    fixed=json.loads(json.dumps(ns['science']()))
    diff=[i for i,(a,b) in enumerate(zip(archived['rows'],fixed['rows'])) if a!=b]
    assert diff==[204]
    assert all(a['result']==b['result'] for a,b in zip(archived['rows'],fixed['rows']))
    assert all(r['inputs'][1]['pin']==digest(r['inputs'][0]) for r in fixed['rows'])
    a,b=archived['rows'][204],fixed['rows'][204]
    return dict(scope='HISTORICAL_FIXTURE_ALIAS_DIAGNOSTIC_NOT_REPLACEMENT',changed_rows=diff,all_results_equal=True,archived_state_pin=digest(a['inputs'][0]),original_forcing_pin=a['inputs'][1]['pin'],replayed_state_pin=digest(b['inputs'][0]),archived=a,replayed=b)

if __name__=='__main__':print(json.dumps(main(),sort_keys=True,separators=(',',':')))
