"""Read-only unit/carrier audit; not a native-to-AMR migration or solver."""
from fractions import Fraction as F
import sqlite3,json,sys,hashlib
from pathlib import Path
from src import m1_coast_durable as d
from src import m1_authority_coast as c
PINS={1:'30e6610526e880fdfd71611efa048d46ad5ad4f82dcd44507dc7be3b4c1ce43e',2:'0fbd6815b06d5301ac1d9293409ecac3e52ef6acb5c0cfe7d404b15047797a48',4:'3471dddeec10343d56a231aa5965783802b49027d78e82024b37cfad336b5863'}
def run(root):
    d.check_sources();out=[]
    for f,pin in PINS.items():
        path=root/f'f{f}.sqlite'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pin:raise ValueError('native DB pin')
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            s=json.loads(db.execute('select state from state21').fetchone()[0]);d.verify(s,f);cs=s['coast'];a=F(1,f*f);rows=[];err=0.;poreerr=0.;types=set();wet=0
            for r in cs['cells']:
                types.update(p for p,m in r['active']+r['substrate'] if m)
                w,p,ss,b=(F(r['water_ng'],c.RHO*c.KG),F(r['pore_ng'],c.RHO*c.KG),F(r['susp_ng'],c.KG),F(sum(m for _,m in r['active']+r['substrate']),c.KG))
                assert (w*c.RHO*c.KG,p*c.RHO*c.KG,ss*c.KG,b*c.KG)==(r['water_ng'],r['pore_ng'],r['susp_ng'],sum(m for _,m in r['active']+r['substrate']))
                qx,qy=(F(q)*a for q in r['q']);assert (qx/a,qy/a)==tuple(map(F,r['q']))
                z,void=c.geom(r,float(a));err=max(err,abs(float(F(r['base_m'])+b/(1600*a))-z));poreerr=max(poreerr,max(0.,float(p)-float(b*(F(1,1600)-F(1,2650)))))
                rows.append((w,p,ss,b,qx,qy));wet+=bool(w)
            ww,mm=c.b.totals(cs['cells']);assert sum(r[0]+r[1] for r in rows)*c.RHO*c.KG==ww;assert sum(r[2]+r[3] for r in rows)*c.KG==mm
            out.append(dict(factor=f,cells=len(rows),wet=wet,sea_cells=len(cs['sea']),packet_types=sorted(types),max_single_material_height_discrepancy_m=err,max_single_material_pore_excess_m3=poreerr,exact_stock_and_specific_discharge_conversion=True))
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pin:raise ValueError('native DB changed')
    return out
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
