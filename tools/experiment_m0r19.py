"""Read-only committed snapshot inventory evidence; run with PYTHONPATH=tests:."""
import json
import platform
from test_m0r_state_inventory import collect

if __name__ == '__main__':
    snapshots, seen = collect()
    print(json.dumps({'snapshot_observations_including_repeats':snapshots,
                      'patterns_observed':len(seen),
                      'concrete_nodes_observed':sum(seen.values()),
                      'counts':[{'pattern':list(k),'nodes':v} for k,v in sorted(seen.items())],
                      'python':platform.python_version(),'platform':platform.platform()},indent=2))
