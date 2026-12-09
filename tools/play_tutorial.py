"""Explicit trusted local tutorial runner. No external save is opened."""
import argparse,json
from pathlib import Path
from src.scenario_pack import load,Tutorial,MAX_BYTES

def run(pack,source,out):
    with Tutorial(pack) as t:
        while (s:=t.current()) is not None:
            print(json.dumps(s,ensure_ascii=False),file=out,flush=True)
            line=source.readline(64).strip()
            if line=='quit' or not line:return 'EXITED'
            if s['kind']=='action':
                if line!='preview':return 'STOPPED'
                r=t.preview();print(json.dumps(r),file=out,flush=True)
                if r['status']!='READY' or source.readline(64).strip()!='confirm':return 'STOPPED'
                r=t.confirm()
            else:
                if line!='next':return 'STOPPED'
                r=t.next()
            print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
            if r.get('status') in ('UNAVAILABLE','BLOCKED','PARTIAL','GOAL_UNMET'):return 'STOPPED'
        t.world.verify();return 'COMPLETE'

def main():
    import sys
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pack',type=Path);a=p.parse_args()
    with a.pack.open('rb') as f:pack=load(f.read(MAX_BYTES+1))
    print(run(pack,sys.stdin,sys.stdout))
if __name__=='__main__':main()
