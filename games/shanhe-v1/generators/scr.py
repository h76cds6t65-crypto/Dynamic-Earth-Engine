# 每個縣、每一年用哪套字、記什麼、從哪一年用起。turn.json 還沒有的時候，照 culture.json 的起點算（第一輪用）
import json,os,sys
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import script_rules_candidate as SR
P_=os.environ.get('PAGE','../page/')
class Scr:
    def __init__(s,C,H,F,turn=True):
        f=P_+'turn.json';s.C,s.H,s.F=C,H,F;s.T=json.load(open(f)) if turn and os.path.exists(f) and not os.environ.get('NOTURN') else None;s.hw=set(C['hw']['c'])
    def row(s,c,y):
        """(文字, 記什麼, 從哪一年用起)"""
        if s.T:
            r=None
            if not s.T['sw'][c]:return s.C['sc'][c],s.C['unit'][s.C['sc'][c]],9999            # 到最後都沒有學會寫字
            for x in s.T['sw'][c]:
                if x[0]<=y:r=x
            r=r or s.T['sw'][c][0];return r[1],s.T['unit'][r[2]],r[0]
        a=s.H['U'][2][c];f=(5 if y>=s.C['hw']['y'] else 0) if c in s.hw else s.C['sc'][c]
        return f,SR.adopt_unit('word',s.F[c]==0,y-a) if f==0 else s.C['unit'][f],s.C['hw']['y'] if f==5 else a
    def fam(s,c,y):return s.row(c,y)[0]
    def unit(s,c,y):return s.row(c,y)[1]
    def adopts(s,c,y):
        """寫法重新定過的年份"""
        if s.T:return [x[0] for x in s.T['sw'][c] if x[0]<=y] or [x[0] for x in s.T['sw'][c]][:1] or [9999]
        f,u,a=s.row(c,y);o=[s.H['U'][2][c],a]
        if u=='syllable':o.append(s.H['U'][2][c]+SR.P['REBUS'])
        return [x for x in o if x<=y] or o[:1]
