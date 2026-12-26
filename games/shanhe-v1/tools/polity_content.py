"""誰說了算：七種社會的位子、事情、危機、改制條件與文字。產生 content/polity/polity.json。用法：python3 -m tools.polity_content
人名、地名、派別都是編的；數字是遊戲的假設。
"""
import json, pathlib
FN = {  # 名稱, 權的重量, 一句話
 'move': ['走哪裡', 5, '往哪裡遷、去哪裡打獵或放牧'], 'share': ['分配', 10, '東西怎麼分，誰要交多少'], 'judge': ['評理', 8, '吵架和官司由誰說了算'], 'rite': ['祭祀', 7, '祭祖、看天、安人心'], 'war': ['打仗', 18, '誰能叫人拿起武器'], 'health': ['看病', 2, '生病的人和乾淨的水'], 'store': ['倉糧', 4, '存糧，荒年拿出來'], 'water': ['水利', 4, '渠、堤、橋'], 'local': ['管地方', 8, '每一塊地方有人管'], 'post': ['用人', 13, '決定誰去坐哪個位子'], 'edict': ['定奪', 14, '每天送上來的事由誰決定'], 'watch': ['監察', 7, '查別人有沒有拿錢'], 'trade': ['買賣', 5, '市場、商隊、工廠'], 'road': ['道路', 3, '路、驛站、鐵路'], 'school': ['學校', 3, '教人讀書做事'], 'order': ['治安', 6, '抓賊、守夜、巡街'], 'labor': ['勞動', 3, '工時、工錢、工傷'], 'coin': ['錢幣', 6, '錢值多少，借不借得到'], 'law': ['立法', 12, '規矩怎麼訂、怎麼改']}
HOW = {'all': ['大家一起', '沒有特定的人'], 'skill': ['看本事', '最會的人來做'], 'age': ['看年紀', '年長的人來做'], 'clan': ['族裡推舉', '自己族裡選出來'], 'birth': ['世襲', '父母傳給孩子'], 'pick': ['上面指派', '上面信任的人'], 'exam': ['考試', '考得過才能當'], 'vote': ['投票', '大家投票選出來'], 'lot': ['抽籤', '抽到誰就是誰'], 'order': ['自己人選', '寺院或行會自己選'], 'term': ['固定任期', '任期內不能隨便換掉']}
def n(k, nm, up, fn, how, st=100, tx='', **x): return dict(k=k, nm=nm, up=up, fn=fn, how=how, st=st, tx=tx, **x)
F = {}
F['band'] = dict(n='遊群', so='forage', era='stone', cls='common', ppl=46, food=60, cash=20, span=8, rule='talk', pay=0, head='火堆邊的大家', unit='火堆', money='剩下的肉和皮毛', hows=['all', 'skill', 'age'],
 tx='幾十個人一起走。沒有人能命令別人，不喜歡的人可以自己走開。會打獵的人說話有人聽，但他叫不動誰。', gov='大家圍著火說到都點頭，才算數。',
 fn=dict(move='往哪裡走', share='分肉', judge='勸架', rite='說故事和送別', health='草藥'),
 o=[n('head', '火堆邊的大家', -1, ['share', 'judge'], 'all', 170, '所有大人都能說話。', kd='group'), n('hunter', '老獵手', 0, ['move'], 'skill', 100, '他知道獸往哪裡去。說錯幾次，就沒有人聽了。'), n('teller', '記得故事的人', 0, ['rite', 'health'], 'age', 150, '年紀最大，記得每一年的事，也認得草藥。')])
F['tribe'] = dict(n='部落', so='tribe', era='stone', cls='common', ppl=900, food=110, cash=60, span=7, rule='council', pay=0, head='長老會', unit='氏族', money='穀子、豬和布', hows=['skill', 'age', 'clan', 'birth'], ar=4,
 tx='四個氏族住在同一片山坡。大事由長老會商量；打仗的時候才推一個人出來帶頭，打完就回去種地。', gov='四個氏族裡要有三個點頭。',
 fn=dict(share='分糧和交換', judge='評理', rite='祭祖和看天', war='打仗', order='守夜', health='看病', local='氏族自己的事'),
 o=[n('head', '長老會', -1, ['judge', 'order'], 'age', 150, '各氏族的老人。他們只能勸，不能罰。', kd='group'), n('clan1', '石氏族長', 0, ['local', 'share'], 'clan', 158, '', area=1), n('clan2', '水氏族長', 0, ['local', 'share'], 'clan', 158, '', area=1), n('clan3', '鹿氏族長', 0, ['local', 'share'], 'clan', 158, '', area=1), n('clan4', '竹氏族長', 0, ['local', 'share'], 'clan', 158, '', area=1), n('priest', '祭司', 0, ['rite', 'health'], 'skill', 142, '收成好的時候大家信他，收成壞的時候大家怪他。'), n('warlead', '戰時頭領', 0, ['war'], 'skill', 90, '要打仗才有的位子。打完就該交回來。', temp=1)])
