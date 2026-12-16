"""Compare physical receipts from independent genesis, excluding new zero count only."""
import json,sqlite3,sys
from pathlib import Path
old,new=map(Path,sys.argv[1:]);result={}
for f in (1,2,4):
    def rows(root):
        p=root/f'f{f}.sqlite'
        with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
            return [json.loads(r) for r, in db.execute('SELECT receipt FROM journal21 ORDER BY version')]
    a,b=rows(old),rows(new); assert len(b)<=len(a)
    matched=0
    for x,y in zip(a,b):
        for e in y['effects']:
            e['receipt'].pop('zero_packets_removed',None)
        assert x['effects']==y['effects'],(f,matched)
        matched+=1
    result[str(f)]=dict(matched_physical_commands=matched,scope='effects equality excluding new zero-count field; identity/state hash differ')
print(json.dumps(result,sort_keys=True))
