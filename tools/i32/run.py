import json,sys
from m1_coast_transport import Transport
from m1_coast_original_gate import run
with Transport():
    print(json.dumps(run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3])),sort_keys=True))
