"""Read-only scope guard and exact reconstruction of historical coastal screen."""
import argparse, json, random, statistics, time, tracemalloc
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from src import admission_audit as a
from tools import audit_m0r219_gates as prior

PINS = {
'docs/m1e_alpha4_fixture.md': '6172e025c14992ed0f356d6bcc12beadb89434f618c0471d0885a939d45d8ec8',
'docs/m1e_alpha4_gate_review.md': '64e2c6b86eee3eb14454a2214065bf4d308e0c701dce7cae01aed5c87a99ea86',
'evidence/M1e-alpha4-comparison-run02.json': '977fb706de96e7564773cdb8aeb28c973046f60be44997c4687e32db48f6140f',
'docs/m1e_alpha5_fixture.md': '4d1b2f16cd79f95212b8e5ba7eae286db3c10ff0513e8dd3d1a8611ce29b214c',
'docs/m1e_alpha5_gate_review.md': '6e7950ec52d8fcb936818b83db2c3ed1ec2a9aab8de51850fa090e3f9521d072',
'evidence/M1e-alpha5-experiment-run01.json': '219cfe483d111494d94ac39ab9e50822414dd43dcbf2fea65522218f1244c8de',
'docs/m0r28_fixture.md': 'c76c6efe75dde0f2a3095f783af4282aad04d4004f97fb14bbd03939d32438e5',
'docs/m0r28_gate_review.md': '27abf66cfb2452e41e88c2f6880000e2cd1694abc2dbc4d593c770710dd32e1e',
'evidence/M0R28-experiment.json': '8bcecf54afba2acd8d9bd6bb3373318c29a6fdfaa6b99afb2fd970cc719b21cf',
'docs/m0r239_standing_review.md': '6a27a4fc663e2a3df969a5007d00f1b00f50547e2bb81ffa6e46ddbdcc96a5c9',
'evidence/M0R239-standing-summary.json': '2631ba51253eb197d304392a817435dbccb75e6b4d182d1872ea54e78ca3d939',
'docs/m0r243_tangent_review.md': '38a5c20932caa543db96e82c3423437526fb693d8f1130569aaeede155c4f8cc',
'evidence/M0R243-tangent-summary.json': 'db66c996e5f83fc0eaf4cfa7d1f6a694b48c6af710e54bc2100eba280ba202f5',
'docs/m0r245_saturated_review.md': 'c02b0d173a30fc514d0f6e683f56c4cf8b168bab412cee3b949c2afac07e06fc',
'evidence/M0R245-saturated-summary.json': '8c0b745eb42d03a1188ba8973df117c449da24a8f3d126a3c0afc51230948f6c',
'validation/m0r219_evidence_index.json': prior.INDEX_SHA,
'docs/m0r219_gate_review.md': '51d17e8aa1a17c0f961c68f6a331dd925e89a009c970f143d4007509bda0c5cf',
}
# Only registered identities, with source and scope; not a general scientific validator.
KEYS=('source','fixture','operator','metric','unit','comparison','scope')
ROWS={
'original':('M1e-alpha5','abrupt_5m_5000_to_0mm_1s','face_head_rate_sediment','finer_relative_export_and_shrinking_difference','ng','1/2/4','historical_M1_numeric_screen'),
'fine':('M1e-alpha5','abrupt_5m_5000_to_0mm_1s','face_head_rate_sediment','finer_relative_export_and_shrinking_difference','ng','2/4/8','exploratory_only'),
'split':('M28','abrupt_5m_5000_to_0mm_1s','split_rate_sediment','finer_relative_export_and_shrinking_difference','ng','1/2/4','alternative_candidate_only'),
'split_fine':('M28','abrupt_5m_5000_to_0mm_1s','split_rate_sediment','finer_relative_export_and_shrinking_difference','ng','2/4/8','exploratory_only'),
'half':('M1e-alpha5','abrupt_5m_5000_to_0mm_1s','face_head_rate_sediment','fixed_grid_time_sensitivity','ng','8:dt/half_dt','exploratory_only'),
'wave':('M239','fully_wet_periodic_standing','nonlinear_Rusanov','normalized_vector_L1','dimensionless','spatial_finest','linearized_reference_only'),
'dry':('M243','periodic_dry_Ritter_boost','W04_RK2','exact_dry_cell_count','cells','finest','bounded_dry_topology'),
'energy':('M245','static_two_saturated_columns','integer_energy_minimum','positive_unadjusted_gap_cases','cases','600','static_only'),
}

def identity(name): return dict(zip(KEYS,ROWS[name]))
def request(name, claimed):
    if name not in ROWS or type(claimed) is not dict or claimed!=identity(name):
        raise a.AuditError('incompatible metric identity')
    return name

def ng(x):
    if type(x) not in (Decimal,int): raise a.AuditError('exact decimal required')
    q=Fraction(x)*10**12
    if q.denominator!=1 or q<0: raise a.AuditError('invalid ng mass')
    return q.numerator

def triple(v, integer=False):
    if len(v)!=3 or any(type(x) is not int or x<0 for x in v) or v[-1]==0: raise a.AuditError('invalid mass triple')
    x,y,z=v; d=abs(y-z); prev=abs(x-y)
    # Independent arithmetic form, unchanged <=10% and strictly shrinking differences.
    return (10*d<=z if integer else Fraction(d,z)<=Fraction(1,10)) and d<prev

