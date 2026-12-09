"""E281 limited archive-backed audit; evidence contains hashes, not redistributed originals."""
import json
from pathlib import Path
from src import historical_precedence as h
from src.m0 import Rejected
GUIDE=Path(__file__).resolve().parents[1]/'guidance/Dynamic_Earth_Engine_v0.11.zip'

def summarize(r):
    return {k:({'version':v.version,'path':v.path,'sha256':v.sha256,'archive_sha256':v.archive_sha256} if isinstance(v,h.Original) else v) for k,v in r.items() if k not in ('authority_row','disposition')}

def main():
    s=h.load(GUIDE); cases=[]; denied=[]
    for key in sorted(h.RULES):
        a,v,p,c,t=key
        r=s.resolve(*key); cases.append({'key':key,'result':summarize(r)})
        for bad in ((a,v,p,c,t+'!'),(a,v,c,p,t),(a,'v0.01',p,c,t),(a,h.CURRENT,p,c,t),('F99',v,p,c,t)):
            try:s.resolve(*bad)
            except Rejected:denied.append(bad)
            else:raise AssertionError(bad)
    print(json.dumps({'inventory':s.inventory(),'cases':cases,'rejected':denied,'scope':'verified historical archive snapshot; listed clarifications only; no formal gate promotion'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
