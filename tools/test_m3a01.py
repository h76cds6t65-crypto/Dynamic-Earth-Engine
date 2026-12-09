import concurrent.futures, subprocess, glob, os, re, json, time,sys
files=sorted(glob.glob('tests/test*.py'))[int(sys.argv[1]):int(sys.argv[2])]; env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
def run(p):
    t=time.monotonic(); r=subprocess.run(['python','-m','unittest','discover','-s','tests','-p',os.path.basename(p),'-v'],env=env,capture_output=True,text=True,timeout=180);log=r.stdout+r.stderr;m=re.search(r'Ran (\d+) tests? in',log);return {'module':p,'exit':r.returncode,'count':int(m[1]) if m else 0,'wall_s':time.monotonic()-t},log
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: out=list(pool.map(run,files))
with open('evidence/m3a01-regression.log','a') as f:
    for r,log in out:f.write('\n=== '+r['module']+' ===\n'+log)
idx=[r for r,_ in out];json.dump(idx,open('evidence/m3a01-regression-'+sys.argv[1]+'.json','w'),indent=2);print('modules',len(idx),'tests',sum(r['count'] for r in idx),'failed',[r for r in idx if r['exit']]);assert all(r['exit']==0 for r in idx)
