"""Exercise four pairs of rule cores with an authorized full map, using new seeds."""
from pathlib import Path
import subprocess,sys,json
root=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    origin=Path(sys.argv[1]).resolve()
    if not (origin/'page/world.json').is_file():
        raise SystemExit('Expected a complete private v1 checkout. No downloads attempted.')
    cases=[('saga',12,160),('polity',12,60),('tile',8,60),('valley',8,100)]
    results={}
    for i,(mode,n,steps) in enumerate(cases):
        seed=20261226+100*i
        command=[sys.executable,'-B','-m','tests.fuzz_world',str(n),str(steps),str(seed)]
        if mode!='saga':
            command.append(mode)
        data=subprocess.check_output(command,cwd=origin)
        check=subprocess.run(['node',f'tests/check_{"core" if mode=="valley" else mode}.js'],
                             input=data,cwd=root,stdout=subprocess.PIPE,check=True)
        report=json.loads(check.stdout)
        if report['bad'] or report['runs']!=n:
            raise ValueError(mode)
        results[mode]=dict(seed=seed,runs=n,steps_requested=steps,commands=report['commands'],
                           accepted=report['codes'].get('',0),differences=report['bad'])
    print(json.dumps(results,indent=2))
