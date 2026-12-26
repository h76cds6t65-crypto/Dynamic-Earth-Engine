"""產生 content/saga/base.json：社會、時代、階級、死因與每一歲的危險。數字來源與假設見 docs/life_history.md。
用法：python3 -m tools.saga_base"""
import json, math, pathlib
B = pathlib.Path(__file__).resolve().parent.parent / 'content/saga'
CLS = {
 'forage': {'common': ['一般人', '沒有財主，也沒有奴隸。獵到的東西要分', 62, 1, 40, 4, 66, [100, 100, 100]]},
 'tribe': {'head': ['頭人的家', '說話有人聽，請客也要請得多', 70, 3, 60, 18, 72, [98, 90, 94]], 'common': ['一般人家', '自己開地、自己打獵', 63, 1, 50, 7, 64, [100, 100, 100]], 'low': ['依附的人家', '沒有自己的獵場，替人做工換飯', 57, 0, 36, 2, 54, [106, 118, 110]]},
 'farm': {'lord': ['地主', '把田租給別人種。吃得飽，孩子有人抱', 104, 7, 150, 70, 78, [100, 76, 82]], 'owner': ['自耕農', '有自己的田，也要繳糧、出工', 66, 1, 70, 14, 62, [100, 98, 98]], 'tenant': ['佃農', '種別人的田，收成先分一半出去', 60, 0, 40, 4, 53, [102, 116, 106]], 'bond': ['奴婢', '身子是主人家的。飯不會斷，事情不能自己決定', 58, 0, 34, 1, 50, [108, 126, 122]]},
 'herd': {'chief': ['首領的家', '牲口多，跟著他的人也多', 78, 6, 80, 50, 76, [98, 86, 100]], 'common': ['牧民', '一家一群牲口，跟著草走', 64, 2, 50, 14, 64, [100, 100, 100]], 'hand': ['替人放牧的人', '牲口不是自己的，工錢是羊羔和奶', 58, 0, 34, 2, 54, [104, 116, 108]]},
 'town': {'official': ['官家', '有俸祿、有僕人，也有要守的規矩', 98, 8, 120, 60, 78, [102, 78, 80]], 'merchant': ['商人', '有錢，也可能一夜賠光', 88, 7, 90, 45, 72, [104, 86, 88]], 'artisan': ['工匠', '靠手藝吃飯，孩子從小在鋪子裡', 68, 2, 50, 12, 60, [100, 98, 98]], 'labor': ['苦力和雇工', '做一天，吃一天', 60, 1, 24, 3, 50, [102, 116, 112]], 'bond': ['奴婢', '在別人家裡長大、做事', 60, 0, 34, 1, 52, [106, 122, 116]]}}
NEW = {'town': {'official': ['領薪水的人家', '公務員、醫生、老師。住磚房，喝開水', 98, 8, 100, 50, 78, [92, 78, 84]], 'labor': ['工廠工人', '一天站十一個小時，按件算錢', 62, 2, 26, 4, 54, [106, 114, 108]]}}
NOW = {
 'forage': {'common': ['保留地上的人家', '有診所和小學。東西還是要分，林子越來越小', 58, 3, 60, 12, 62, [100, 100, 100]]},
 'tribe': {'head': ['頭目的家', '祖屋還在，祭典由這一家開口', 66, 6, 80, 30, 74, [94, 88, 92]], 'common': ['山上的人家', '種菜、打工，孩子下山念書', 60, 4, 70, 18, 68, [100, 100, 100]]},
 'farm': {'lord': ['大農戶', '自己有收割機，也替別人代耕', 92, 10, 160, 80, 78, [94, 84, 90]], 'owner': ['小農家', '種田養不了全家，總有一個人在外面上班', 64, 5, 100, 28, 72, [100, 98, 98]], 'tenant': ['出外打工的農家', '爸媽在城裡的工地，孩子跟著阿公阿嬤', 58, 4, 80, 14, 64, [106, 116, 106]]},
 'herd': {'chief': ['大牧場', '有車、有冷凍庫，羊用無人機看', 80, 9, 120, 70, 78, [94, 86, 94]], 'common': ['牧民', '冬天住鎮上，夏天回草原。孩子住校', 62, 5, 80, 26, 70, [100, 100, 100]], 'hand': ['替人放牧的人', '領月薪，住別人的蒙古包和貨櫃屋', 56, 3, 60, 10, 62, [106, 114, 106]]},
 'town': {'official': ['專業人士', '醫生、工程師、老師。孩子的行程表比大人滿', 96, 12, 140, 90, 80, [88, 80, 84]], 'merchant': ['做生意的', '店面、貸款、手機裡的訂單', 86, 10, 120, 70, 76, [94, 88, 92]], 'artisan': ['技術人員', '修機器、拉電線、輪班', 70, 6, 90, 32, 72, [100, 98, 98]], 'labor': ['打零工的人', '外送、清潔、臨時工。租一間套房', 60, 3, 50, 8, 62, [108, 118, 110]]}}
