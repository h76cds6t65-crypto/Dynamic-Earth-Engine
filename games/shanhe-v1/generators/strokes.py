# 取用到的字的筆順骨架，座標縮成 0..100，給 glyph.js 畫各階段字形。資料來自 hanzi-writer-data（Arphic Public License）
import json,os,sys
W=json.load(open('../page/world.json'));H=json.load(open('../page/history.json'))
T=''.join(p['n'] for p in W['P'])+''.join(n for v in H['pol'].values() for _,n in v['n'])+''.join(n[0] for n in W['N'])+'水山河城雨人田日月火雲大風書'+'青綠輿圖'+'一二三四五六七八九十百千年元'+'天地玄黃宇宙洪荒河出圖今日大水人在田中'
O={};miss=[]
for c in sorted(set(T)):
    f=f'node_modules/hanzi-writer-data/{c}.json'
    if not os.path.exists(f):miss.append(c);continue
    M=json.load(open(f))['medians'];O[c]=[[v for p in m for v in (round(p[0]/10.24),round((900-p[1])/10.24))] for m in M]
json.dump(O,open('../page/strokes.json','w'),ensure_ascii=False,separators=(',',':'));print(len(O),'chars',os.path.getsize('../page/strokes.json')//1024,'KB missing',''.join(miss))