F['nomad'] = dict(n='游牧聯盟', so='herd', era='iron', cls='chief', ppl=60000, food=90, cash=160, span=7, rule='khan', pay=74, head='可汗', unit='部', money='皮毛和銀子', hows=['skill', 'birth', 'pick', 'clan'], ar=2,
 tx='許多部合成一個聯盟，分成左右兩翼。打勝仗、有東西分，大家就跟著；分不到東西，隔年春天就有人往別的地方走。', gov='大會上，各部過半數點頭。不點頭的部可能會走。',
 fn=dict(move='遷徙和草場', share='抽稅和分賞', judge='斷事', rite='祭天', war='打仗', local='管各部', trade='商隊', edict='可汗的命令', order='守營帳'),
 o=[n('head', '可汗', -1, ['edict', 'judge'], 'birth', 168, '他要一直分東西給跟著他的人。', kd='head'), n('left', '左翼王', 0, ['local', 'war', 'move'], 'birth', 236, '東邊各部的頭。照規矩，常常是下一個可汗。', area=1), n('right', '右翼王', 0, ['local', 'war', 'move'], 'birth', 236, '西邊各部的頭。', area=1), n('guard', '親衛', 0, ['order'], 'pick', 100, '從各部挑來的年輕人，只聽可汗的。'), n('shaman', '大祭司', 0, ['rite'], 'skill', 90, ''), n('trader', '管商隊的人', 0, ['trade', 'share'], 'pick', 156, '定居的城裡來的，會算帳、會寫字。')])
F['city'] = dict(n='城邦', so='town', era='iron', cls='merchant', ppl=30000, food=120, cash=200, span=9, rule='assembly', pay=78, head='公民大會', unit='人', money='銀幣', hows=['lot', 'vote', 'exam', 'order'],
 tx='一座城和城外的田。大事在廣場上投票。很多官用抽籤選，一年一換。那個時候能投票的只有成年的男公民，女人、奴隸和外地人都不算。', gov='到場的人要夠，贊成的要過半。',
 fn=dict(law='訂法律', edict='大事表決', judge='審案', war='打仗', share='收捐', coin='鑄錢', trade='市場', rite='神廟', water='泉水和水道', order='巡城', store='買糧'),
 o=[n('head', '公民大會', -1, ['law', 'edict'], 'all', 168, '能到廣場上的都能投票。', kd='group'), n('council', '議事會', 0, ['order', 'share'], 'lot', 172, '抽籤抽出來的幾百個人，輪流排議程。', kd='group'), n('general', '將軍們', 0, ['war'], 'vote', 98, '打仗不能靠抽籤，這個位子用選的。'), n('court', '陪審法庭', 0, ['judge'], 'lot', 108, '每天早上抽籤，抽到的人去聽案子。', kd='group'), n('market', '市場官', 0, ['trade', 'coin'], 'lot', 166, ''), n('temple', '神廟', 0, ['rite'], 'order', 100, ''), n('grain', '穀物官', 0, ['store', 'water'], 'lot', 150, '')])
F['kingdom'] = dict(n='王國', so='farm', era='iron', cls='lord', ppl=300000, food=130, cash=220, span=7, rule='lords', pay=76, head='國王', unit='封君', money='銀子和糧', hows=['birth', 'pick', 'order'], ar=4,
 tx='國王把地分給四個封君，封君替他收租、審案、帶兵。國王真正管得到的，只有自己家的田和都城。', gov='國王自己家的事他說了算。要動封君的權，得有一半以上的封君點頭。',
 fn=dict(edict='國王的命令', share='收租', judge='審案', war='打仗', local='管領地', rite='祭祀', store='倉糧', trade='行會和市集', school='抄書和教字', order='都城的治安'),
 o=[n('head', '國王', -1, ['edict', 'order'], 'birth', 164, '', kd='head'), n('steward', '王室總管', 0, ['store'], 'pick', 100, '管國王家的倉和鑰匙。慢慢地，全國的帳也來問他。'), n('lord1', '東邊的封君', 0, ['local', 'share', 'war', 'judge'], 'birth', 278, '', area=1), n('lord2', '南邊的封君', 0, ['local', 'share', 'war', 'judge'], 'birth', 278, '', area=1), n('lord3', '西邊的封君', 0, ['local', 'share', 'war', 'judge'], 'birth', 278, '', area=1), n('lord4', '北邊的封君', 0, ['local', 'share', 'war', 'judge'], 'birth', 278, '', area=1), n('temple', '寺院', 0, ['rite', 'school'], 'order', 152, '識字的人都在這裡。'), n('guild', '城裡的行會', 0, ['trade'], 'order', 100, '')])