ORDER = {'forage': ['common'], 'tribe': ['head', 'common', 'low'], 'farm': ['lord', 'owner', 'tenant', 'bond'], 'herd': ['chief', 'common', 'hand'], 'town': ['official', 'merchant', 'artisan', 'labor', 'bond']}
def classes(so, era):
    c = {k: list(v) for k, v in CLS[so].items()}
    if era == 'clean': c.update(NEW.get(so, {})); c.pop('bond', None)
    if era == 'now': c = {k: list(v) for k, v in NOW[so].items()}
    if so == 'farm' and era == 'stone': c = {'owner': ['一般人家', '一起開地、一起收成，差別不大', 63, 1, 56, 6, 60, [100, 100, 100]], 'lord': ['頭人的家', '管祭祀和存糧，也管誰先分到', 72, 3, 80, 16, 66, [99, 90, 92]]}
    if so == 'tribe' and era == 'stone': c.pop('low')
    return {k: dict(zip(('name', 'does', 'yield', 'cash', 'food', 'goods', 'gr', 'haz'), c[k])) for k in ORDER[so] if k in c}
# 目標：一歲內夭折、十五歲前夭折（千分比）、十五歲以後平均再活幾年。GK = Gurven & Kaplan 2007，VA = Volk & Atkinson 2013，A = 假設
AIM = {
 'forage': {'stone': (250, 430, 377), 'iron': (250, 430, 377), 'song': (250, 430, 377), 'clean': (190, 335, 460), 'now': (48, 78, 510)},
 'tribe': {'stone': (225, 375, 364), 'iron': (215, 360, 364), 'song': (215, 360, 364), 'clean': (165, 295, 430), 'now': (9, 15, 590)},
 'farm': {'stone': (275, 485, 340), 'iron': (268, 475, 370), 'song': (250, 450, 385), 'clean': (165, 310, 450), 'now': (8, 13, 610)},
 'herd': {'iron': (262, 460, 365), 'song': (255, 450, 370), 'clean': (200, 365, 430), 'now': (17, 27, 570)},
 'town': {'iron': (305, 525, 330), 'song': (285, 500, 345), 'clean': (150, 280, 450), 'now': (4, 7, 650)}}
# 事件、難產、天花、挨餓另外會帶走的人，先從這張表扣掉；係數由 tests.lives 對回目標
TRIM = json.loads((B / 'trim.json').read_text()) if (B / 'trim.json').exists() else {}
def surv(a1, b1, a2, a3, b3, x): return math.exp(-a1 / b1 * (1 - math.exp(-b1 * x)) - a2 * x + a3 / b3 * (1 - math.exp(b3 * x)))
def solve(f, lo, hi):
    for _ in range(80):
        m = (lo + hi) / 2
        if f(m) > 0: lo = m
        else: hi = m
    return (lo + hi) / 2
def table(imr, u15, e15, era=''):
    a2, b3 = (.0085, .088) if era != 'now' else (.0004 if u15 < 40 else .002, .088)
    e = lambda a3: sum(surv(0, 1, a2, a3, b3, 15 + i / 4) for i in range(1, 360)) / 4 / surv(0, 1, a2, a3, b3, 15)
    a3 = solve(lambda q: e(q) - e15 / 10, 1e-6, 2e-2)
    def a1of(b1): return solve(lambda q: surv(q, b1, a2, a3, b3, 1) - (1 - imr / 1000), 0, 6)
    b1 = solve(lambda q: (1 - u15 / 1000) - surv(a1of(q), q, a2, a3, b3, 15), .05, 6); a1 = a1of(b1)
    return [min(90000, round(100000 * (1 - surv(a1, b1, a2, a3, b3, y + 1) / surv(a1, b1, a2, a3, b3, y)))) for y in range(101)]
