"""Fresh process scaling, separate trace/validation, warm pairs."""
import json,os,subprocess,sys

def call(n,mask,exact,idx,*opts):
    cmd=[sys.executable,'-m','tools.experiment_m0r101_incidence',str(n),mask,str(exact),str(idx),*opts]
    return json.loads(subprocess.check_output(cmd,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},timeout=180))

def pair(n,mask,exact,*opts):
    a=call(n,mask,exact,0,*opts);b=call(n,mask,exact,1,*opts);assert a['science']==b['science'];print(n,mask,exact,opts,'OK',file=sys.stderr,flush=True);return {'0':a,'1':b}

def main():
    water=[pair(n,m,0) for n in (8,16,32,64) for m in ('coarse','checker')]
    exact=[pair(n,'checker',1,'--verify') for n in (8,12,16)]
    heaps=[pair(16,'checker',0,'--heap'),pair(12,'checker',1,'--heap')]
    warm=[call(32,'checker',0,0,'--pairs'),call(12,'checker',1,0,'--pairs')]
    for p in water+exact:
        s=p['1']['science'];r=call(s['n'],s['mask'],int('solid_residual_kg' in s),1);assert r['science']==s
    return dict(water=water,exact=exact,heaps=heaps,warm=warm,python=sys.version,platform=sys.platform,replayed=11)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