F['dynasty'] = dict(n='王朝', so='town', era='song', cls='official', ppl=18000000, food=150, cash=260, span=6, rule='edict', pay=70, head='皇帝', unit='大臣', money='銀子', hows=['exam', 'pick', 'birth', 'order'], ar=0,
 tx='官由考試選出來，可以調走，也可以免職。上面是一個皇帝，他一句話就能裁掉一個衙門。事情不會因此變少，只會往上堆。', gov='皇帝下詔，馬上算數。下面照不照做是另一回事。',
 fn=dict(edict='批奏章', post='派官', share='收稅', store='倉糧', rite='禮儀', school='科舉和學校', war='打仗', judge='審案', water='河工和堤', road='驛路', watch='查貪官', local='州縣', order='治安', coin='鑄錢'),
 o=[n('head', '皇帝', -1, ['edict'], 'birth', 100, '', kd='head'), n('chief', '丞相府', 0, ['edict', 'post'], 'pick', 150, '所有的奏章先到這裡，挑重要的給皇帝看。'), n('hu', '戶部', 1, ['share', 'store', 'coin'], 'exam', 194, ''), n('li', '禮部', 1, ['rite', 'school'], 'exam', 138, ''), n('bing', '兵部', 1, ['war'], 'exam', 80, '管兵籍和糧餉，不能自己帶兵。'), n('xing', '刑部', 1, ['judge'], 'exam', 90, ''), n('gong', '工部', 1, ['water', 'road'], 'exam', 142, ''), n('yushi', '御史臺', 0, ['watch'], 'exam', 88, '可以罵任何人，包括皇帝。'), n('zhou', '州縣官', 1, ['local', 'order'], 'exam', 140, '幾百個州縣，三年一調，不准在自己家鄉當官。'), n('north', '北邊的節帥', 0, ['war'], 'pick', 75, '守邊的大軍在他手上。')])
F['nation'] = dict(n='工業國家', so='town', era='now', cls='official', ppl=32000000, food=220, cash=300, span=9, rule='bill', pay=82, head='總理和內閣', unit='席', money='國庫', hows=['vote', 'exam', 'pick', 'term'], ar=0,
 tx='事情太多，沒有一個人懂得全部。訂規矩的、辦事的、審判的分開，互相管。每一個部又分出很多局。改一個部，要先過國會。', gov='國會要有過半的人到場，贊成的過半，才算數。',
 fn=dict(law='立法', edict='內閣決策', judge='審判', share='稅和預算', coin='貨幣和銀行', war='國防', order='警察', local='地方政府', school='學校', health='公共衛生', labor='勞動', road='鐵路和公路', water='水庫和堤防', trade='工商', watch='審計', post='文官考用'),
 o=[n('head', '總理和內閣', -1, ['edict', 'post'], 'vote', 150, '', kd='head'), n('parl', '國會', -1, ['law'], 'vote', 100, '錢要花在哪裡、部要不要設，都在這裡投票。', kd='group', fix=1), n('court', '法院', -1, ['judge'], 'term', 92, '法官有任期保障，內閣不能換掉他們。', fix=1), n('fin', '財政部', 0, ['share'], 'exam', 90, ''), n('bank', '中央銀行', 0, ['coin'], 'term', 88, ''), n('def', '國防部', 0, ['war'], 'pick', 98, '部長是文人，將軍聽部長的。'), n('home', '內政部', 0, ['order', 'local'], 'pick', 160, ''), n('works', '工務部', 0, ['road', 'water'], 'exam', 142, ''), n('edu', '教育部', 0, ['school', 'health'], 'exam', 118, '衛生只是裡面的一個小科。'), n('ind', '工商部', 0, ['trade', 'labor'], 'pick', 118, '勞工的事也歸這裡管。'), n('audit', '審計院', -1, ['watch'], 'term', 88, '', fix=1)])
