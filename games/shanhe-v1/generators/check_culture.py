# 核對口語與文字史：可重現、隔離與接觸的差別、分家不是必然、文字和口語分開、統一字形不動口語、人口不重算
import json,os,subprocess,sys,hashlib
from rapidfuzz.distance import Levenshtein as Lv
HERE=os.path.dirname(os.path.abspath(__file__));P_=os.environ.get('PAGE','../page/')
def rules(s):
    """暫時改幾個數字：寫一份規則台的檔，環境變數 RULES 指過去"""
    import tempfile
    f=tempfile.NamedTemporaryFile('w',suffix='.json',delete=False);json.dump({'format':'rules-dials-v1','name':'核對','set':s},f);f.close();return dict(RULES=f.name)
def run(**e):
    c="import sys,json;sys.path.insert(0,%r);import contextlib,io\nwith contextlib.redirect_stdout(io.StringIO()):\n import culture as C\nprint(json.dumps([[C.say(c,q) for q in (43,60)] for c in range(C.n)]));print(json.dumps(C.C,ensure_ascii=False,sort_keys=True))"%HERE
    o=subprocess.run([sys.executable,'-c',c],capture_output=True,text=True,env={**os.environ,'DRY':'1',**e},check=True).stdout.split('\n');return json.loads(o[0]),o[1]
D=json.load(open(P_+'world.json'));H=json.load(open(P_+'history.json'));C=json.load(open(P_+'culture.json'));n=573
a,ha=run();b,hb=run();print('同種子兩次輸出相同',hashlib.sha256(ha.encode()).hexdigest()==hashlib.sha256(hb.encode()).hexdigest())
E=[(c[0]-1,c[1]-1) for c in D['C'] if c[0] and c[1] and C['F'][c[0]-1]==C['F'][c[1]-1]]
sim=lambda x,y:sum(1-Lv.normalized_distance(p,q) for p,q in zip(x,y))/len(x)
for k in ('0','.6','1','1.3'):
    w,_=run(**rules({'cul.CONTACT':round(float(k)*1000)}));s=[sim(w[i][1],w[j][1]) for i,j in E];print(f'接觸強度 {k}：1800 年相鄰兩縣相似度平均 {sum(s)/len(s):.2f}，仍聽得懂（0.6 以上）的 {sum(v>=.6 for v in s)/len(s):.0%}')
at=lambda R,c,q,w=2:max([(R[c][i],R[c][i+1]) for i in range(0,len(R[c]),w) if R[c][i]<=q],default=(0,-1))[1]
never=[c for c in range(n) if len(C['L'][c])==2];print('七千年裡從沒分家也沒改說的縣',len(never))
used=lambda t,c,y:y>=H['U'][t][c] and not any(l for l in H['loss'] if t in l['t'] and any(l['c'][i]==c and l['c'][i+1]<=y<l['c'][i+2] for i in range(0,len(l['c']),3)))
for y in (1082,1800,2026):
    q=H['Y'].index(y);S={};T={}
    for c in range(n):
        if used(2,c,y):
            f=(5 if y>=C['hw']['y'] else 0) if c in C['hw']['c'] else C['sc'][c];l=at(C['L'],c,q);S.setdefault(f,set()).add(l);T.setdefault(l,set()).add(f)
            if c in C['hw']['c'] and C['hw']['y']<=y and not used(11,c,y):T[l].add(0)
    print(y,'一套字寫幾種話',{k:len(v) for k,v in sorted(S.items())},'用兩套以上文字的話',sum(len(v)>1 for v in T.values()))
q=H['Y'].index(-140);print('統一字形當版：換字',len(C['std']['c']),'縣；這些縣說',len({at(C['L'],c,q) for c in C['std']['c']}),'種話')
print('兩種話都會的縣',sum(at(C['B'],c,H['Y'].index(2026),3)>=0 for c in range(n)),'；人口欄位只讀 world.json 的 p，沒有依語言相加')