MIX = {
 'forage': [dict(gut=250, lung=370, heat=140, small=130, acc=50, hun=60), dict(gut=320, lung=240, heat=190, hun=80, acc=120, vio=50), dict(gut=150, lung=170, heat=220, hun=60, acc=260, vio=140), dict(lung=150, heat=200, gut=110, ill=160, acc=180, vio=160, hun=40), dict(old=330, lung=260, ill=230, acc=110, vio=20, hun=50)],
 'tribe': [dict(gut=290, lung=350, heat=150, small=120, acc=40, hun=50), dict(gut=350, lung=250, heat=200, hun=70, acc=100, vio=30), dict(gut=180, lung=180, heat=260, hun=50, acc=230, vio=100), dict(lung=190, heat=220, gut=110, ill=160, acc=150, vio=140, hun=30), dict(old=350, lung=270, ill=230, acc=100, vio=10, hun=40)],
 'farm': [dict(gut=340, lung=340, heat=90, small=130, acc=30, hun=70), dict(gut=400, lung=270, heat=130, hun=110, acc=90), dict(gut=230, lung=250, heat=220, hun=90, acc=190, vio=20), dict(lung=300, heat=160, gut=130, ill=230, acc=110, vio=40, hun=30), dict(old=380, lung=300, ill=250, acc=40, hun=30)],
 'herd': [dict(gut=230, lung=450, heat=70, small=130, acc=50, hun=70), dict(gut=280, lung=340, heat=90, hun=120, acc=150, vio=20), dict(gut=140, lung=240, heat=130, hun=100, acc=310, vio=80), dict(lung=240, heat=100, gut=90, ill=200, acc=200, vio=130, hun=40), dict(old=350, lung=310, ill=210, acc=90, hun=40)],
 'town': [dict(gut=390, lung=330, heat=80, small=120, acc=20, hun=60), dict(gut=430, lung=300, heat=120, hun=80, acc=70), dict(gut=260, lung=330, heat=200, hun=60, acc=130, vio=20), dict(lung=380, heat=140, gut=130, ill=230, acc=70, vio=30, hun=20), dict(old=350, lung=330, ill=270, acc=30, hun=20)]}
SOC = {
 'forage': dict(name='狩獵採集社會', does='二三十個人一群，跟著獵物和果子搬家', care=44, kit=['hide', 'pole', 'flint'], gap=14, wean=13, grown=14, ways='bi', cap=1, luck=[3, 15, 58, 24], kid=[0, 25, 55], sick=[6, 30], camp='營地',
  sk=dict(food='打獵和採集', craft='做工具', lore='認草藥、記故事', talk='說話和分東西', fight='打鬥', care='照顧人')),
 'tribe': dict(name='山林部落', does='燒墾種小米，也打獵。臉上的紋認得出是自己人', care=45, kit=['straw', 'cloth'], gap=12, wean=10, grown=15, ways='neo', cap=2, luck=[4, 17, 55, 24], kid=[0, 25, 60], sick=[14, 26], camp='部落',
  sk=dict(food='種地和打獵', craft='織布和編藤', lore='草藥和祖先的話', talk='說話和調解', fight='守獵場', care='照顧人')),
 'farm': dict(name='農耕村落', does='守著田和水過日子，收成好壞看天', care=47, kit=['straw', 'cloth', 'rope'], gap=10, wean=8, grown=15, ways='pa', cap=4, luck=[6, 20, 50, 24], kid=[0, 30, 65], sick=[50, 24], camp='村子',
  sk=dict(food='種田', craft='手工', lore='讀書識字', talk='交際', fight='打架防身', care='照顧人')),
 'herd': dict(name='游牧社會', does='家在馬背和帳篷裡，財產會自己走路', care=44, kit=['hide', 'straw'], gap=11, wean=9, grown=14, ways='pa', cap=2, luck=[7, 21, 47, 25], kid=[0, 35, 70], sick=[35, 26], camp='營地',
  sk=dict(food='放牧', craft='皮毛和木工', lore='記天象、治牲口', talk='交際', fight='騎射', care='照顧人')),
 'town': dict(name='城鎮', does='人擠人的地方。什麼都買得到，病也傳得快', care=54, kit=['straw', 'cloth', 'rope'], gap=10, wean=7, grown=15, ways='pa', cap=2, luck=[4, 18, 56, 22], kid=[0, 25, 60], sick=[90, 25], camp='城裡',
  sk=dict(food='做工', craft='手藝', lore='讀書識字', talk='買賣和人情', fight='打架防身', care='照顧人'))}
