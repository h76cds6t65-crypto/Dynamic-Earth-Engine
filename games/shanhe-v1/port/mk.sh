# 把 Python 產生器翻成網頁用的程式。用法：bash mk.sh [輸出檔]。要改規則先改 Python，再跑這支
D="$(cd "$(dirname "$0")" && pwd)"; O=${1:-/tmp/sim_mods.js}; L=""
for f in $(cat "$D/files.txt"); do b=$(basename $f); for p in "$D/../$f" "$D/../src/$b" "$D/../generators/$b"; do [ -f "$p" ] && { L="$L $p"; break; }; done; done
python3 "$D/py2js.py" $O $L && D="$D" python3 - >> $O <<'P'
import json,os,sys
D=os.environ['D'];sys.path[:0]=[D+'/../dial',D+'/../src'];import dials_candidate as X
print('MODS.$gen='+json.dumps(X.GEN,ensure_ascii=False,separators=(',',':'))+';MODS.$tab='+json.dumps(X.TABLES,ensure_ascii=False,separators=(',',':'))+';')
P
cat "$D/fast.js" >> $O && node --check $O && echo ok
