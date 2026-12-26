"""產生 content/world/world.json：大災落到一家人頭上時的事件牌，和說給人聽的字。用法：python -m tools.world_content
死多少、少多少全部來自地圖的 disaster.json，這裡只有選擇和文字。要改內容改這支，不要直接改 JSON。

牌的格式沿用 content/saga/events.json，kind 一律是 sys（由規則放進來）。多三種效果：
  wtoll n  照這一場在這一縣的死亡率 × n% 算一次        wloss n  照這一場的損失 × n% 扣一次        wmove  逃到地圖上那一場災民真的去的縣
when：before 先讓人決定再算死傷；after 先算死傷，剩下的人再決定。to：1 是地圖上真的有人往那裡逃才選得到。
"""
import json, pathlib
A = lambda *e: [list(x) for x in e]
def opt(k, t, e, g='', r='', **x): d = dict(k=k, t=t, e=e); g and d.update(g=g); r and d.update(r=r); d.update(x); return d
def go(t, *e, **x): return opt('go', t, A(*e, ('wmove',), ('st', 'all', 12)), 'r', to=1, **x)
CARD = [
    dict(k='quake', when='after', name='地在搖', text='碗先響，然後是牆。等到不搖了，外面全是灰。', now='手機先響，然後整棟樓在動。等到不搖了，路燈全是暗的。', opts=[
        opt('dig', '去挖壓在下面的人', A(('name', 6), ('hp', 'me', -8), ('st', 'me', 8), ('sk', 'me', 'care', 4)), 'c', '你挖到第二天早上。有一個還會說話。', **{'if': [['grown']]}),
        opt('out', '全家睡在外面，等它真的不搖', A(('st', 'all', 4), ('haz', 'all', 'lung', 130, 3)), 's', '夜裡又搖了三次。沒有人敢進屋。'),
        go('房子沒了，去投靠別的縣')]),
    dict(k='wave', when='after', name='海退得很遠', text='魚在沙灘上跳。老人喊大家往山上跑。水回來的時候，比樹還高。', now='警報響了四十分鐘。水回來的時候，堤防像一條線。', opts=[
        opt('high', '在高處等到天亮', A(('st', 'all', 10), ('haz', 'all', 'gut', 150, 3)), 's', '天亮以後，認不出哪裡是自己家。'),
        opt('look', '水一退就下去找人', A(('name', 6), ('st', 'me', 12), ('die', 'me', 'acc', 14)), 'c', '第二道水來之前，你拉上來兩個。', **{'if': [['grown']]}),
        go('不在海邊住了')]),
    dict(k='slide', when='after', name='河忽然不流了', text='上游的山垮下來，把河堵住。過了幾天，水一次全部衝下來。', opts=[
        opt('dig', '去清路、找牲口', A(('goods', 1), ('hp', 'me', -6)), 'c', **{'if': [['grown']]}), opt('wait', '搬到坡上，等河穩下來', A(('food', -12), ('st', 'all', 4)), 's'), go('這裡的田回不來了')]),
    dict(k='erupt', when='after', name='白天黑了', text='灰像雪一樣落下來，積到膝蓋。牲口不肯吃草。', opts=[
        opt('sweep', '爬上屋頂掃灰', A(('hp', 'me', -5), ('haz', 'all', 'lung', 140, 4)), 'c', '不掃，屋頂會塌。'), opt('in', '用濕布蓋住口鼻，不出門', A(('food', -10), ('haz', 'all', 'lung', 112, 4)), 's'), go('帶得走的都帶走')]),
    dict(k='solar', when='after', name='天上有光，地上全黑', text='夜裡整片天是紅的綠的，很好看。', now='極光一直到這麼南邊。然後所有的燈一起熄掉，好幾天沒有回來。', opts=[
        opt('share', '和鄰居一起煮、一起點蠟燭', A(('name', 3), ('st', 'all', -3)), 'c'), opt('stock', '搶在別人前面去買水和電池', A(('goods', -2), ('st', 'all', 3)), 's')]),
    dict(k='flood', when='before', name='水一直漲', text='堤上有人敲鑼。河和路已經分不出來。', now='簡訊說要撤離。水已經到第二級臺階。', opts=[
        opt('roof', '把孩子和糧食送上高處', A(('wtoll', 100), ('wloss', 85), ('haz', 'all', 'gut', 170, 3)), 'c'),
        opt('dike', '上堤去扛沙包', A(('wtoll', 125), ('wloss', 55), ('name', 7), ('hp', 'me', -7), ('st', 'me', 6)), '', '天快亮的時候，水停在離你膝蓋一寸的地方。', **{'if': [['grown']]}),
        opt('leave', '不等了，現在就走', A(('wtoll', 40), ('wloss', 130), ('haz', 'all', 'gut', 125, 3)), 's'), go('走了就不回來', ('wtoll', 40), ('wloss', 130))]),
    dict(k='storm', when='before', name='風從海上來', text='燕子飛得很低，雲像牆一樣推過來。', now='氣象預報說今天晚上登陸。', opts=[
        opt('tie', '綁好屋頂，全家擠在一間', A(('wtoll', 100), ('wloss', 90)), 'c'), opt('hall', '去廟裡或石頭房子躲', A(('wtoll', 45), ('wloss', 115), ('st', 'all', 3)), 's'),
        opt('boat', '去把船拖上岸', A(('wtoll', 105), ('die', 'me', 'acc', 10), ('wloss', 55), ('goods', 1)), '', **{'if': [['grown']]}), go('風停了就搬走', ('wtoll', 90), ('wloss', 110))]),
    dict(k='drought', when='before', name='一直不下雨', text='田裂開了，手放得進去。糧價一天貼一張紙。', now='水庫見底了。田停灌，菜價漲了三倍。', opts=[
        opt('thin', '少吃一頓，撐到下雨', A(('wtoll', 100), ('gr', 'all', -12)), 'c'), opt('sell', '賣掉東西買糧', A(('wtoll', 45), ('goods', -8), ('food', 40)), 's', **{'if': [['goods', '>=', 8]]}),
        opt('loan', '去借糧，以後加倍還', A(('wtoll', 55), ('food', 46), ('flag', 'debt', 2)), ''), go('離開這裡，去外地找吃的', ('wtoll', 70), ('hp', 'all', -8))]),
    dict(k='locust', when='before', name='天邊那片雲在動', text='它們落下來的時候，像下雨。半天以後，田裡只剩稈子。', opts=[
        opt('beat', '點火、敲盆、挖溝', A(('wtoll', 90), ('food', 12), ('hp', 'me', -5), ('name', 3)), 'c'), opt('eat', '抓來炒了吃', A(('wtoll', 85), ('gr', 'all', -6), ('food', 8)), 's', '脆的。孩子說還要。'), go('去沒有蟲的地方', ('wtoll', 70))]),
    dict(k='cold', when='before', name='夏天下霜', text='太陽是白的，照在身上沒有熱。稻子沒有抽穗。', opts=[
        opt('thin', '省著吃，把種子留下來', A(('wtoll', 100), ('gr', 'all', -10), ('haz', 'all', 'lung', 125, 4)), 'c'), opt('kill', '先把牲口殺了醃起來', A(('wtoll', 60), ('goods', -5), ('food', 34)), 's', **{'if': [['goods', '>=', 5]]}), go('往南走', ('wtoll', 75), ('hp', 'all', -8))]),
    dict(k='plague', when='before', name='有人在路上倒下', text='先是外地來的人，然後是隔壁。沒有人知道怎麼傳的。', now='新聞說這種病以前沒有見過。醫院門口排到馬路上。', opts=[
        opt('shut', '關起門，誰都不見', A(('wtoll', 55), ('food', -18), ('st', 'all', 8)), 's'), opt('help', '照常過，替生病的人送水', A(('wtoll', 125), ('name', 8), ('sk', 'me', 'care', 5)), '', '他們的孩子後來都叫你一聲。'),
        opt('stay', '照常過日子', A(('wtoll', 100)), 'c'), go('趁還走得動，離開這裡', ('wtoll', 80), ('food', -14))]),
    dict(k='fire', when='before', name='半座城在燒', text='風往這邊吹。天是紅的，灰落在手背上還是燙的。', opts=[
        opt('kids', '抱著孩子先跑', A(('wtoll', 50), ('wloss', 125)), 'c'), opt('box', '先搶東西出來', A(('wtoll', 130), ('wloss', 60)), '', **{'if': [['grown']]}), opt('chain', '排隊傳水', A(('wtoll', 100), ('wloss', 85), ('name', 6)), 's')])]