# 每件事單獨設一個位子的時候叫什麼
OFF = dict(
 band=dict(share='分肉的人', judge='勸架的人', move='帶路的人', rite='送別的人', health='認草藥的人'),
 tribe=dict(share='管交換的人', judge='評理的人', rite='主祭', war='頭領', order='年輕人的守夜隊', health='治病的人', local='寨頭'),
 nomad=dict(move='管草場的人', share='收稅的人', judge='斷事官', rite='祭天的人', war='大將', local='管部民的人', trade='商隊頭', edict='管印信的人', order='巡營隊'),
 city=dict(law='訂法委員', edict='主席團', judge='巡迴法庭', war='艦隊', share='收捐官', coin='鑄錢所', trade='度量官', rite='祭司團', water='水道官', order='巡城隊', store='糧倉官'),
 kingdom=dict(edict='掌印大臣', share='財務官', judge='王家法庭', war='國王的常備軍', local='巡按', rite='祭司', store='王家糧倉', trade='市集官', school='王家學堂', order='都城守衛'),
 dynasty=dict(edict='內閣', post='吏部', share='度支司', store='常平倉', rite='太常寺', school='國子監', war='樞密院', judge='大理寺', water='河道總督', road='驛傳司', watch='都察院', local='巡撫', order='巡檢司', coin='錢監'),
 nation=dict(law='法制委員會', edict='國務辦公室', judge='行政法庭', share='國稅局', coin='金融監理會', war='參謀本部', order='警政署', local='地方發展部', school='學校署', health='衛生部', labor='勞動部', road='交通部', water='水利署', trade='經濟部', watch='廉政署', post='人事總局'))
SH = dict(  # 沒有名分的權
 nomad=dict(edict=['可汗的親信', '沒有職位，可是見可汗要先經過他。']), kingdom=dict(edict=['寵臣', '國王只聽他的。']),
 dynasty=dict(edict=['近侍', '奏章太多，皇帝叫身邊的人先看。'], post=['外戚', '太子還小，太后的娘家人說話開始有分量。']), city=dict(law=['會說話的人', '沒有當官，可是他一開口，廣場上就跟著喊。']),
 nation=dict(labor=['工會', '沒有人替工人說話，工人自己組了起來。'], trade=['大財團', '工廠和報紙都是他們的，部長也要接他們的電話。']))
VOTER = dict(
 talk=[['東邊的火堆', 1], ['有新生兒的火堆', 1], ['老獵手家', 1], ['新來的火堆', 1], ['年輕人的火堆', 1], ['會做石器的火堆', 1], ['寡婦家的火堆', 1], ['走最慢的火堆', 1]],
 assembly=[['船員和漁家', 40], ['城外的農家', 35], ['工匠和商人', 25]], bill=[['河派', 38], ['山派', 34], ['港派', 28]])
