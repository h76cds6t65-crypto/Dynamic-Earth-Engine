"""Exit 2: blocked; exit 1: invalid evidence. Never automatically admits."""
import argparse,json,sys
from pathlib import Path
from src.admission_audit import audit, AuditError

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--summary',action='store_true');a=p.parse_args()
    try: out=audit(a.root)
    except (AuditError,ValueError,KeyError,TypeError,OSError) as exc:
        print(json.dumps({'admission':'INVALID','reason':str(exc)}),file=sys.stderr);return 1
    if a.summary: out.pop('families')
    print(json.dumps(out,ensure_ascii=False,indent=2));return 2
if __name__=='__main__':sys.exit(main())
