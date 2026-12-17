"""Exact original sediment-export screen, not formal admission or a solver."""
from fractions import Fraction as F


def screen(rows):
    # Require all three factors, a common native-zero protocol, and exact units.
    # The caller must independently verify the histories/receipt totals and provenance.
    if set(rows)!={1,2,4}:raise ValueError('three resolution factors required')
    if any(type(r['tick_ns']) is not int or not 0<=r['tick_ns']<=10**9 for r in rows.values()):raise ValueError('invalid clock')
    if any(r['native_start_ns']!=0 or r['protocol']!='native-sea-5000-0' for r in rows.values()):raise ValueError('incompatible start protocol')
    if any(type(r['export_ng']) not in (int,F) or r['export_ng']<0 for r in rows.values()):raise ValueError('invalid exact export')
    if len({r['tick_ns'] for r in rows.values()})!=1:return dict(status='INCOMPLETE_CLOCK_MISMATCH',gate_pass=None)
    a,b,c=(F(rows[f]['export_ng']) for f in (1,2,4));gap=abs(c-b);prev=abs(b-a)
    tick=rows[1]['tick_ns'];complete=tick==10**9
    return dict(status='COMPLETE_SCREEN_ONLY' if complete else 'INCOMPLETE_SCREEN_NOT_EVALUATED',tick_ns=tick,relative=str(gap/c) if c else None,strict_shrink=gap<prev,gate_pass=(c>0 and gap<prev and 10*gap<=c) if complete else None)


if __name__=='__main__':
    def case(v,t=10**9):return {f:dict(tick_ns=t,native_start_ns=0,protocol='native-sea-5000-0',export_ng=x) for f,x in zip((1,2,4),v)}
    assert screen(case((50,90,100)))['gate_pass'] is True
    assert screen(case((80,90,100)))['gate_pass'] is False
    assert screen(case((50,89,100)))['gate_pass'] is False
    assert screen(case((0,0,0)))['gate_pass'] is False
    assert screen(case((50,90,100),10**8))['gate_pass'] is None
    r=case((50,90,100));r[4]['tick_ns']=10**8;assert screen(r)['gate_pass'] is None
    r=case((50,90,100));r[1]['native_start_ns']=50000000
    try:screen(r)
    except ValueError:pass
    else:raise AssertionError('mixed time origins accepted')
    print('7 exact screen cases PASS; synthetic only')