# 出事：[名字, 一句話, 改制窗口對到的事, 選項]  選項：[代號, 說法, 後果說明, 效果]
def cr(name, tx, fn, opt, **x): return dict(n=name, tx=tx, fn=fn, opt=[dict(k=a, t=b, w=c, e=d) for a, b, c, d in opt], **x)
CR = {
 'famine': cr('饑荒', '倉裡沒有糧了。有人開始離開。', ['store', 'share'], [['open', '把剩下的都拿出來分', '人心穩一點，庫空掉', dict(cash=-40, unrest=-22, legit=8, ppl=-1)], ['free', '這一年先不收', '少收一季', dict(cash=-25, unrest=-14, legit=4, ppl=-2)], ['hide', '先不要說出去', '現在沒事，以後更糟', dict(unrest=14, legit=-10, ppl=-4)]]),
 'flood': cr('潰堤', '堤破了，水進了田和村子。', ['water', 'store'], [['dike', '徵人去堵', '最快止住水，人很累', dict(dam=22, unrest=8, ppl=-1)], ['save', '先救人和糧', '人活下來，堤還是破的', dict(food=-20, legit=8, ppl=0)], ['wait', '等水自己退', '', dict(food=-45, legit=-12, unrest=12, ppl=-2)]], link='flood'),
 'revolt': cr('民變', '一群人圍住了收糧的地方，不肯散。', ['share', 'local', 'judge'], [['hear', '去聽他們說，少收一點', '少一筆錢，人會散', dict(cash=-35, unrest=-34, legit=6)], ['army', '派兵', '馬上靜下來，大家記住', dict(unrest=-26, legit=-14, ppl=-1, army=1)], ['wait', '不理', '', dict(unrest=12, legit=-10, local=1)]]),
 'split': cr('吵到要分開', '有幾個火堆說，明年不跟大家一起走了。', ['share', 'judge'], [['talk', '再坐下來說一夜', '多半留得住', dict(unrest=-26, food=-6)], ['go', '好好送他們走', '人少了，不傷和氣', dict(unrest=-34, ppl=-22, legit=4)], ['wait', '當作沒聽見', '', dict(unrest=-10, ppl=-28, legit=-12)]]),
 'raid': cr('外敵打過來', '探子說，人已經到了邊上。', ['war', 'road'], [['meet', '出去打', '打贏最好，打輸最慘', dict(raid=2)], ['wall', '守住不出去', '田和外面的村子會被搶', dict(raid=1, food=-24)], ['pay', '給錢讓他們走', '花錢，明年可能再來', dict(cash=-60, legit=-10, threat=-18)]], link='front'),
 'feud': cr('兩家互相報仇', '死了一個人，接著又死了一個。', ['judge', 'order'], [['mid', '請人出來講和，賠牛賠布', '要有人聽', dict(unrest=-26, cash=-12, legit=4)], ['ban', '把動手的人趕走', '少了幾個人', dict(unrest=-18, ppl=-1)], ['wait', '那是他們自己的事', '', dict(unrest=14, ppl=-1, legit=-8)]]),
 'graft': cr('貪污案', '帳對不起來。查下去，牽到很多人。', ['watch', 'post'], [['all', '一路查到底', '乾淨了，很多位子空出來', dict(rot=-38, loy=-12, legit=8)], ['few', '辦幾個人就好', '', dict(rot=-16, legit=-2)], ['hush', '壓下來', '大家都知道', dict(rot=8, legit=-16)]]),
 'coup': cr('有人要奪權', '城門換了人守。帶兵的人說，他是來保護大家的。', ['war', 'watch'], [['deal', '給他更大的名分，請他把兵帶回去', '他會更有權', dict(coup=1)], ['fight', '調別的兵來打', '要看別人肯不肯來', dict(coup=2)], ['yield', '讓給他', '換一個人當家', dict(coup=3)]]),
 'secede': cr('有一塊地方不聽話了', '那邊送來的只有一封信，沒有糧也沒有兵。', ['local', 'war'], [['gift', '送東西，請他回來', '', dict(cash=-50, sec=1)], ['march', '出兵', '要看打不打得贏', dict(sec=2)], ['let', '讓他自己過', '少一塊地方', dict(sec=3, legit=-12)]]),
 'plague': cr('疫病', '同一條街上，好多戶人家的門都關著。', ['health', 'water'], [['close', '關起來，分糧到門口', '慢，但死的人少', dict(cash=-30, ppl=-1, legit=4)], ['pray', '大家一起祭拜', '安心一點，病沒有少', dict(unrest=-8, ppl=-3)], ['wait', '各家自己想辦法', '', dict(ppl=-4, unrest=14, legit=-10)]]),
 'strike': cr('大罷工', '工廠停了三天，火車也停了。', ['labor', 'law'], [['talk', '坐下來談工時和工錢', '工廠賺得少一點', dict(cash=-25, unrest=-32, legit=6)], ['police', '叫警察', '', dict(unrest=-14, legit=-16)], ['wait', '等他們沒錢吃飯', '', dict(cash=-35, unrest=10, legit=-8)]]),
 'run': cr('銀行擠兌', '銀行門口排了兩條街。', ['coin', 'share'], [['lend', '印錢借給銀行', '撐過去，東西會變貴', dict(unrest=-18, legit=-4, cash=-20)], ['shut', '銀行先關幾天', '', dict(unrest=10, cash=-40)], ['wait', '讓該倒的倒', '', dict(unrest=26, cash=-70, legit=-14)]]),
 'jam': cr('事情堆到看不完', '桌上的東西堆到比人還高。該回的信三個月沒有回。', ['edict', 'post'], [['night', '自己熬夜看完', '撐得了一時', dict(head=-8, jam=-60)], ['help', '找身邊的人先看', '快很多，權跟著過去', dict(jam=-90, shadow='edict')], ['wait', '放著', '', dict(legit=-10, unrest=8)]])}
