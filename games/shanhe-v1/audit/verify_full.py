"""Read a local full v1 package and optional chain.mjs output. Print only totals."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

game = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(game))
from src import script_rules_candidate as script


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--generated",type=Path)
    args=parser.parse_args()
    base=args.root.resolve()
    manifest=(base/"SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    expected={p:h for h,p in (entry.split('  ',1) for entry in manifest)}
    if len(expected)!=478 or len(manifest)!=478:
        raise ValueError("expected 478 payloads")
    for name, h in expected.items():
        path=(base/name).resolve()
        if not path.is_relative_to(base) or sha256(path.read_bytes()).hexdigest()!=h:
            raise ValueError("manifest mismatch")
    read=lambda f:json.loads(f.read_bytes())
    packs=sorted((base/'packs').glob('*.json'))
    if len(packs)!=5 or any(script.validate(read(p))[0] for p in packs):
        raise ValueError("script pack validation failed")
    history=read(base/'page/history.json')
    logs=read(base/'page/ledger.json')['log']
    years=history['U'][2]
    # 9999 means the county never reached writing. Only a transition to 4 counts.
    raw_flags=0
    mismatch=0
    for g,year in zip(logs,years,strict=True):
        raw_flags+=int(g[-1][1]!=year or g[-1][3]!=4)
        reached=[row[1] for row in g if row[3]==4]
        observed=reached[-1] if reached else 9999
        mismatch+=int(year!=observed)
    result=dict(payload_hashes=len(expected),packs=len(packs),counties=len(logs),
                history_stops=len(history['Y']),raw_writing_flags=raw_flags,
                writing_never_reached=years.count(9999),writing_mismatches_with_sentinel=mismatch)
    if args.generated:
        expected_files='disaster tech history ledger econ culture han turn lore images marks verse tech_first tech_years'.split()
        diff=[]
        for name in expected_files:
            d='generators' if name in ('tech_first','tech_years') else 'page'
            if read(base/d/(name+'.json'))!=read(args.generated/(name+'.json')):
                diff.append(name)
        result.update(regenerated_json_files=len(expected_files),parsed_differences=diff)
    print(json.dumps(result,indent=2))
    if mismatch or result.get('parsed_differences'):
        raise SystemExit(1)


if __name__=='__main__':
    main()