CAUSE = {'still': ['生下來沒有呼吸', ''], 'breath': ['沒能撐過最初幾分鐘', ''], 'tet': ['臍風', '從斷臍的傷口進去的病'], 'small': ['太小、太弱', '身體還沒長好'], 'gut': ['拉肚子', '水和食物不乾淨'], 'lung': ['咳嗽發燒', '冬天最多'], 'heat': ['發高燒', '蚊子、傷口，或不知道哪裡來的燒'],
 'pox': ['天花', '人越擠，傳得越快。活下來的人不會再得'], 'hun': ['挨餓', '先是瘦，再來是一場小病'], 'acc': ['意外', '水、火、摔傷、牲口'], 'vio': ['被人殺害', '爭獵場、搶牲口、打仗'], 'blood': ['難產，流血不止', ''], 'worn': ['難產，孩子生不下來', ''], 'fit': ['子癇', ''], 'fever': ['產褥熱', '生產後幾天發高燒'], 'old': ['老了', '身體一點一點停下來'], 'ill': ['久病', '拖了很久的病'], 'ink': ['紋面的傷口發炎', '']}
TRAIT = {'bold': ['大膽', '敢冒險，也比較常受傷'], 'wary': ['小心', '出意外的機會少，機會也少'], 'kind': ['心軟', '照顧人學得快，別人的事也放在心上'], 'stub': ['倔', '撐得住，不肯低頭'], 'curi': ['好奇', '學東西快'], 'quiet': ['話少', '壓力放在心裡'], 'merry': ['愛笑', '難過的事過得快'], 'hard': ['記仇', '不好惹，也不容易放下']}
AIMS = {
 'baby': {'carry': ['一直貼身帶著', '摔不著、燙不著。媽媽做的事會少'], 'share': ['大家輪流抱', '媽媽能做事，抱的人多，咳嗽也傳得到'], 'field': ['放在幹活的地方旁邊', '家裡多一份工，孩子比較容易出事']},
 'small': {'play': ['跟著大孩子玩', '長膽子，也長本事'], 'near': ['跟在老人身邊', '比較安全，聽很多故事'], 'help': ['幫忙看更小的', '學會照顧人']},
 'child': {'food': ['學找吃的', '以後養得活自己'], 'craft': ['學手藝', ''], 'lore': ['學認東西', ''], 'care': ['照顧弟妹', '家裡大人能去做事'], 'play': ['去玩', '沒那麼悶，也常受傷']},
 'grown': {'work': ['多做事', '吃的多，人也累'], 'craft': ['做手藝', '換家當'], 'lore': ['學東西', ''], 'talk': ['和人來往', '名聲會變'], 'fight': ['練打鬥、守夜', ''], 'home': ['陪家裡的人', '孩子長得好，心裡也輕'], 'rest': ['歇一歇', '身體和心情回得快']},
 'old': {'tell': ['把會的教給小的', ''], 'light': ['做點輕的活', ''], 'rest': ['歇著', '']}}