# 每種社會會碰到哪些事
CS = dict(band=['split', 'plague', 'famine'], tribe=['feud', 'famine', 'raid', 'plague', 'coup'], nomad=['famine', 'raid', 'secede', 'feud', 'coup', 'jam'], city=['raid', 'famine', 'revolt', 'graft', 'coup', 'plague'], kingdom=['secede', 'raid', 'famine', 'revolt', 'feud', 'coup', 'jam'], dynasty=['flood', 'famine', 'revolt', 'raid', 'graft', 'coup', 'jam', 'plague'], nation=['strike', 'plague', 'run', 'flood', 'graft', 'raid', 'revolt', 'jam'])
# 變成別種社會：[條件代號, 數字, 說法]
NEXT = {
 'band': {'tribe': [['ppl', 120, '至少一百二十個人，才住得成四個氏族'], ['food', 60, '有存糧，能停下來種地'], ['has', 'rite', '有人專門管祭祀']]},
 'tribe': {'nomad': [['ppl', 1500, '至少一千五百人'], ['perm', 'war', '帶頭打仗的人一直都在，不是打完就散'], ['legit', 55, '大家願意跟'], ['year', 6, '這樣過了六年']],
  'kingdom': [['ppl', 2000, '至少兩千人'], ['perm', 'war', '帶頭打仗的人一直都在'], ['own', 'share', '分糧收到一個地方管，不是各氏族自己分'], ['has', 'store', '有公用的糧倉'], ['year', 10, '這樣過了十年']],
  'city': [['ppl', 2000, '至少兩千人'], ['own', 'judge', '有專門評理的地方'], ['has', 'trade', '有專門管交換的地方'], ['nobirth', 0, '沒有位子是世襲的'], ['year', 10, '這樣過了十年']], 'band': [['ppl', -200, '剩下不到兩百人']]},
 'nomad': {'kingdom': [['own', 'judge', '有專門斷事的地方'], ['has', 'store', '有冬天的糧倉，走不遠了'], ['legit', 50, '各部願意'], ['year', 10, '這樣過了十年']],
  'dynasty': [['own', 'share', '有人專門收稅，不靠分賞'], ['has', 'post', '有專門用人的地方'], ['nobirth', 1, '左右翼不再是世襲'], ['cash', 200, '庫裡有錢養官'], ['year', 10, '這樣過了十年']], 'tribe': [['legit', -35, '聯盟快散了']]},
 'city': {'kingdom': [['over', 'war', '帶兵的人比大會還有權'], ['perm', 'war', '軍隊一直都在']],
  'nation': [['own', 'law', '訂法律的和辦事的分開'], ['own', 'judge', '有獨立的法庭'], ['own', 'coin', '有專門管錢幣的地方'], ['has', 'school', '有學校'], ['ppl', 36000, '至少三萬六千人'], ['win', 0, '剛出過大事，大家才肯試'], ['year', 12, '這樣過了十二年']]},
 'kingdom': {'dynasty': [['own', 'share', '租稅收回來，直接交給國王'], ['has', 'post', '有專門用人的地方'], ['nobirth', 1, '管地方的人不再世襲'], ['headpow', 0, '國王的權比任何人都大'], ['year', 10, '這樣過了十年']],
  'city': [['own', 'law', '有訂法律的會議'], ['nobirth', 0, '沒有位子是世襲的，連國王也不是'], ['win', 0, '剛出過大事，大家才肯試'], ['year', 10, '這樣過了十年']], 'tribe': [['legit', -25, '國王叫不動任何人了']]},
 'dynasty': {'nation': [['own', 'law', '有獨立訂法律的地方'], ['own', 'judge', '審案的只有一個地方，不歸別人管'], ['own', 'school', '有專門管學校的地方'], ['has', 'trade', '有專門管工商的地方'], ['has', 'labor', '有人管工人的事'], ['win', 0, '剛出過大事，大家才肯試'], ['year', 12, '這樣過了十二年']], 'kingdom': [['legit', -25, '朝廷的命令出不了京城'], ['cash', -40, '國庫空了']]},
 'nation': {'dynasty': [['legit', -38, '大家不再相信國會'], ['win', 0, '剛出過大事，有人想要一個人說了算']]}}