def series(rows, factors, timed=True):
    if [r['factor'] for r in rows]!=list(factors): raise a.AuditError('factor identity')
    for r in rows:
        if r['water_residual_ng']!=0 or r['solid_residual_ng']!=0: raise a.AuditError('nonzero ledger')
        if timed and (r['side_mm']*r['factor']!=1000 or r['divisor']!=4 or r['steps']*r['dt_ns']!=10**9 or r['dt_ns']*4!=r['side_mm']**2*1000): raise a.AuditError('grid/time identity')
    return [ng(r['sediment_out_kg']) for r in rows]

def parse(b): return json.loads(b,parse_float=Decimal,object_pairs_hook=a.strict_json)
def metric(v):
    x,y,z=v; d=abs(y-z)
    return {'masses_ng':v,'difference_ng':d,'previous_difference_ng':abs(x-y),'relative':str(Fraction(d,z)),'relative_percent':float(Fraction(d,z)*100),'screen': 'PASS' if triple(v) else 'FAIL'}

def cases():
    rng=random.Random(246)
    out=[(0,90,100),(0,89,100),(0,91,100),(110,100,90),(100,100,100),(0,0,1)]
    for _ in range(1000):
        z=rng.randrange(1,10**16); y=max(0,z+(-1 if rng.randrange(2) else 1)*(z//10+rng.randrange(-2,3))); x=rng.randrange(0,2*z+1); out.append((x,y,z))
    return out

def audit(root):
    root=Path(root); old=prior.audit(root); data={p:a.read_pinned(root,p,s) for p,s in PINS.items()}
    A=parse(data['evidence/M1e-alpha4-comparison-run02.json'])['abrupt']['True']; B=parse(data['evidence/M1e-alpha5-experiment-run01.json']); C=parse(data['evidence/M0R28-experiment.json'])
    b=series(B['refinement'],(1,2,4,8)); c=series(C['candidate'],(1,2,4,8)); base=series(C['baseline'],(1,2,4)); assert series(A,(1,2,4),False)==b[:3]==base
    fields=('factor','water_out_kg','sediment_out_kg','gross_erosion_kg','water_residual_ng','solid_residual_ng')
    for i in range(3):
        assert all(A[i][k]==B['refinement'][i][k]==C['baseline'][i][k] for k in fields)
        assert all(B['refinement'][i][k]==C['baseline'][i][k] for k in ('state_hash','receipt_hash'))
    result={k:dict(identity(k),**metric(v)) for k,v in [('original',b[:3]),('fine',b[1:]),('split',c[:3]),('split_fine',c[1:])]}
    for key,flag in [('original',B['original_2_to_4_pass']),('fine',B['exploratory_4_to_8_pass']),('split',C['original_screen']),('split_fine',C['fine_screen'])]: assert (result[key]['screen']=='PASS')==flag
    half=B['half_step']; assert half['factor']==8 and half['side_mm']==125 and half['divisor']==8 and half['steps']*half['dt_ns']==10**9 and half['dt_ns']*2==B['refinement'][-1]['dt_ns'] and half['water_residual_ng']==half['solid_residual_ng']==0
    h=ng(half['sediment_out_kg']); result['half']=dict(identity('half'),relative_percent=float(100*Fraction(abs(b[-1]-h),h)))
    w=parse(data['evidence/M0R239-standing-summary.json']); d=parse(data['evidence/M0R243-tangent-summary.json']); e=parse(data['evidence/M0R245-saturated-summary.json'])
    result['wave']=dict(identity('wave'),max_finest_relative=float(max(r['actual'][-1] for r in w['spatial'])))
    dry=[r for r in d['runs'] if r['n']==32]; assert len(dry)==6
    result['dry']=dict(identity('dry'),reference=[r['reference_dry'] for r in dry],computed=[r['exact_dry'] for r in dry],status=d['screen'])
    result['energy']=dict(identity('energy'),positive=e['science']['positive_unadjusted_gap'],cases=e['science']['cases'],status=e['status'])
    rejected=0
    for name in ROWS:
        request(name,identity(name))
        for k in KEYS:
            bad=identity(name);bad[k]+=':other'
            try: request(name,bad)
            except a.AuditError: rejected+=1
            else: raise AssertionError('scope mutation accepted')
    for name in ROWS:
        if name=='original': continue
        try: request('original',identity(name))
        except a.AuditError: rejected+=1
        else: raise AssertionError('substitution accepted')
    v=cases(); assert all(triple(x)==triple(x,True) for x in v)
    return {'admission':old['admission'],'formal_E':old['formal_E'],'formal_PLAY':old['formal_PLAY'],'open_prerequisites':len(old['open_prerequisites']),'original_conditions':{r['id']:r['original_pass_condition'] for r in old['families'] if r['id'] in ('E005','E006')},'pinned_files':len(PINS),'cross_archive_rows':3,'identity_rejections':rejected,'comparator_cases':len(v),'metrics':result,'formal_promotion':False}

def cost():
    v=cases(); pairs=[]
    for i in range(5):
        p={}; out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns(); out[mode]=[triple(x,mode) for x in v]; p[str(mode)]=time.perf_counter_ns()-t
        assert out[False]==out[True]; pairs.append(p)
    peaks=[]
    for mode in (False,True):
        tracemalloc.start(); out=[triple(x,mode) for x in v]; peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[p['True']/p['False'] for p in pairs]; median=statistics.median(ratios); wins=sum(x<1 for x in ratios)
    return {'pairs_ns':pairs,'median_ratio':median,'wins':wins,'peaks':peaks,'cases_per_arm':len(v),'adopt':median<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cost',action='store_true');p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=p.parse_args(); print(json.dumps(cost() if args.cost else audit(args.root),ensure_ascii=False,sort_keys=True,indent=2))
