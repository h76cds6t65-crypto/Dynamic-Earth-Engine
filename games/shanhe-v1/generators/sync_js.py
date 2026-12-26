# 把 Python 規則和機制裡的常數抄進網頁版（haz_rules.js、haz_engine.js），兩邊才不會各改各的。算式要自己改兩份，改完跑 check_engine.mjs。
import json,os,re,sys
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../src'];import disaster_rules_candidate as X,disaster_engine_candidate as G
f_=lambda n:next(p for p in(D+'/'+n,D+'/../page/'+n) if os.path.exists(p));j=lambda v:json.dumps(v,ensure_ascii=False)
def put(s,k,v):
    n=len(re.findall(r'^    '+k+r' = .*,$',s,re.M));assert n==1,(k,n);return re.sub(r'^    '+k+r' = .*,$',lambda m:'    '+k+' = '+v+',',s,count=1,flags=re.M)
p=f_('haz_rules.js');s=open(p).read()
for k,v in(('P',X.P),('QD',X.QUAKE_DEAD),('DR',X.DROWN),('CUT',X.CUT),('LAST',X.LAST),('GD',X.GUARDS)):s=put(s,k,j(v))
open(p,'w').write(s);p=f_('haz_engine.js');s=open(p).read()
for k,v in(('DIALS',G.DIALS),('NAMES',G.NAMES),('SLOT',G.SLOT),('RATE',G.RATE),('LUCK',G.LUCK),('BIG',G.BIG),('SEED',G.SEED)):s=put(s,k,j(v))
open(p,'w').write(s)
import tech_rules_candidate as T,tech_engine_candidate as TE
p=f_('haz_tech.js');s=open(p).read()
for k in('LANES','STUFF','TREE','KEYS','OLD','BY','GIVEN','COAST','FUTURE','GRADE','COURT','HURT','DIALS','P','LIT','COPY','WROTE','READ','GO','WIRE','STATE','CAUSE'):
    n=len(re.findall(r'^    '+k+r' = .*,$|^  const '+k+r' = .*,$',s,re.M));assert n==1,(k,n);s=re.sub(r'^(    |  const )'+k+r' = .*,$',lambda m:m[1]+k+' = '+j(getattr(T,k))+',',s,count=1,flags=re.M)
s=put(s,'SEED',j(TE.SEED));open(p,'w').write(s)
