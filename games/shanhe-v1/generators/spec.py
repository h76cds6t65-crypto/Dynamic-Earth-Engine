# 規則台的說明書：每一個數字叫什麼、放在哪一組、能調到哪裡。預設值從規則模組和 dials_candidate.GEN 直接讀，不另外抄一份。
# 直接執行會寫出網頁讀的 dials.json。前面有 * 的是常用的，放在每一組最上面；其他收在「全部數字」。
# 一行：代號|名字|單位|低|高|說明。單位：y 年、g 代、p 千分比（畫面上顯示成百分比）、x 倍率、其他是照寫的量詞。低、高空著就照單位給一個安全的範圍。
# 表格的名字用 / 分開每一格。
import json,os,sys
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import dials_candidate as DL,leaves as LV
import tech_rules_candidate as T
import disaster_engine_candidate as G
S={}
S['tongue']='''
*cul.MU|口語變化多快|x|0|3900|新說法和新詞冒出來的次數，全部一起乘
*script.GROW|人越多變得越快|p|1000|1600|人數每多一倍，新說法出現得快多少。100% 是人數完全不影響。預設取自玻里尼西亞語言的研究
*script.TOP|最快到幾倍|p|1000|6000|人再多也只能快到這樣。預設約 36 萬人到頂
*script.CROWD|多少人算一倍|人|2000|80000|幾個人講、又互相往來的話，速度剛好算一倍
*cul.CONTACT|新說法傳多遠|x|200|1400|越小，每個地方各說各的
*cul.TH|多像才算同一種話|p|250|700|自創的六個語系。越高，越容易算成不同的話
*cul.THH|方字區多像才算同一種話|p|350|850|瀾語系，照上古音到方言的音變算
*cul.HAN|方字區的音變傳多久|x|200|3000|一波音變從一地傳開，要走多少年
script.LOW|最慢剩幾成|p|50|1000|大約兩百人的小地方。預設也是同一份研究量到的最小族群
script.FADE|人越多，舊詞越留得住|p|700|1000|人數每多一倍，丟掉舊詞剩幾成
cul.SND|幾年冒出一個新說法|y|2|60|機器時代以前，全天下一起算
cul.LX|幾年冒出一個新詞|y|2|60|
cul.LOST|幾年丟掉一個舊詞|y|2|60|丟了就跟人多的鄰居借
cul.BORDER|隔著國界，傳得過去幾成|p|50|1000|
cul.KIN|隔著語系，傳得過去幾成|p|0|1000|
cul.POPX|全部人口乘幾倍|x|100|5000|只影響口語變得多快，不改地圖上的人數
cul.RCH|新說法傳到鄰縣的機會|p|100|1000|越方便的時代傳得越遠|走路的時候/有了鐵器/有了紙/有了鐵路和機器/有了電/有了網路
'''
S['shift']='''
*tongue.RATE|多快改口|x|100|5000|一代裡最多有幾成人會重新選要說哪種話
*tongue.COURT|官府的話多有用|p|0|1000|管這裡的國家說哪種話，滿四代才算滿
*tongue.TRADE|做買賣的話多有用|p|0|1000|
*tongue.CLASS|學校教的話多有用|p|0|1500|乘上就學的比例
*cul.WAR|打下來的地方，多少人跟著搬來|x|0|60|越大，征服越容易讓當地改口
*cul.LAND|隔壁地少人多，過來開墾|x|0|40|
*tongue.HALF|過幾成才算改了口|p|300|800|
tongue.GEN|一代幾年|y|20|40|
tongue.SCHOOLED|學校普及時再快多少|p|0|5000|
tongue.EVEN|一開始各有多好用|p|50|1000|
tongue.REACH|出門用得到多有用|p|0|1000|占國內或往來範圍的比例乘上這個
tongue.BOOK|有字寫的話多有用|p|0|1000|只有一邊有文字，那一邊多這麼多
tongue.AKIN|同一家的話，改口慢幾成|p|50|1000|互相聽得懂一些，就不急著換
tongue.RAMP|官府的分量幾年才滿|y|10|500|
tongue.FOUND|占到多少才算有這群人|p|10|300|
tongue.GONE|少於多少算融進去了|p|1|50|
tongue.MARK|消失以後留下幾個詞，要占過多少|p|10|800|
tongue.CROWD|一代裡最多搬來幾成|p|20|800|
cul.WARYEARS|打下來以後，搬幾年|y|10|600|
cul.DENSE|鄰縣擠幾倍才會搬|倍|1|20|
cul.FLEE|老家毀了，逃去隔壁的人|p|0|600|
cul.LEAGUE|同盟裡學盟主的話|p|0|80|一代裡多少人去學
cul.SCHOOL|官學教出多少人|分之一|5|300|數字越大，越少人學
cul.REVIVE|復振的話，一開始多少人學|p|0|400|
'''
S['script']='''
*script.LAG|拼寫落後口語幾年|y|10|900|沒有印刷的時候
*script.REFORM|差多少才改拼寫|p|50|1000|學校普及的地方才會改
*script.LOAN|讀音多像才拿來借音|p|100|600|越大，借音字越多，諧音也越多
*script.REBUS|記詞的字，幾年後改拿來記音|y|30|2000|借給別的語系用以後
*script.LOSS|幾個人會讀，遇到大亂就失傳|p|0|200|
script.SCHOOL|學校多普及才推得動改拼寫|p|50|900|
script.COMPOUND|第幾種工具以後造合字|種|1|6|借字改成加意符造新字
script.AMBIG|多少詞同形才補元音|p|10|600|只寫輔音的字
script.PRESS|新字磨掉筆畫的年數|y|20|900|
script.KEEP|兩個符號至少差幾格|格|1|12|
script.WORDS|記詞的字，日常要會幾個|個|300|6000|
'''
S['swap']='''
*turn.COURT|官府推的力道|p|0|1000|管這裡的國家用另一套字
*turn.TRADE|做買賣的力道|p|0|1000|往來全是用那套字的人
*turn.FAITH|經書的力道|p|0|1000|全縣都信那套經書
*turn.LEAGUE|聯盟的力道|p|0|1000|帳要大家都看得懂
*turn.BASE|不想換的慣性|p|0|900|
*turn.EASE|好學的那套多占便宜|p|0|1000|有紙有學校才算
*turn.HOLD|理由要撐幾代|g|1|10|
turn.GEN|一代幾年|y|20|40|
turn.MASS|國內讀書人多半用另一套|p|0|900|
turn.READ|會讀的人到多少，阻力到頂|p|50|900|
turn.BOOKS|舊書的阻力|p|0|900|
turn.AGE|舊書用滿幾年，阻力到頂|y|60|3000|
turn.TALKS|記詞的字幫各地話溝通|p|0|900|國內好幾種話互相聽不懂時，換掉就散了
turn.TYPE|有了電腦，字多也不怕|p|0|900|
turn.PAPER|學校多普及，好學才有用|p|10|800|
turn.SCHOOL|學校多普及，官府一代就能推|p|50|900|
turn.NEAR|力道到阻力幾成，開始並用|p|500|1500|
turn.CARRY|有人用就會帶人進來|p|0|900|
turn.DONE|用到多少算換完|p|550|980|
turn.GONE|掉到多少算沒推成|p|5|300|
turn.FOSSIL|只有書吏會寫，幾年後整個拼法變記號|y|30|1500|
turn.SCRIBE|會讀的人少於多少，算只有書吏|p|5|400|
turn.STYLE|改寫法的慣性|p|0|600|同一套字，各地寫法不同
turn.HEAD|盟主或都城的寫法多占便宜|p|0|800|
turn.RULER|官府寫法的力道|p|0|1000|
turn.DEAL|買賣對方寫法的力道|p|0|1000|
'''
S['ledger']='''
*ledger.LOADS|一年經手幾馱才需要|馱|||往來越多，記性越不夠用|刻痕計數/數字加貨物/加上徽記/寫出名字
*ledger.BREW|自己想出文字，先記帳幾代|g|0|40|要用徽記記帳滿這麼久
*ledger.TONGUE|多少貨來自別種話的人|p|0|900|名字才會畫不出來，只好照聲音寫
*ledger.TITHE|國家倉庫收多少|馱|0|40|每千人一年繳幾馱糧和布
*ledger.HOLD|每一步要撐幾代|g|1|10|
*led.LEARN|跟鄰居學寫字，平均等幾年|y|10|2000|寫法同一個源頭的
ledger.GEN|一代幾年|y|20|40|
ledger.GOODS|幾種貨，光有數目不夠|種|1|8|
ledger.GROUPS|和幾群人來往，要分清是誰的|群|1|15|
ledger.CROWD|和幾群人來往，徽記也分不清|群|2|40|
ledger.SHARE|多少往來和會寫字的地方有關，才學得到|p|0|600|
ledger.FADE|往來掉到幾成，記法就沒人用|p|0|900|
led.STEP|想到下一步，平均等幾年|y|0|1500|
led.COPY|學對方的記法，平均等幾年|y|0|1500|
led.FADE|不用了，平均拖幾年|y|0|1500|
led.NAMES|想到照聲音寫，平均等幾年|y|0|1500|
led.IDEA|看過別人寫，另造一套，平均等幾年|y|10|2500|
led.RULE|官府教寫簿冊，平均等幾年|y|0|1500|
led.FAITH|經書帶來文字，平均等幾年|y|0|2500|
'''
S['trade']='''
*flow.SCALE|全部的買賣乘幾倍|x|60|1500|
*flow.GAP|會做的東西差越多，越有得換|x|0|6000|
*flow.FAR|一趟走多遠還划算|公里|||越大，遠地的貨越多|走路的時候/有了牲口和車/有了鐵器/有了遠洋船/有了鐵路
*flow.SEA|走海路多便宜|p|80|1000|越小越便宜。100% 是和走陸路一樣貴
flow.ROAD|有大路，路程算幾成|p|300|1000|
flow.CART|有鐵器和好車，算幾成|p|200|1000|
flow.RAIL|有鐵路，算幾成|p|30|1000|
'''
S['econ']='''
*econ.LOADS|一年經手幾馱才走得到|馱|||買賣從粗淺到精細的八步|各過各的/以物易物/串成一圈/秤金屬/鑄錢/寫票據/紙鈔和銀行/數字錢
*econ.TAKEN|對方肯收，多重要|p|0|3000|決定什麼當錢
*econ.EDICT|官府規定，多重要|p|0|3000|
*econ.HABIT|各地偏愛的東西，差多少|p|0|3000|越大，各部落的錢越不同
*econ.MARGIN|新的錢要好多少才換|p|0|1500|
*eco.YIELD|一座礦一代挖幾兩|兩|||只能挖、當時還做不出來的金屬，都可能變成錢|金/銀/銅/錫/鐵/鋁
*econ.PULL|好路口長大多快|p|0|400|一代往應有的大小走幾成
*econ.MOST|好路口最多長幾倍|p|1000|9000|有鐵路以前
econ.GEN|一代幾年|y|20|40|
econ.HOLD|慢的改變要撐幾代|g|1|10|
econ.PARTNER|一年幾馱才算一個對象|馱|2|200|
econ.HOLDING|手上這種金屬多，多想用|p|0|2000|
econ.SMALL|多便宜就嫌重|百萬分之一天工|20000|5000000|一兩值不到半天工，買東西要扛一大包
econ.BIG|多貴就找不開|百萬分之一天工|10000000|2000000000|
econ.COIN|鑄成錢，太貴的門檻降成幾分之一|分之一|1|100|
econ.CLUMSY|不方便扣多少|p|0|600|
econ.BUDGET|一代最多花掉幾成家底|p|20|900|
econ.FAR|每一千公里，價錢加幾成|p|0|6000|
econ.LEAST|人再少也剩幾成|p|100|1000|
econ.RAIL|有鐵路以後最多幾倍|p|1000|20000|
eco.WEAR|一代磨掉、埋掉多少|p|0|900||金/銀/銅/錫/鐵/鋁
eco.SAME|用同一種錢，買賣多幾成|p|0|1000|
econ.GOODS|每樣東西適不適合當錢|分|0|250|放不放得住、好不好帶、好不好分、難不難弄到，各 0 到 250 分
econ.METALS|每種金屬適不適合當錢|分|0|250|後面的「幾天工」是一兩值多少，百萬分之一天
'''
S['league']='''
*econ.BIND|往來多密才結盟|p|40|900|占全部往來的幾成
*econ.GUARD|有強敵時，多密就肯結盟|p|20|900|
*econ.LOOSE|多淡就散|p|0|800|連續三代
*econ.BEAT|兵力幾倍才打得下來|p|1000|20000|300% 是三倍
*econ.ROOM|一個聯盟最多幾個部落|個|||管得動多少|走路的時候/有銅器和車船/有鐵器/有文字
*econ.FEUD|每一代談不攏的機會|p|||越大越容易散|底數/每多一個部落/話不是同一家
*econ.STANDARD|結盟幾年後定同一種錢和秤|y|0|900|
econ.KEEP|兵力剩幾倍以下，打下來的人就走|p|300|9000|
econ.RIVAL|老二追到老大幾成，就有兩個老大|p|400|1000|
econ.CROWDED|幾個部落以上才會因此拆開|個|2|20|
econ.ARMS|一個人抵幾個人打仗|p|500|20000||沒有金屬/有青銅/有鐵器/有火藥/有蒸汽機
eco.PACT|談成聯盟，平均等幾年|y|0|2000|
eco.TWO|兩個老大僵持，平均幾年拆夥|y|0|3000|
eco.TOLL|同盟免稅，買賣多幾成|p|0|1500|
'''
S['lore']='''
*lor.SLOW|講法變得多慢|x|100|5000|所有講法一起乘。越大越慢
*lore.CLEAR|口語變多少，事情才會變傳說|p|0|900|當年的話還聽得懂，就只會記不清
*lore.LIVE|幾代以內講法不會變|g|0|10|親眼看過的人，和聽他們說過的人
*lore.READ|寫下來的字，差多少就讀不懂|p|100|900|越大，書越能把事情留住
*lore.WEAR|名字差多少就聽不出原意|p|50|900|
*lor.FORGET|沒人在意以後，平均幾年忘掉|y|20|6000|
*lor.WRITE|多常寫成書|x|0|6000|
lore.GEN|一代幾年|y|20|40|
lore.HOLD|慢的原因要撐幾代|g|1|10|
lore.BIG|大事一次最多改幾樣|樣|1|7|
lore.REST|兩件大事至少隔幾代|g|0|12|
lor.DIG|有了電以後，平均幾年挖到遺址|y|5|900|
lor.MEAN|每一種走樣，平均等幾年|y|10|9000||記不清年代/忘了是誰/越說越大/大到嚇人/變成一個人做的/名字聽不出原意/聽成別的詞/搬到自己這裡/說是神做的/變成怪物/變成祖先/有人拜/變成開天闢地/和別的事併成一件/跟鄰縣學/照書改回來/廟帶來的講法
'''
S['faith']='''
*lore.MOVE|信仰一代最多移動多少|x|500|50000|
*lor.LAMP|蓮燈信仰多吸引人|分|-600|1200|沿著路一代一代傳的那一支
*lor.OATH|誓約信仰多吸引人|分|-600|1500|
*lor.OATHGO|誓約信仰傳多快|x|0|4000|
*lor.NONE|有了電以後，不信的人多想走|分|-600|2500|
*lor.SHROAD|廟沿著路分出去|分|0|200|
*lor.SHSEA|廟沿著海分出去|分|0|200|
*lore.TOWN|地名要撐幾代才改|g|1|30|
lor.OPEN|別人的信仰多容易收|分|-500|500|
lor.SHNEAR|廟分到隔壁|分|0|100|
lore.FAITH|新信仰到幾成，收編老故事|p|50|900|
lore.FIRM|兩次改地名至少隔幾代|g|0|40|
lor.NAME|想到改地名，等多久|x|0|6000|
lore.BIGNESS|地方越大，名字越難換|p|100|20000||村/鎮/城/都
lore.KIDS|照信仰給孩子取名|p|0|1000|
lore.KEEP|不信了，還照祖父母取名|p|0|1000|
'''
S['culture']='''
*lore.ALIKE|幾成像才算同一個文化|p|400|950|
*lore.BAND|幾個縣一起不同，才算另一個文化|縣|1|40|
*lore.FUSE|兩個文化多像就併成一個|p|500|1000|
*lore.WEIGHT|算像不像，各占多少|分|0|100|照加起來的總數算|信仰/傳說/話/圖案/文字
lore.STAY|已經是自己人，再多給多少餘地|p|0|300|
lore.TALES|幾則傳說以下，傳說的分量照減|則|1|12|
'''
S['image']='''
*image.HOLD|慢的原因要撐幾代|g|1|12|兩次改變之間也至少隔這麼久
*img.EDGE|圖案傳到鄰縣|p|0|1000|
*img.TOOL|換了工具就換畫法|p|0|1000|
*img.PUN|因為諧音改圖|p|0|1000|像蝙蝠和福
*img.TALE|照傳說改圖|p|0|1000|
*img.COPY|抄走樣|p|0|400|沒有像樣作坊的地方
image.GEN|一代幾年|y|20|40|
image.TEXT|書上寫明的，再多撐幾代|g|0|15|
image.PRESS|書還在印，再多撐幾代|g|0|15|
image.BIG|大事一次最多改幾樣|樣|1|7|
image.REST|兩件大事至少隔幾代|g|0|12|
image.LOAN|讀音多像才算諧音|p|100|600|
img.BOOK|都城把圖寫進書裡|p|0|1000|
img.MYTH|照神話改|p|0|1000|
img.LOCAL|換成本地看得到的東西|p|0|1000|
img.FAITH|信仰來了就換圖|p|0|1000|
img.NEW|本來沒有的圖，跟鄰縣學|p|0|600|
'''
S['mark']='''
*mrk.SIZE|平均幾縣一個部落|x|1500|12000|最早的部落多大。帳和買賣也照這個算
*mark.BAND|超過幾縣就容易分家|縣|3|30|
*mark.HOLD|慢的理由要撐幾代|g|1|10|
*mark.REACH|隔幾縣以內不能用一樣的圖|縣|1|5||沒有金屬/有青銅/有鐵器
*mrk.JOIN|鄰居合成一個部落，平均等幾年|y|50|9000|有青銅以前
*mark.WEAR|徽記用幾年會變簡單|y|100|6000||省掉細節/只剩線條
mark.GEN|一代幾年|y|20|40|
mark.MOST|一個記號最多幾張圖|張|1|3|
mark.EVEN|差多少以內，兩個記號並排|p|100|1000|
mrk.JOINB|有青銅以後，平均等幾年|y|20|6000|
mrk.CLASH|和鄰居撞圖，平均拖幾年才加圖|y|0|6000|
mrk.RECORD|有了文字，平均幾年補滿名字|y|0|2000|
mrk.ODD|說不同的話，平均幾年分家|y|0|3000|
mrk.FAT|太大了，平均幾年分家|y|0|3000|
'''
S['verse']='''
*verse.CLEAR|音差多少以內，一聽就懂|p|50|600|
*verse.BLUR|音差到多少還猜得出來|p|100|800|
*verse.WORDS|一半的地方換掉這個詞，要幾年|y|100|40000|常用的詞換得慢|代詞和數目/天天說的/不常說的/學聲音的/書上的雅詞
*ver.SPREAD|新詞傳多遠|x|200|2500|
*verse.BRUSH|話不同、字同一套，讀懂幾成|p|0|1000|記意思的字才有
verse.HALF|猜得出來算懂幾成|p|0|1000|
verse.PACE|上面的年數，照哪一種變化速度|p|500|5000|
verse.WHOLE|剩幾成算完整|p|600|1000|押韻、平仄這些講究
verse.TORN|剩幾成算殘缺|p|50|590|
verse.KEPT|嘴上不說以後，字還認得幾年|y|50|12000||代詞和數目/天天說的/不常說的/學聲音的/書上的雅詞
verse.LEARN|換了字，會讀舊字的人幾年少一半|y|5|300|
verse.ALLOW|平仄可以錯幾成|p|0|500|
'''
S['haz']='''
disaster.GEN|一代幾年|y|20|40|
disaster.HEAL|人補回來，沒什麼往來的地方|y|15|500|幾年補回六成
disaster.HEAL_HUB|人補回來，四通八達的地方|y|10|400|
disaster.MOUTH|兩個人一年吃幾馱糧|馱|2|12|
disaster.RUSH|救急時運糧的力氣|p|0|1000|
disaster.STARVE|缺一整年糧，死多少|p|0|400|
disaster.LEAN|再缺一年，再多死多少|p|0|600|
disaster.EDGE|缺多少以內撐得過去|p|0|900|
disaster.WORST|一場災最多餓死多少|p|20|700|
disaster.FLEE|缺一整年糧，走掉多少|p|0|600|
disaster.BACK|逃走的人回來幾成|p|0|1000|
disaster.ROOM|收容的地方最多接下多少|p|0|300|
disaster.IMMUNE|剛得過，擋掉幾成|p|0|1000|
disaster.FADE|免疫幾年少一半|y|5|400|
disaster.WARM|每暖一度，大雨多幾成|p|0|300|
disaster.COLD|冷的年代，旱蝗疫多幾成|p|1000|4000|100% 是不變
disaster.PLOUGH|上游開墾滿了，決堤多幾倍|p|0|15000|
disaster.REBUILD|有電以後幾年換成鋼骨水泥|y|5|300|
disaster.KEEP|死多少才記成大災|十萬分之|100|5000|
disaster.MEND|斷掉的買賣恢復，沒什麼往來的地方|y|4|200|
disaster.MEND_HUB|斷掉的買賣恢復，四通八達的地方|y|2|100|
disaster.NEED|國家一年花掉多少稅|p|400|1300|
disaster.POT|國庫最多存幾年|p|0|10000|
disaster.DEBT|最多欠幾年|p|100|8000|
disaster.GRAIN|一個人的糧，等於幾年的稅|年|1|20|
disaster.REACH|官府一年補多少糧|p|0|900|
disaster.NEGLECT|民心散了，決堤多幾成|p|0|6000|
disaster.TRUST|剛立國的民心|p|300|1000|
disaster.AGE|立國每千年掉多少民心|p|0|4000|
disaster.SPARK|沒事也改朝換代的機會|百萬分之|0|40000|
disaster.RUST|立國每多一年，再多多少機會|百萬分之|0|600|
disaster.ANGER|民心缺口換成改朝換代|分|0|1500|
'''
S['tech']='''
tech_.GEN|一代幾年|y|20|40|
tech_.PUPIL|一個師傅一代帶出幾個|個|0|8|
tech_.SAFE|有書的時候，運氣影響剩幾成|成|0|10|
tech_.STUDY|照書做出來的機會|千年幾次|0|600|
tech_.HALF|抄本幾年剩一半|y|20|1500|
tech_.BLIND|沒有那種想法，機會剩多少|p|0|1000|
tech_.HEARD|聽說別人會，快幾倍|倍|1|20|
tech_.BASE|最容易的一格要多少工夫|分|10000|400000|越大，全部都慢。每難一級乘 2.4 倍
tech_.CRAFT|幾個人是會動腦筋的工匠|千人裡幾個|1|15|
tech_.SLACK|斷料以後，存貨撐幾年|y|0|200|
tech_.IDLE|用不上的手藝，還有多少人學|p|0|1000|
tech_.ODD|換想法要多少解釋不了的事|分|0|40000|
tech_.RIPE|做幾年熟到一半|y|1|600||看書就會的/要一點手藝的/要學徒的/非師傅帶不可的
tech_.START|一開始有多熟|p|0|1000||停過又做/自己想出來/跟鄰縣學/照書做/逃難的人帶來/本來就會/從帳目長出來
tech_.ABLE|底子熟到多少，才撐得起下一樣|p|50|990|
tech_.EYES|讀書人多，怪事看得多|人|10|1000|
tech_.BURN|受災最重的地方，書毀掉幾成|p|0|1000||地震/海嘯/山崩/火山/火山冬天/颱風/洪水/乾旱/蝗災/瘟疫/大火/太陽風暴/戰亂
tech_.TOLL|師傅死得比一般人多幾成|p|0|5000||地震/戰亂/大火
tech_.LIT|多少人讀得懂書|p|0|1000||什麼都沒有/有文字/有官學/有紙/有印書/有活字/有報紙/有工廠/人人上學/有電力網/有全球資訊網
tech_.COPY|一千個識字的人有幾本書|本|0|2000||什麼都沒有/有文字/有紙/有印書/有活字/有學刊/有工廠/有全球資訊網
tech_.WROTE|寫得下來幾成|p|0|1000||看書就會的/要一點手藝的/要學徒的/非師傅帶不可的
tech_.READ|光看書學得會幾成|p|0|1000||看書就會的/要一點手藝的/要學徒的/非師傅帶不可的
tech_.GO|一千年從鄰縣學會幾次|次|0|2000||最難傳/難傳/普通/容易/很容易/最容易傳
'''
PART=dict(keep='放不放得住',carry='好不好帶',split='好不好分',rare='難不難弄到',day='值幾天工',cost='幾天工')
# 幾組要一起遞增的數字：檢查的時候，前面的不能比後面大
RISE=['econ.LOADS','ledger.LOADS','econ.ROOM','flow.FAR','cul.RCH','mark.REACH','mark.WEAR','lore.BIGNESS','tech_.RIPE']
LESS=[('verse.CLEAR','verse.BLUR'),('verse.TORN','verse.WHOLE'),('turn.GONE','turn.DONE'),('tongue.GONE','tongue.FOUND'),('econ.LOOSE','econ.BIND'),('econ.SMALL','econ.BIG'),('script.LOW','script.TOP')]
def build():
    L={k:(v,t) for k,v,t in LV.leaves()};L.update({k:(a,'') for k,(a,_) in DL.GEN.items()});O=[];used=set()
    def rng(u,d,lo,hi):
        if lo!='':return int(lo),int(hi)
        return max(1,d//5) if d>0 else 0,max(d*5,10)
    for g,_,_ in DL.GROUPS:
        for r in S[g].strip().split('\n'):
            k,n,u,lo,hi,t,*w=r.split('|');star=k[0]=='*';k=k.lstrip('*');ks=[x for x in L if x==k or x.startswith(k+'.')];assert ks,k
            W=w[0].split('/') if w else None
            if W:assert len(W)==len(ks),(k,len(W),len(ks))
            for i,x in enumerate(ks):
                d,note=L[x];used.add(x);tail=x[len(k)+1:].split('.') if x!=k else [];uu,a,b=u,lo,hi
                nm=n if not tail else f'{n}：'+(W[i] if W else tail[0]+PART.get(tail[1],tail[1])+(f'（第 {int(tail[2])+1} 個時代）' if len(tail)>2 else ''))
                if len(tail)>1 and tail[1] in('day','cost'):uu,a,b='百萬分之一天工','',''
                a,b=rng(uu,d,a,b);a,b=min(a,d),max(b,d)
                O.append([x,g,nm,d,a,b,uu,t or (note if not tail else ''),int(star)])
    for p,M in(('haz',G.DIALS),('tech',T.DIALS)):
        for k,(n,d,lo,hi,u,t) in M.items():O.append([p+'.'+k,p,n,d,lo,hi,{'千分比':'x','年':'y'}.get(u,u),t,1])
    left=[k for k in L if k not in used];assert not left,left
    dup=[k for k in {o[0] for o in O} if sum(o[0]==k for o in O)>1];assert not dup,dup
    return O
def spec():
    """{代號: (預設, 低, 高)}，連每一格科技的難度"""
    o={r[0]:(r[3],r[4],r[5]) for r in build()}
    o.update({'node.'+k:(int(v['hard']*10),0,90) for k,v in T.NODES.items() if k not in T.GIVEN})
    return o
if __name__=='__main__':
    O=build();P=sys.argv[1] if len(sys.argv)>1 else D+'/dials.json'
    json.dump(dict(format=DL.FORMAT,groups=[list(g) for g in DL.GROUPS],dials=O,rise=RISE,less=LESS),open(P,'w'),ensure_ascii=False,separators=(',',':'))
    print(len(O),'個數字，常用的',sum(o[8] for o in O),'；科技另有',len(T.KEYS)-len(T.GIVEN),'格的難度');print({g[1]:[sum(o[1]==g[0] for o in O),sum(o[1]==g[0] and o[8] for o in O)] for g in DL.GROUPS})
