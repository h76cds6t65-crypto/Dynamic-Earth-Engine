# 核對「人越多變得越快，有上限」：真的跑出這個關係，不只是寫在規則裡
import json,os,subprocess,sys
HERE=os.path.dirname(os.path.abspath(__file__))
def rules(s):
    """暫時改幾個數字：寫一份規則台的檔，環境變數 RULES 指過去"""
    import tempfile
    f=tempfile.NamedTemporaryFile('w',suffix='.json',delete=False);json.dump({'format':'rules-dials-v1','name':'核對','set':s},f);f.close();return dict(RULES=f.name)
def run(**e):
    c="import sys,json;sys.path.insert(0,%r);import contextlib,io\nwith contextlib.redirect_stdout(io.StringIO()):\n import culture as C\nprint(json.dumps([C.ORG,C.CR,C.PI,C.F0,[[k for k in C.CH[c]] for c in range(C.n)],C.Y,[bool(C.HS[c]) and C.F0[c]==0 for c in range(C.n)],[[x for x in h] for h in C.HS],len(C.BR)]))"%HERE
    return json.loads(subprocess.run([sys.executable,'-c',c],capture_output=True,text=True,env={**os.environ,'DRY':'1',**e},check=True).stdout)
sys.path[:0]=[HERE+'/../rules',HERE+'/../src'];import script_rules_candidate as R
O,CR,PI,F0,CH,Y,H,HS,_=run()
n=len(F0);B=[(0,2e4),(2e4,6e4),(6e4,1.5e5),(1.5e5,3.6e5),(3.6e5,1e6),(1e6,1e12)];T=[0]*6;N=[0]*6;S=[0]*6
b=lambda x:next(i for i,(a,z) in enumerate(B) if a<=x<z)
for q in range(1,Y.index(1850)):
    for c in range(n):
        if F0[c]:i=b(CR[q][c]);T[i]+=Y[q]-Y[q-1];S[i]+=(Y[q]-Y[q-1])*R.pace(CR[q][c])
for s,q in O:
    if 0<q<Y.index(1850):N[b(CR[q][s])]+=1
print('互相往來的人數（自創語系，前 3800 到 1838 年）：每縣每千年冒出幾個新說法')
for i,(a,z) in enumerate(B):print(f'  {int(a):>9,} 到 {int(z) if z<1e12 else "以上":>9}：{N[i]*1000/max(1,T[i]):.2f}，規則的速度 {S[i]/max(1,T[i])/1000:.2f} 倍，樣本 {T[i]//1000} 縣千年')
print('同一段歷史，只改總人口：')
for x in ('.001','.01','.1','1','10','100'):
    o=run(**rules({'cul.POPX':round(float(x)*1000)}));print(f'  人口乘 {x:>4}：自創語系冒出 {len([1 for s,q in o[0] if 0<q<Y.index(1850)])} 個新說法，借來補的舊詞 {o[8]} 個')