NM = dict(
 band=dict(sur=[''], m=['黑石', '快腳', '長臂', '灰狼', '大樹', '鷹眼', '冷泉', '紅土', '笑臉', '老藤'], f=['白羽', '小雨', '草籽', '月牙', '暖風', '野莓', '晨霧', '石榴', '細沙', '花鹿']),
 tribe=dict(sur=['石', '水', '鹿', '竹'], m=['達巴', '烏朗', '巴森', '古木', '卡洛', '魯也', '伊勒', '莫安'], f=['伊萊', '娜桑', '阿芸', '露蓋', '比莎', '尤瑪', '沙珊', '蘿妮']),
 nomad=dict(sur=['蒼原', '赤駒', '白帳', '長河'], m=['脫顏', '巴圖日', '哈斯朗', '也烈', '忽倫', '察罕', '帖林', '布和'], f=['阿雅倫', '其木娜', '烏蘭日', '薩仁珠', '塔娜雅', '諾敏真', '海蘭朵', '哈森瑪']),
 city=dict(sur=['', ''], m=['提里安', '卡洛斯托', '尼坎', '帕若斯', '迪米歐', '萊桑', '費隆', '阿格里翁'], f=['梅莉塔', '塔拉莎', '克洛依絲', '伊瑞娜', '菲蘿', '德洛絲', '艾琳達', '卡麗雅']),
 kingdom=dict(sur=['霍倫', '貝文', '瑟林', '葛瑞文', '奧德溫'], m=['艾德瑞', '羅蘭多', '沃倫斯', '吉伯恩', '亨佛', '席爾文', '萊諾', '柯維'], f=['瑪蒂娜', '伊索爾', '艾瑪蓮', '羅莎琳', '貝翠絲', '溫妮芙', '席拉雅', '依芳']),
 dynasty=dict(sur=['晏', '蒲', '戚', '裴', '酈', '鄢', '臧', '禤', '宓', '郗'], m=['懷素', '仲璜', '守約', '景澄', '令舟', '伯岳', '思危', '子衡', '叔言', '公垂'], f=['令儀', '蘭因', '婉之', '靜徽', '素問', '若蘅', '昭華', '淑瑗']),
 nation=dict(sur=['戚', '藍', '酈', '宓', '沙', '敖', '桑', '晏', '郗', '褚'], m=['明哲', '志遠', '冠霖', '承恩', '柏宇', '宗憲', '建勳', '文彬'], f=['雅筑', '佳穎', '靜怡', '詠晴', '惠君', '淑芬', '心怡', '美玲']))
