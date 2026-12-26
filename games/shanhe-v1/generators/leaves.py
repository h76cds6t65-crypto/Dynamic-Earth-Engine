# 把每個規則模組裡能改的數字和旁邊的註解抽出來。給 spec.py 用
import ast,importlib,os,re,sys
D=os.path.dirname(os.path.abspath(__file__));W=D+'/..'
sys.path[:0]=[D]+[W+'/'+x for x in('rules','econ','voice','ledger','tale','img','mark','haz','cul','src')]
import dials_candidate as DL
MOD=dict(script='script_rules_candidate',tongue='tongue_rules_candidate',turn='turn_rules_candidate',ledger='ledger_rules_candidate',econ='econ_rules_candidate',lore='lore_rules_candidate',image='image_rules_candidate',mark='mark_rules_candidate',verse='verse_rules_candidate',disaster='disaster_rules_candidate',tech_='tech_rules_candidate')
def walk(v,p):
    if isinstance(v,bool) or isinstance(v,str) or v is None:return
    if isinstance(v,int):yield p,v
    elif isinstance(v,dict):
        for k,x in v.items():yield from walk(x,p+[str(k)])
    elif isinstance(v,(tuple,list)):
        for i,x in enumerate(v):yield from walk(x,p+[str(i)])
def notes(m):
    """P 裡每一個名字後面的註解"""
    s=open(m.__file__).read();o={}
    for l in s.split('\n'):
        a=re.match(r"\s+'?([A-Za-z_]+)'?\s*[=:]\s*.*?#\s*(.*)$",l)
        if a and a[1] in m.P:o[a[1]]=a[2].strip()
    return o
def leaves():
    o=[]
    for n,f in MOD.items():
        m=importlib.import_module(f);N=notes(m)
        for k,v in m.P.items():
            for p,x in walk(v,[k]):o.append((n+'.'+'.'.join(p),x,N.get(k,'')))
        for t in DL.TABLES.get(n,()):
            for p,x in walk(getattr(m,t),[t]):o.append((n+'.'+'.'.join(p),x,''))
    return o
if __name__=='__main__':
    L=leaves();print(len(L))
    for k,v,t in L:print(k,v,t)