CAUSE = {'w_quake': ['地震', '房子壓下來'], 'w_wave': ['海嘯', '海水推上岸'], 'w_slide': ['山崩', '堵住的河一次衝開'], 'w_erupt': ['火山', ''], 'w_cold': ['寒年', '沒有收成，又冷'], 'w_storm': ['颱風', ''], 'w_flood': ['洪水', ''], 'w_drought': ['旱災', '先是餓，再來是一場小病'], 'w_locust': ['蝗災', '田裡什麼都沒有留下'], 'w_plague': ['瘟疫', '跟著人和貨走'], 'w_fire': ['大火', ''], 'w_solar': ['停電', '需要電才活得下去']}
KIND = dict(quake='地震', wave='海嘯', slide='山崩堵河', erupt='火山', cold='寒年', storm='颱風', flood='洪水', drought='乾旱', locust='蝗災', plague='瘟疫', fire='大火', solar='太陽風暴')
NEWS = dict(realm='這裡換了主人：{a}，變成{b}。', fall='{a}這一朝垮了。{why}。外面很亂。', rise='{a}又立了新的一朝。', lang='年輕人改說{b}了，老人還說{a}。', script='公文換了一種字。', script0='這裡開始有人會寫字。', place='這裡改了名字，從{a}叫成{b}。', coin='買東西開始用{b}。', come='一群從{a}來的人在這裡住下來。', tech='這裡開始有人會{a}。', lost='會{a}的人都不在了。沒有人知道怎麼做。')
WHY = dict(old='積弊太久，管不動了', dis='大災以後，人心散了', poor='國庫空了')
ERA = dict(stone='早期農村', iron='古代', song='近古', clean='消毒之後', now='現代')
def main():
    p = pathlib.Path(__file__).resolve().parent.parent / 'content/world/world.json'; p.parent.mkdir(parents=True, exist_ok=True)
    l = [dict(c, k='w_' + c['k'], kind='sys', src='h') for c in CARD]
    p.write_text(json.dumps(dict(schema=1, note='由 tools/world_content.py 產生，不要直接改。', list=l, cause=CAUSE, kind=KIND, news=NEWS, why=WHY, era=ERA), ensure_ascii=False, indent=1), 'utf-8'); print(p, len(l))
if __name__ == '__main__': main()
