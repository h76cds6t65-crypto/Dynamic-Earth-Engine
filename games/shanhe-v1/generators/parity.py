"""隨機產生輸入，核對 Python 和 JavaScript 兩份規則的輸出逐字相同。用法：python parity.py ../page/rules.js [次數]"""
import json,random,subprocess,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE,HERE+'/../src']
import script_rules_candidate as R
js=sys.argv[1];N=int(sys.argv[2]) if len(sys.argv)>2 else 4000
r=random.Random(5);C='ptkbdgmnŋslrhwyfvzx';V='aiueo'
IPA=['tʰ','ʂ','ɲ','lˤ','ɢʷ','tɕʰ','ʔ','ɛ','ə','ʐ̩','ɑ','j']
word=lambda:[x for _ in range(r.randint(1,4)) for x in ([r.choice(C)] if r.random()<.85 else [])+([r.choice(V)] if r.random()<.92 else [])] or ['a']
wi=lambda:[r.choice(IPA+list(C+V)) for _ in range(r.randint(1,6))]
stroke=lambda:[r.randint(-10,110) for _ in range(2*r.randint(2,7))]
sign=lambda:[stroke() for _ in range(r.randint(1,4))]
CL=['水','山','木','土','日']
def pack():
    u=r.choice(R.UNITS);S={}
    if u=='word':
        for k in r.sample('水山木土日火人田城雲河路',r.randint(2,9)):S[k]=sign()
    elif u=='syllable':
        for _ in range(r.randint(3,30)):S[r.choice(C+' ').strip()+r.choice(V)]=sign()
    else:
        for k in r.sample(C,r.randint(2,14)):S[k]=sign()
        for k in r.sample(V,r.randint(0,5)):S[k]=sign()
        if r.random()<.6:S['0']=sign()
        if u=='abugida':
            for k in 'iueo':S['+'+k]=sign()
        if u=='feature':
            for k in ('@p','@t','@s','@k','@h','+b','+n','+l','+w'):S[k]=sign()
    if r.random()<.5 and len(S)>2:   # 刻意放很像的符號，才測得到分辨不出來的情形
        a,b=r.sample(sorted(S),2);S[b]=[[max(-10,min(110,v+r.choice([0,0,0,3]))) for v in q] for q in S[a]]+([[50,50,58,58]] if r.random()<.5 else [])
    p=dict(format=R.FORMAT,id='test.a',version='1.0.0',name='試',author='我',license='CC0-1.0',unit=u,signs=S)
    if u=='word' and r.random()<.8:p['reads']={k:''.join(word()) for k in S}
    return p
def bad(p):
    p=dict(p);k=r.choice(['id','version','name','unit','rules','signs','none','dir','sign','opt'])
    if k=='rules':p['rules']=[1];p['script']='x'
    elif k=='signs':p['signs']={}
    elif k=='sign':p['signs']={**p['signs'],r.choice(['x'*9,'q']):r.choice([[],[[1,2,3]],[[1,2,300,4]],[[1,2,3,'a']]])}
    elif k=='opt':
        for x,v in dict(layout=['bar','x',5,None],inherent=['a','ə',1],born=[900,None,'9',1.5,True],note=['好','',7,'長'*201],reads=[{},{'水':'kan'},{'水':5},[],{'水':'a'*25}],depends=[[],['a.b'],['ab.cd','ab.ce@1.0.0'],'ab.cd',['ab.cd@1'],[5]]).items():
            if r.random()<.35:p[x]=r.choice(v)
    elif k!='none':p[k]=r.choice(['',None,'a.b','X.y','1.0','rtl','阿'*61])
    return p
Q=[]
for _ in range(N):
    p=pack();ws=[(r.choice(['水','丘','江','林','x']),word(),r.choice(CL+[''])) for _ in range(r.randint(1,3))]
    a=[(w[0],w[1]) for w in ws];b=[(w[0] if r.random()<.8 else '海',word()) for w in ws]
    Q+=[['encode',p,ws,list(r.sample(C+V,r.randint(0,18))),r.randint(1,9)],['gap',p['unit'],a,b],['readable',p['unit'],r.choice(R.UNITS),a,b],['project',p['unit'],'水',wi()],
        ['segs',''.join(wi())+r.choice(['','˧˥','水'])],['dist',wi(),wi()],['ambiguity',p['unit'],a+b],['adoptUnit',p['unit'],r.random()<.5,r.randint(0,500),a+b],
        ['refYear',r.randint(-3000,3000),r.randint(-3000,2000),r.choice([None,r.randint(-500,2500)]),[r.randint(-500,3000) for _ in range(r.randint(0,3))]],
        ['literacy',r.randint(0,1000),p['unit'],r.randint(5,30),r.randint(3,12),r.randint(0,1000),r.randint(0,400)],['decipher',p['unit'],*[r.random()<.5 for _ in range(3)]],
        ['pace',int(10**(r.random()*9.5))],['fade',int(10**(r.random()*9.5))],['crowd',[(r.randint(0,3*10**6),r.randint(0,1000)) for _ in range(r.randint(0,6))]],['spread',r.randint(0,1000),r.randint(0,1000),r.random()<.5,r.random()<.5],['echo',[(wi(),wi()) for _ in range(3)]],['validate',bad(p)],
        ['speak',''.join(word()),[('([aeiou])t([aeiou])','$1d$2',False),('k([ie])','s$1',False),('l','r',True),('[ptk]$','',False)]]]
    if _%4==0:Q.append(['compress',p['signs'],r.randint(0,300)])
    st=dict(year=r.randint(-1000,2000),unit=p['unit'],adopt=-1000,press=r.choice([None,900]),reforms=[],lit=r.randint(0,200),lost=r.random()<.2)
    Q.append(['step',st,dict(dt=r.randint(1,200),gap=r.randint(0,900),press=r.random()<.5,school=r.randint(0,900),order=r.choice(['','shape','spelling']),shock=r.random()<.4,teach=r.random()<.4,c=15,v=5)])
snake=dict(refYear='ref_year',adoptUnit='adopt_unit')
J=json.loads(json.dumps(Q));py=json.loads(json.dumps([getattr(R,snake.get(q[0],q[0]))(*q[1:]) for q in J]))
o=json.loads(subprocess.run(['node',HERE+'/parity.js',os.path.abspath(js)],input=json.dumps(J),capture_output=True,text=True,check=True).stdout)
d={}
for q,a,b in zip(J,py,o):
    c=d.setdefault(q[0],[0,0,None]);c[0]+=1
    if a!=b:c[1]+=1;c[2]=c[2] or (q[1:],a,b)
for k,v in d.items():print(f'{k:10} {v[0]:6} 組，不同 {v[1]}',str(v[2])[:700] if v[1] else '')
print('合計',len(J),'組，不同',sum(v[1] for v in d.values()));sys.exit(any(v[1] for v in d.values()))