NAMES = {'forage': {'f': ['晨霧', '小鹿', '蜂蜜', '蘆葦', '細雨', '紅果', '夜鶯', '軟沙', '白鷺', '月影', '乾草', '清泉', '橡實', '羽毛', '早霜', '彩貝', '野莓', '螢火'], 'm': ['石頭', '長腿', '風口', '熊掌', '落葉', '硬木', '大魚', '遠路', '火種', '灰狼', '高崖', '赤足', '老鷹', '深谷', '夜行', '骨刀', '響雷', '逆流']}, 'tribe': {'f': ['小米', '織雲', '山百合', '露水', '藤花', '月桃', '竹影', '斑鳩', '苧麻', '朝霞', '溪石', '紅豆', '小杉', '歌鳥', '薑花', '晚星', '青苔', '細線'], 'm': ['山豬', '石板', '雲豹', '松煙', '獵刀', '赤楊', '鷹羽', '溪頭', '黑熊', '陡坡', '飛鼠', '老藤', '山風', '硬弓', '樟木', '水鹿', '岩壁', '火塘']}, 'farm': {'f': ['招娣', '春妹', '穗兒', '桂花', '阿秀', '小滿', '禾花', '冬梅', '銀杏', '麥香', '秋菊', '蓮子', '巧妹', '杏兒', '臘梅', '棗花', '細妹', '滿月'], 'm': ['狗子', '石柱', '長根', '阿旺', '守田', '春生', '大牛', '有糧', '鐵蛋', '秋實', '福來', '老實', '土生', '金水', '牛娃', '地生', '柱子', '喜雨']}, 'herd': {'f': ['白駒', '乳香', '星子', '雪花', '羊鈴', '長辮', '青草', '月牙', '紅馬', '雲雀', '小雪', '銀鐙', '駝鈴', '清風', '奶豆', '朝露', '飛燕', '藍天'], 'm': ['長風', '黑馬', '鐵蹄', '狼牙', '大雪', '套索', '遠山', '弓弦', '野火', '蒼鷹', '石羊', '快箭', '白額', '烏雲', '硬鞍', '河灣', '烈日', '雪豹']}, 'town': {'f': ['玉娘', '巧雲', '素琴', '寶珠', '翠兒', '蘭香', '月英', '秀貞', '雪梅', '彩鳳', '金枝', '如意', '佩文', '淑芬', '小紅', '婉兒', '繡春', '阿滿'], 'm': ['文遠', '阿福', '德順', '子安', '小寶', '進財', '伯年', '來喜', '永昌', '長庚', '秉文', '阿貴', '世榮', '廣生', '志明', '得利', '春暉', '有才']}}
SEAS = [['春', 100, 95], ['夏', 145, 70], ['秋', 95, 90], ['冬', 60, 145]]  # 名稱、腸胃、呼吸
MARK = {'brow': ['平安紋', '額頭上。活過最危險的那幾年才有'], 'chin': ['成人紋', '下巴上。被認為能養家、能守住獵場'], 'cheek': ['成人紋', '兩頰上。被認為織得好、撐得起一個家'], 'brand': ['刺字', '在城裡，臉上有字的是犯人或軍人']}
SCAR = {'pox': '麻臉', 'limp': '跛腳', 'hand': '少了手指', 'feet': '裹過的腳', 'burn': '燙傷的疤', 'arrow': '箭傷'}
# 有人來說親的最小年紀（女、男）。全部滿十八歲；時代越晚越往後退。家境好、念書多的再晚一點
RIPE = {'stone': [18, 18], 'iron': [18, 18], 'song': [18, 19], 'clean': [19, 21], 'now': [25, 27]}
# 已經有幾個孩子以後，再懷孕的機會剩幾成（避孕）。沒有寫的時代都是一百
BIG = {'now': {'forage': [100, 100, 80, 60, 40, 20], 'tribe': [70, 36, 16, 6, 2, 0], 'farm': [70, 30, 10, 3, 0], 'herd': [80, 46, 24, 10, 4, 0], 'town': [60, 20, 5, 0]}, 'clean': {'town': [100, 100, 100, 90, 76, 60]}}
# 你出生以前，家裡已經有第一個、第二個……孩子的機會
OSB = {'now': {'forage': [88, 76, 64, 50, 30], 'tribe': [60, 30, 10, 2], 'farm': [58, 22, 4], 'herd': [66, 34, 12, 3], 'town': [48, 12, 2]}}
def main():
    T = {so: {e: [min(90000, round(h * TRIM.get(so + '.' + e, [1, 1, 1])[0 if y < 1 else 1 if y < 15 else 2])) for y, h in enumerate(table(*v, e))] for e, v in q.items()} for so, q in AIM.items()}
    out = dict(pool=dict(P01=[112, 15], P02=[142, 14], P03=[196, 16], P04=[48, 18], P05=[176, 18], F24=[108, 24]), schema=1, note='五種社會、五個時代、各階級的一生。每一歲的危險照史料與人類學統計校準，出處與假設見 docs/life_history.md。', first=dict(so='tribe', era='iron', cls='common'), order=list(SOC), eras={so: list(q) for so, q in AIM.items()}, soc=SOC, cls={so: {e: classes(so, e) for e in q} for so, q in AIM.items()}, aim={so: {e: list(v) for e, v in q.items()} for so, q in AIM.items()}, haz=T, mix=MIX, cause=CAUSE, trait=TRAIT, aims=AIMS, names=NAMES, season=SEAS, mark=MARK, scar=SCAR, ripe=RIPE, big=BIG, osb=OSB, grn=dict(now=18))
    (B / 'base.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"'), 'utf-8'); print({k: {e: (t[0], sum(t[1:5]), t[30], t[60]) for e, t in v.items()} for k, v in T.items()})
if __name__ == '__main__': main()
