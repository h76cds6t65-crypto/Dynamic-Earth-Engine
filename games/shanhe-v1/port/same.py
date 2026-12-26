# 兩個資料夾裡的結果一不一樣（數字容許十億分之一）。用法：python3 same.py 每支程式一個子資料夾的對照 起點資料夾
import json,sys
S=dict(ledger=['ledger','history'],econ=['econ'],culture=['culture','han'],turn=['turn'],lore=['lore'],imagery=['images'],marks=['marks'],verse=['verse'])
def diff(a,b,p='',o=None):
    o=[] if o is None else o
    if len(o)>4:return o
    if type(a) in(int,float) and type(b) in(int,float):
        if a!=b and abs(a-b)>1e-9*max(1,abs(a)):o.append((p,a,b))
    elif type(a)!=type(b):o.append((p,str(a)[:60],str(b)[:60]))
    elif isinstance(a,dict):
        for k in {**a,**b}:diff(a.get(k),b.get(k),p+'/'+str(k),o)
    elif isinstance(a,list):
        if len(a)!=len(b):o.append((p,len(a),len(b)))
        else:
            for i,(x,y) in enumerate(zip(a,b)):diff(x,y,p+'/'+str(i),o)
    elif a!=b:o.append((p,str(a)[:60],str(b)[:60]))
    return o
if __name__=='__main__':
    bad=0
    for s,fs in S.items():
        for f in fs:
            d=diff(json.load(open(f'{sys.argv[1]}/{s}/{f}.json')),json.load(open(f'{sys.argv[2]}/{f}.json')));bad+=bool(d);print(s,f+'.json','相同' if not d else d[:4])
    sys.exit(bad)
