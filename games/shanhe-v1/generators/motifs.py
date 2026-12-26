"""示範圖案包：六個圖案、各部件的選項、七個源頭最早的樣子。只有資料，沒有規則。
need：要第幾種工具才做得出來；up：手藝更好時往哪個樣子加；down：說不出意思時縮成什麼；
know：哪些地方看得到實物；swap：沒見過的地方畫成什麼；name：書上會寫到的部件。"""
FAR = ['瀾川', '朔野', '椰海', '恆原', '沙洲', '東嶼', '雪原']   # 七個源頭，和語系同順序
O = lambda n, need=0, up=None, down=None, know=None, swap=None: dict(n=n, need=need, up=up, down=down, know=know, swap=swap or {})
# 地方風格：0 江南 1 北方 2 熱帶 3 草原 4 高原 5 旱地 6 海東；'恆'、'沙' 是語系
M = [
  dict(k='sun', n='日', parts=[
    dict(k='disc', n='輪', name=1, o=[O('實心圓'), O('圓心一點'), O('同心圓', 2, down=0), O('旋渦', 1, down=0), O('十字輪', 0, down=2)]),
    dict(k='ray', n='芒', name=1, o=[O('沒有芒', up=1), O('短芒', up=2, down=0), O('尖芒', 2, up=3, down=1), O('火焰', 4, down=1)]),
    dict(k='in', n='輪中', name=1, o=[O('空的'), O('一隻鳥', 1, down=0), O('一張臉', 0, down=0), O('蓮花', 3, down=0), O('日字', 5, down=0)]),
    dict(k='leg', n='鳥足', name=1, o=[O('兩隻腳'), O('三隻腳', down=0)]),
    dict(k='wing', n='翼', name=1, o=[O('沒有翼'), O('一對翼', 1, down=0)]),
    dict(k='base', n='下面', name=0, o=[O('什麼都沒有', up=1), O('雲', 3, down=0), O('山', 0, down=0), O('船', 0, down=0, know=[0, 2, 6], swap={'*': 1})]),
  ]),
  dict(k='bird', n='鳥', parts=[
    dict(k='crest', n='冠', name=1, o=[O('沒有冠', up=1), O('一撮翎', up=2, down=0), O('三根翎', 3, down=1), O('肉冠', 0, down=0), O('花冠', 5, down=1)]),
    dict(k='beak', n='喙', name=0, o=[O('短喙'), O('鉤喙', down=0), O('長喙', down=0)]),
    dict(k='neck', n='頸', name=0, o=[O('短頸'), O('長頸', down=0)]),
    dict(k='wing', n='翼', name=1, o=[O('收著翼'), O('張開翼', down=0)]),
    dict(k='tail', n='尾', name=1, o=[O('短尾', up=1), O('一根長翎', 0, up=2, down=0), O('三根長翎', 3, down=1), O('眼斑翎', 2, down=2, know=[2, '恆'], swap={'*': 2}), O('叉尾', down=0)]),
    dict(k='leg', n='足', name=1, o=[O('兩隻腳'), O('三隻腳', down=0), O('一隻腳', down=0)]),
    dict(k='skin', n='身紋', name=0, o=[O('素身', up=2), O('羽片', 3, down=0), O('旋紋', 2, up=1, down=0)]),
    dict(k='hold', n='嘴裡', name=1, o=[O('沒有銜東西'), O('銜枝', 0, down=0), O('銜珠', 2, down=0), O('銜方印', 4, down=0)]),
  ]),
  dict(k='beast', n='水獸', parts=[
    dict(k='head', n='頭', name=1, o=[O('蛇頭'), O('鱷頭', know=[0, 2, '恆'], swap={'3': 2, '4': 2, '5': 4, '*': 2}), O('馬頭'), O('象頭', know=[2, '恆'], swap={'*': 0}), O('獅頭', know=['恆', '沙'], swap={'*': 2})]),
    dict(k='horn', n='角', name=1, o=[O('沒有角', up=1), O('短角', 0, up=2, down=0), O('瓶形角', 2, up=3, down=1), O('鹿角', 3, down=1)]),
    dict(k='body', n='身', name=0, o=[O('蜷成一環', up=1), O('彎成 S 形', 2, up=2, down=0), O('長身起伏', 3, down=1), O('走獸的身', 0)]),
    dict(k='skin', n='身紋', name=1, o=[O('素身', up=1), O('菱紋', 2, up=2, down=0), O('魚鱗', 3, down=1)]),
    dict(k='leg', n='足', name=1, o=[O('沒有腳', up=1), O('兩隻腳', 2, up=2, down=0), O('四隻腳', 3, down=1)]),
    dict(k='claw', n='爪', name=1, o=[O('三爪'), O('四爪', 4, down=0), O('五爪', 4, down=0)]),
    dict(k='mane', n='鬃鬚', name=0, o=[O('沒有鬚', up=1), O('長鬚', 3, up=2, down=0), O('火焰鬃', 4, down=1)]),
    dict(k='wing', n='翼', name=1, o=[O('沒有翼'), O('有翼', 1, down=0)]),
    dict(k='tail', n='尾', name=0, o=[O('尖尾', up=2), O('魚尾', 0, down=0), O('火焰尾', 4, down=0)]),
    dict(k='hold', n='身旁', name=1, o=[O('沒有東西'), O('一顆珠', 3, down=0), O('雲', 3, down=0)]),
  ]),
  dict(k='lion', n='獅', parts=[
    dict(k='head', n='臉', name=0, o=[O('獅臉', know=['恆', '沙'], swap={'2': 2, '4': 2, '3': 2, '*': 1}), O('狗臉'), O('虎臉'), O('人臉', 0, down=1)]),
    dict(k='mane', n='鬃', name=1, o=[O('放射的鬃', up=1), O('螺髮', 2, down=3), O('火焰鬃', 4, down=0), O('沒有鬃')]),
    dict(k='pose', n='姿勢', name=0, o=[O('走著'), O('蹲坐', down=None)]),
    dict(k='wing', n='翼', name=1, o=[O('沒有翼'), O('有翼', 1, down=0)]),
    dict(k='tail', n='尾', name=0, o=[O('穗尾', up=1), O('花尾', 4, down=0), O('蛇尾', 1, down=0)]),
    dict(k='foot', n='腳下', name=1, o=[O('沒有東西', up=1), O('踩球', 5, down=0), O('帶幼獸', 4, down=0), O('蓮座', 3, down=0)]),
    dict(k='bell', n='頸上', name=0, o=[O('沒有東西', up=1), O('鈴帶', 5, down=0)]),
  ]),
  dict(k='tree', n='樹', parts=[
    dict(k='trunk', n='幹', name=0, o=[O('直幹'), O('盤幹', 3, down=0), O('一節一節的柱', 1, down=0)]),
    dict(k='bough', n='枝', name=1, o=[O('三枝', up=1), O('五枝', 1, down=0), O('七枝平列', 1, down=1), O('垂枝', 0, down=0)]),
    dict(k='leaf', n='葉', name=0, o=[O('圓葉', up=2), O('尖葉', down=0), O('捲草', 3, down=0), O('掌葉', know=[2, 5, '恆', '沙'], swap={'3': 1, '4': 1, '*': 0})]),
    dict(k='fruit', n='果', name=1, o=[O('沒有果', up=1), O('圓果', 0, down=0), O('太陽', 2, down=1), O('成簇的花', 4, down=1)]),
    dict(k='top', n='樹頂', name=1, o=[O('沒有東西'), O('一隻鳥', 1, down=0), O('太陽', 1, down=0), O('壽字', 5, down=0)]),
    dict(k='foot', n='樹下', name=0, o=[O('露出根'), O('山', 0, down=0), O('水', 1, down=0), O('一對獸', 1, down=0), O('花盆', 5, down=0)]),
  ]),
  dict(k='fish', n='魚', parts=[
    dict(k='num', n='幾尾', name=1, o=[O('一尾'), O('兩尾', down=0), O('三魚共頭', 1, down=0)]),
    dict(k='skin', n='身紋', name=0, o=[O('素身', up=1), O('網格', up=2, down=0), O('魚鱗', 3, down=1)]),
    dict(k='tail', n='尾', name=0, o=[O('叉尾', up=2), O('扇尾', 0, down=0), O('長飄尾', 5, down=0)]),
    dict(k='barb', n='鬚', name=1, o=[O('沒有鬚'), O('有鬚', 1, down=0)]),
    dict(k='head', n='頭', name=1, o=[O('魚頭'), O('人臉', down=0)]),
    dict(k='with', n='旁邊', name=1, o=[O('沒有東西', up=1), O('水波', 2, down=0), O('蓮花', 3, down=0), O('餘字', 5, down=0)]),
  ]),
]
PROTO = {   # 圖案：七個源頭最早的樣子，None 是那裡本來沒有
  'sun': [[1, 0, 0, 0, 0, 0], [0, 1, 2, 0, 0, 0], [0, 2, 0, 0, 0, 3], [4, 0, 0, 0, 0, 0], [0, 1, 0, 0, 1, 0], [2, 0, 0, 0, 0, 2], [3, 1, 0, 0, 0, 0]],
  'bird': [[1, 0, 0, 0, 1, 0, 2, 0], [0, 1, 0, 1, 0, 0, 0, 0], [1, 2, 1, 1, 0, 0, 0, 0], [2, 0, 1, 0, 3, 0, 0, 0], [0, 1, 1, 1, 0, 0, 0, 0], [0, 0, 0, 0, 4, 0, 0, 1], [3, 1, 0, 1, 4, 0, 0, 0]],
  'beast': [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0], [2, 1, 3, 0, 2, 0, 0, 0, 0, 0], [0, 0, 1, 1, 0, 0, 0, 0, 1, 0], [1, 0, 1, 0, 1, 0, 0, 0, 1, 0], [4, 0, 3, 0, 2, 0, 0, 1, 0, 0], [0, 1, 1, 0, 0, 0, 0, 0, 1, 0], [2, 1, 0, 0, 0, 0, 0, 0, 0, 0]],
  'lion': [None, None, None, [0, 0, 1, 0, 0, 0, 0], [0, 0, 0, 1, 0, 0, 0], None, None],
  'tree': [[0, 0, 1, 0, 0, 0], [0, 0, 1, 0, 1, 1], [0, 1, 3, 1, 0, 2], [0, 3, 0, 0, 0, 0], [2, 2, 1, 1, 0, 3], [0, 1, 0, 0, 0, 2], [0, 0, 1, 0, 2, 1]],
  'fish': [[0, 1, 0, 0, 1, 0], [0, 0, 0, 0, 0, 0], [1, 1, 0, 0, 0, 1], [1, 0, 1, 0, 0, 0], [2, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 1], [1, 0, 1, 1, 0, 0]],
}
# 諧音。瀾語系是真實的詞，讀音查構擬與方言記音；其他語系是自創詞，照當地音變走
PUN = [
  ('fish', '魚', '餘', 'num', 1, '有餘'), ('fish', '蓮', '連', 'with', 2, '年年相連'), ('bird', '雀', '爵', 'hold', 3, '爵位'),
  ('lion', '獅', '師', 'foot', 2, '太師少師'), ('tree', '桂', '貴', 'fruit', 3, '富貴'),
]
PUN2 = [('fish', '魚', '富', 'num', 1, '富足'), ('bird', '鳥', '貴', 'hold', 2, '尊貴'), ('sun', '日', '王', 'in', 2, '君王'), ('beast', '獸', '雨', 'hold', 2, '下雨'), ('tree', '樹', '吉', 'fruit', 1, '吉祥'), ('lion', '獅', '王', 'bell', 1, '君王')]
NOUN = {'角': 'horn', '翼': 'wing', '足': 'leg', '冠': 'crest', '尾': 'tail', '枝': 'bough', '果': 'fruit', '鬃': 'mane'}   # 讀錯時會互相弄混的部件名
# 寫成書時附帶的故事：書上多了一樣，圖後來才跟上
MYTH = {'sun': [('in', 1), ('leg', 1), ('wing', 1), ('in', 2)], 'bird': [('leg', 1), ('hold', 1), ('leg', 2), ('crest', 2)], 'beast': [('wing', 1), ('hold', 1), ('horn', 3), ('leg', 2)], 'lion': [('wing', 1), ('mane', 2)], 'tree': [('top', 2), ('fruit', 2), ('top', 1)], 'fish': [('barb', 1), ('num', 1)]}
# 傳說改圖：哪件事、講到什麼程度（who 人是神、cause 說成怪物、b 名字聽成哪個字）、改哪張圖的哪個部件
TALE = [
  ('flood', 'who', 3, 'fish', 'head', 1), ('flood', 'b', '鹿', 'beast', 'horn', 3), ('flood', 'b', '荷', 'fish', 'with', 2),
  ('ash', 'cause', 2, 'beast', 'mane', 2), ('forge', 'cause', 2, 'bird', 'hold', 2), ('trek', 'cause', 2, 'beast', 'hold', 2),
  ('dark', 'who', 3, 'sun', 'in', 2), ('empty', 'cause', 2, 'beast', 'tail', 1), ('unite', 'who', 3, 'bird', 'hold', 3),
  ('fever', 'who', 3, 'bird', 'hold', 1), ('gate', 'who', 3, 'lion', 'pose', 1), ('gate', 'cause', 2, 'lion', 'pose', 1),
  ('lamp', 'who', 3, 'sun', 'base', 3), ('lamp', 'cause', 2, 'fish', 'with', 1),
]
