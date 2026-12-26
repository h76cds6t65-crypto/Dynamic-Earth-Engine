"""檢查 ../packs/ 裡的文字包，合成頁面用的 packs.json。用法：python combine_packs.py ../packs ../page/packs.json
順序就是頁面的文字編號：1 藤書、2 鞍文、3 砂文、4 雪頂文、5 環字。"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../src'))
import script_rules_candidate as R
ORDER = ['demo.teng', 'demo.an', 'demo.sha', 'demo.xue', 'demo.huan']
src, out = sys.argv[1:3]
P = {}
for f in sorted(os.listdir(src)):
    if f.endswith('.json'):
        p = json.load(open(os.path.join(src, f), encoding='utf-8'))
        e, w = R.validate(p)
        print(f, R.digest(p)[:16], '可以用' if not e else e, *w)
        if e:
            sys.exit(1)
        P[p['id']] = p
order, e = R.load_order(list(P.values()))
if e:
    sys.exit('；'.join(e))
open(out, 'w', encoding='utf-8').write(json.dumps([P[i] for i in ORDER], ensure_ascii=False, separators=(',', ':')))
