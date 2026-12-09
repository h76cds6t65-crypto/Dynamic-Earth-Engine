"""C03 synthetic ordinal nutritional health; no clinical or demographic calibration."""
from src.natural import need
LEVELS=5
SLOTS=(0,1,1,2,2)

def initial(p):return {'named_level':4,'anonymous':[0,0,0,0,p-1]}

def verify(h,p):
    need(type(h) is dict and set(h)=={'named_level','anonymous'},'health fields')
    need(type(h['named_level']) is int and 0<=h['named_level']<LEVELS,'named health')
    a=h['anonymous'];need(type(a) is list and len(a)==LEVELS and all(type(x) is int and x>=0 for x in a) and sum(a)==p-1,'anonymous population')

def capacity(h):return SLOTS[h['named_level']]+sum(x*y for x,y in zip(h['anonymous'],SLOTS))
def named_capacity(h):return SLOTS[h['named_level']]
def distribution(h):
    a=h['anonymous'].copy();a[h['named_level']]+=1;return a

def feed(h,served,cycle):
    p=sum(h['anonymous'])+1;verify(h,p)
    need(type(served) is int and 0<=served<=p and type(cycle) is int and cycle>=0,'feeding input')
    a=h['anonymous'];n=h['named_level'];out=[0]*LEVELS;left=served;named_fed=False
    for i in range(LEVELS):
        if i==n and cycle%2==0 and left:named_fed=True;left-=1
        take=min(a[i],left);left-=take
        out[min(4,i+1)]+=take;out[max(0,i-1)]+=a[i]-take
        if i==n and cycle%2==1 and left:named_fed=True;left-=1
    result={'named_level':min(4,n+1) if named_fed else max(0,n-1),'anonymous':out}
    need(left==0,'feeding count');verify(result,p)
    return result,named_fed

def expanded_reference(h,served,cycle):
    """Explicit resident list solely for equivalence checking, not persisted."""
    residents=[(h['named_level'],0 if cycle%2==0 else 2,True)]
    residents.extend((i,1,False) for i,c in enumerate(h['anonymous']) for _ in range(c))
    residents.sort();a=[0]*LEVELS;n=None;fed=False
    for j,(i,_,named) in enumerate(residents):
        level=min(4,i+1) if j<served else max(0,i-1)
        if named:n=level;fed=j<served
        else:a[level]+=1
    return {'named_level':n,'anonymous':a},fed