WHY = {'NO_ONE': '{f}沒有人管，全落在{head}身上。', 'CUT': '{f}原來有人管，第 {y} 年裁掉以後，全堆到{n}那裡。', 'MANY': '{f}分給 {c} 個地方管，出了事，每一個都說不是自己的。', 'BUSY': '{n}一個地方要管 {c} 件事，{f}排在後面。', 'WEAK': '{n}的{p}做不來。', 'ROT': '{n}的錢，在路上被拿走了一部分。', 'NEW': '{n}才剛設，人還沒有到齊。', 'SPAN': '{n}底下直接管 {c} 個人，誰的話都聽不完。', 'GROW': '人越來越多，{n}還是原來那幾個人。', 'UNPAID': '薪水發不出來，{n}的人各自想辦法。', 'OK': '{f}現在夠用。', 'SKY': '這兩年天氣不好，存的糧不夠撐。', 'FOE': '外面的人這幾年變強了。', 'SICK': '人擠在一起住，病傳得很快。', 'LUCK': '沒有哪一個位子特別出錯，是一點一點積起來的。', 'STRONG': '{n}的權快要和{head}一樣大，心又不在這裡。', 'COLD': '{n}的{p}早就不滿了。'}
SAY = {'sky': '地圖上的災到了這裡。', 'open': '{name}從這一年開始記。', 'cut': '裁掉{n}。{fs}交給{m}。', 'add': '新設{n}，管{fs}。', 'merge': '{m}併進{n}。', 'give': '{f}從{m}交給{n}。', 'how': '{n}改成{h}。', 'under': '{n}改由{m}管。', 'take': '從 {c} 個地方把{f}收回來，交給{n}。', 'staff+': '{n}多派了人。', 'staff-': '{n}少了一些人。', 'seat': '{n}換人，{q}走了，{p}接手。', 'form': '{a}變成了{b}。', 'own': '給了{n}正式的名分。', 'whim': '{p}睡不好，總覺得{n}的權太大。', 'whim2': '{p}信任{m}，把{f}交給他。', 'cr': '{c}。{why}', 'face': '{c}：{o}。', 'die': '{n}的{p}過世了，{q}接手。', 'retire': '{n}的{p}年紀大了，換{q}。', 'elect': '選舉。{q}當了{n}。', 'regent': '{p}過世。繼承人才 {y} 歲，還不能管事，由{q}代管。', 'grown': '繼承人滿十八歲，自己當家。', 'heir2': '兩個人都說自己該接位，鬧了一陣，{q}坐上去。', 'shadow': '{n}開始管{f}，沒有人給過他名分。', 'temp0': '仗打完了，{n}把位子交回來。', 'temp1': '外面不平靜，推{p}出來當{n}。', 'stay': '仗打完了，{p}沒有把{n}交回來。', 'nopay': '該付 {a}，只有 {b}，少發了 {c}。', 'stuck': '大家都知道{f}要改，可是沒有人肯點頭。', 'leave': '{c}不同意，走了 {a} 個人。', 'join': '有一群人來投靠，多了 {a} 個人。', 'gone': '{n}自己過了，少了 {a} 個人。', 'coup3': '{p}坐上了{n}的位子。', 'coup2': '{m}帶兵來救，{p}被抓了。', 'coup1': '{p}得到更大的名分，把兵帶回去了。', 'win': '打贏了。', 'lose': '打輸了，外面的地方被搶。', 'pass': '通過了：{a} 票贊成，{b} 票反對，{c} 人沒來。', 'fail': '沒有通過：{a} 票贊成，{b} 票反對，{c} 人沒來。', 'fall': '{a}散了，變回{b}。', 'myout': '你的位子被裁掉了。', 'mein': '你當上了{n}。', 'closed': '換了一條路走：{o}。', 'back': '你親自去了一趟，{o}。'}
GROW = dict(band=['war', 'order'], tribe=['store', 'trade', 'water'], nomad=['store', 'post', 'coin'], city=['school', 'post', 'road', 'health', 'watch'], kingdom=['post', 'water', 'road', 'watch', 'coin', 'law', 'health'], dynasty=['trade', 'law', 'health', 'labor'], nation=[])
MAX = dict(band=170, tribe=5000, nomad=240000, city=100000, kingdom=2600000, dynasty=90000000, nation=130000000)
for k, v in dict(band=dict(war='帶頭打架的人', order='守夜的人'), tribe=dict(store='管穀倉的人', trade='管交換的人', water='管水圳的人'), nomad=dict(store='管冬糧的人', post='選百戶的人', coin='管銀子的人'), city=dict(school='學園', post='資格審查官', road='道路官', health='公共醫生', watch='查帳官'), kingdom=dict(post='掌官冊的人', water='管河渠的人', road='管道路的人', watch='查帳的使者', coin='鑄幣所', law='大議事會', health='醫院修會'), dynasty=dict(trade='市舶司', law='資政院', health='太醫局', labor='工役司')).items(): OFF[k].update(v)
for k in F: F[k]['grow'] = GROW[k]; F[k]['max'] = MAX[k]
FALL = dict(tribe='band', nomad='tribe', city='tribe', kingdom='tribe', dynasty='kingdom')
CODE = {'NO_WORLD': '這一國不在地圖裡', 'NO_FACTS': '還不知道這一年發生了什麼', 'CONFLICT': '同一年的事，內容對不起來', 'STALE': '這一年已經過了，或還沒到', 'BAD_ARGS': '指令不對', 'BAD_OP': '沒有這個指令', 'FACE_IT': '先決定眼前這件事', 'NO_NODE': '沒有這個位子', 'HEAD': '當家的位子不能這樣改', 'FIXED': '這個位子不歸辦事的人管，裁不掉', 'SHADOW': '他本來就沒有名分，要有人查得動他，或剛出過事，才趕得走', 'NO_FN': '那裡沒有管這件事', 'FULL': '位子已經太多了', 'SAME': '和現在一樣', 'LOOP': '這樣會變成自己管自己', 'NOT_YOURS': '這個位子不是上面能換的', 'BORN': '這個位子是世襲的，要先改任命方式', 'NOT_HERE': '這種社會沒有這種做法', 'NOT_READY': '條件還不夠', 'NO_CASH': '拿不出東西', 'NO_VOTE': '點頭的人不夠', 'NO_QUORUM': '到場的人不夠，這次投票不算', 'NO_AUTHORITY': '你不是當家的人，只能勸', 'ONCE': '這一季已經找過他了', 'LAST': '剩下這一個，不能再拿走', 'NO_CR': '現在沒有事要處理', 'LIMIT': '不能再多，也不能再少了', 'AREA': '這個位子管的是一塊地方，不能併到別的事裡', 'USED': '這件事已經親自去過了', 'BUSY': '上一個案子還在走'}
d = dict(fn=FN, how=HOW, form=F, off=OFF, shadow=SH, voter=VOTER, cr=CR, cs=CS, next=NEXT, fall=FALL, nm=NM, why=WHY, say=SAY, code=CODE, order=['band', 'tribe', 'nomad', 'city', 'kingdom', 'dynasty', 'nation'])
json.dump(d, open(pathlib.Path(__file__).resolve().parent.parent / 'content/polity/polity.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(json.dumps(d, ensure_ascii=False)))
