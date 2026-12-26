# 規則台要的檔：背景程式、數字清單、小資料。用法：bash build.sh 頁面資料夾
set -e; D="$(cd "$(dirname "$0")" && pwd)"; R="$D/.."; P=${1:-$R/page}; M=$(mktemp); export PYTHONPATH="$R/port:$R/dial:$R/src"
bash "$R/port/mk.sh" $M.js >/dev/null
python3 "$D/spec.py" $P/dials.json
R="$R" M=$M.js python3 - $P <<'E2'
import json,sys,hashlib,os
P=sys.argv[1];R=os.environ['R']+'/'
def at(d,k):return next(open(p,encoding='utf-8').read() for p in(R+d+'/'+k,R+'generators/'+k,R+'generators/han_src/'+k,R+'page/'+k) if os.path.exists(p))
D={k:json.loads(at(d,k)) for d,k in(('haz','base_tech.json'),('ledger','base_writing.json'),('haz','tech_years.json'),('haz','tech_first.json'),('haz','base_own.json'),('ledger','ledger_control.json'),('econ','econ_control.json'),('voice','turn_control.json'),('haz','disaster_control.json'),('cul','need.json'))}
D.update({k:at(d,k) for d,k in(('cul','hyde_pop.csv'),('cul/han_src','wikihan-ipa.tsv'),('cul/han_src','BaxterSagartOC2015-10-13.tsv'))})
open(P+'/sim_data.json','w').write(json.dumps(D,ensure_ascii=False,separators=(',',':')))
open(P+'/sim.js','w').write('// 由 port/py2js.py 從 Python 產生器翻過來的，不要直接改。改 Python 再跑 build.sh\n'+open(R+'port/pyrt.js').read()+'\n'+open(os.environ['M']).read()+"\nimportScripts('pipe.js');\n")
for a,b in(('port/pipe.js','pipe.js'),('dial/sim_worker.js','sim_worker.js'),('dial/desk.js','desk.js')):
    t=next((open(p).read() for p in(R+a,P+'/'+b) if os.path.exists(p)));open(P+'/'+b,'w').write(t)
h=hashlib.sha256()
for f in('world','history','culture','han','images','lore','marks','ledger','turn','verse','econ','disaster','tech','haz_world'):h.update(open(P+'/'+f+'.json','rb').read())
s=next(R+x for x in('dial/store.js','generators/store.src.js') if os.path.exists(R+x));open(P+'/store.js','w').write(open(s).read().replace('@@VER@@',h.hexdigest()[:12]))
E2
rm -f $M $M.js; node --check $P/desk.js && node --check $P/store.js && ls -la $P/sim.js $P/sim_data.json $P/dials.json | awk '{print $5,$9}'
