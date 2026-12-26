/* 科技機制：和 tech_rules_candidate.py、tech_engine_candidate.py 逐步相同。每一縣、每一樣東西，各有幾個人會、有幾本書 */
((root) => {
  const LANES = ["想法", "田與水", "窯與金屬", "房屋與城", "衣與器", "書與算", "車與船", "動力與機器", "藥與身體", "火與化學", "光與電", "算機與網", "天與地", "城與防", "兵與陣"],
    STUFF = {"cu": ["銅", 2400], "sn": ["錫", 900], "fe": ["鐵", 1000], "coal": ["煤", 80000], "salt": ["硝石", 2500], "sulf": ["硫磺", 1500], "kao": ["瓷土", 6000], "ash": ["火山灰", 12000], "oil": ["石油", 90000], "u": ["鈾", 300], "rare": ["稀土", 3000], "li": ["鋰", 5000], "au": ["金", 200], "pb": ["銀鉛礦", 500], "zn": ["鋅礦", 900], "co": ["鈷", 200], "ni": ["鎳", 4000], "al": ["鋁土", 12000], "ti": ["鈦砂", 3000], "rub": ["橡膠", 4000], "cot": ["棉花", 5000]},
    TREE = ["\nmyth|神話解釋|-9000||||0|0|2|2000|0|0|||樂1|打雷是神在發怒。什麼都有解釋，所以不用再問\ntally|記下來再比|-1200|write|||2|0|2|100|0|0|||書1|把發生過的事寫下來，過幾年翻出來對\ngrammar|把話拆成規則|-400|tally|||0.5|0|2|30|0|0|reason3|trade2 cal1|書1|一句話拆成詞，詞拆成音，幾千條規則就說完一種話\nmeasure|量一量、算一算|-600|tally|||4|0|2|100|0|0|cal5 canal5 brick3||工1|不說很大，說幾尺幾寸\nreason|講道理，不只靠神|-500|tally|||1.5|0|2|70|0|0||chaos12 trade2 cal2|書1|各地的神說法不同，世道又亂，開始有人問為什麼\natom|萬物由小粒組成|-430|reason|||0|0|2|20|0|0|gold3|saltb2 brew1 dye1|書1|鹽化在水裡看不見了，嘗起來還在\nsphere|大地是圓的|-330|measure cal||reason|2.5|0|2|30|0|0|sail3 stars5|sail2 cal2|運1|船走遠了，先看不見的是船身，最後才是帆\nclass|分門別類|-330|reason|||0|0|2|50|0|0|herb5|trade2 graft1|書1|先看哪裡一樣、哪裡不一樣，再給名字\nproof|推理和證明|-300|reason measure|||0|0|2|40|0|0||trade3 cal2 canal2|書2|一步推一步，推錯了誰都看得出來\nanat|自己打開來看|1543|surg herb proof|||2|1|2|30|0|0|movable5 test10|herb1 surg2|藥2|古書說肝有五片。剖開一看，不是\nsun|地球繞著太陽轉|1543|sphere algebra trig|||3|0|3|25|0|0|movable5 scope15|cal2 armil3|書1|把太陽擺到中間，幾十個圈圈就不用畫了\ntest|動手試給你看|1600|proof|||2|0|3|60|0|0|lens5 print10 movable5|compass1 powder1 clock2 lens2 porcelain1 gun2 ship1 algebra1|書3|古書怎麼寫不算數，做一次看看\ninertia|沒有擋住就一直動|1638|test|||0|0|3|40|0|0|clock3 scope3|gun4 ship2 scope2 clock1|工1|砲彈離開砲口以後，沒有東西在後面推它\nlaws|同一條理管天也管地|1687|inertia sun coord|||1|0|3|40|0|0|calc15 scope10 movable5|cal1 scope6 gun3 clock3 ship2 pump1|書3|幾千年來都說天上地下是兩回事。蘋果和月亮其實照同一條算式往下掉\nmarket|價錢自己會找平衡|1776|reason dbook test|||1.5|0|3|60|0|0|news5|trade4 news1 jenny2|運1|沒有人下命令，麵包店早上還是開門\ndeep|大地老得數不清|1788|test class|||2.5|0|3|30|0|0|newco5|coke2 newco3 canal1|書1|一層石頭壓一層石頭，每一層都要好多年\nelement|東西由元素組成|1789|test|||4|0|3|60|0|0|pump10 atom3 scope2|coke2 pump5 powder1 porcelain1 acid4 newco2|書2|燒掉的東西沒有消失，稱一稱就知道\nchance|把運氣算出來|1812|algebra|||5|0|3|50|0|0|calc10 print5|ship1 print1 inoc2 canal1 dbook2|書2|一個人的事說不準，一萬個人的事說得準\ncell|活的東西由小間組成|1839|scope class||test|2.5|0|3|40|0|0|anat5|scope2 germ1|藥2|草和人放大了看，都是一間一間的\nenergy|力不會憑空多出來|1847|laws|||1|0|4|60|0|0|element5|steam5 battery3 mill3 gun1|工3|熱、動、電可以互相換，總數不變\nevolve|生物會慢慢變|1859|deep class|||2.5|0|3|40|0|0|breed10 scope3 print3|ship2 coke1 rail3 breed3|藥1|石頭裡的骨頭和現在的動物不一樣，又有點像\nfield|看不見的力鋪滿四周|1865|laws|||3|0|4|50|0|0|energy5 calc5|battery2 emag5 telegraph4 compass1|工2|磁鐵沒有碰到針，針怎麼會動\nheredity|遺傳有定數|1866|chance breed|||0.5|0|3|40|0|0|cell10 evolve5|breed5|糧1 藥1|三株高一株矮，種幾百盆，每次都是這樣\nrelat|時間不是到處一樣快|1905|field|||0.5|0|4|15|0|0|calc5|telegraph3 longit2 electric2 radio2|書1|兩個走得不一樣快的人，錶會對不起來\nquantum|小東西照另一套規矩|1925|field energy period|||1.5|0|4|60|0|0|chance5 radio5 relat3|bulb5 radio4 xray5 bessemer1|工3|燈絲發的光，照舊算式算出來是錯的\ncompute|能寫成步驟的都能算|1937|chance proof|||2.5|0|4|80|0|0|electric5 telegraph5 analy5|telegraph3 electric3 punch5|書3|想事情也可以拆成一步一步，交給機器\ninfo|消息可以秤重|1948|chance telegraph|||0|0|4|50|0|0|compute10|telegraph4 phone4 radio4|書2|一句話有多少東西，和它說什麼沒有關係\nplate|大陸會漂|1967|deep|||2|0|4|30|0|0|map5 radar5|seism6 steams1 newcrop1|防1|把地圖剪下來，兩邊的海岸拼得上\nsystem|把整套東西放在一起看|1972|compute info|||0|0|5|120|0|0|computer10 space5 wsat5|computer5 pest4 space5 nuclear2|防2|一個地方省下來的，會從別的地方冒出來\ncowork|和機器一起想|2035|system|||4|0|5|300|0|0|llm20 web5|ai5 llm8|書3|示範的未來：人提問題，機器試一億次，再一起看哪裡怪\n", "\nfarm|農耕|-7000||||0|1|1|0|0|0|||糧3|種下去，等它長\nditch|小渠引水|-3200|farm|||3|1|2|500|0|5|||糧2|天不下雨，從河裡挖一條溝過來\nplough|牛拉的犁|-2500|farm|||4.5|1|2|600|0|0|copper3||糧2|一頭牛抵五個人\ngraft|嫁接|-500|farm|||6.5|2|2|60|0|20|iron5||糧1|酸的樹，接上甜的枝\nfallow|輪著種，地才不會累|-350|farm|||6.5|0|2|300|0|0|tally5 plough5||糧2|今年種豆，明年再種麥\nironpl|鐵犁頭|-450|iron+ plough|fe||3|1|2|500|0|5|castiron5||糧2|硬土也翻得動\ncanal|大型水利|-500|iron+ ditch|||3.5|1|2|90|40|40|measure10 castiron3||糧3 防1|堤、渠、水庫，要管得動很多人\nseedd|一次播三行的耬車|-90|ironpl+ wheel|||2.5|1|2|200|20|10|measure3||糧1|省種子，苗也站得整齊\nwheelw|水車|30|canal+|||3.5|2|2|90|30|10|measure5 gear5||工2|讓河水替人出力\nwmill|水磨|100|wheelw+|||0|1|2|150|30|10|gear5||糧1 工1|晚上睡覺，磨還在轉\nchain|腳踏的翻車|180|lever ditch|||4.5|1|2|200|10|8|gear5||糧2|一節一節的木板把水刮上來\ncurvep|曲轅犁|800|ironpl+|||5.5|1|2|400|20|5|||糧2|轅彎了，牛轉得過來\nchampa|早熟稻|1012|canal ship/bulkh|||3.5|0|2|500|60|0|fallow3 print3||糧3|六十天就收，一年種兩次\nnewcrop|外洋來的玉米和番薯|1570|ship chart|||3|0|3|900|0|0|graft2||糧3|山坡和沙地也長得出東西\nbreed|挑著配種|1760|class graft||test|4|1|3|120|0|10|dbook3 measure2||糧2|留下最好的那頭，十代以後大一倍\ntract|拖拉機|1892|engine+ ironpl|oil||0|1|4|500|900|15|mill3||糧3|一個人耕一百個人的地\nfert|合成肥料|1909|chem+ electric|||0|1|4|80|900|6|energy5 period5||糧3|從空氣裡抓養分，養活多一倍的人\npest|農藥|1939|chem+||element|2|0|4|150|900|3|||糧2|蟲子少了，後來發現鳥也少了\ndrip|滴灌|1959|plastic|||2.5|0|4|200|700|8|||糧2|一滴一滴，直接給根\ngreen|矮稈高產的稻麥|1965|heredity fert+|||1|0|4|300|700|5|||糧3|稈子矮，穗再重也不倒\ngmo|改過基因的作物|1994|gene green|||0|0|5|200|1500|5|||糧2|作物自己會防蟲\nvfarm|樓裡種菜|2012|led+ drip|||1.5|0|5|60|1800|5|ai3||糧1|不看天，一層一層往上種\n", "\npot|製陶|-9000||||0|1|1|900|0|0|||糧1|火夠熱，泥會變硬\nwheelp|陶輪|-2900|pot|||4.5|2|2|400|0|0|||工1|轉起來，手不用動\ncopper|煉銅|-3000|pot|cu||3.5|2|2|400|0|0|||工2|綠色的石頭丟進窯裡，流出紅色的水\ngold|淘金和打金|-2800|pot|au||4|3|1|40|0|0|||樂1|不會生鏽，所以大家都想要\nbronze|青銅|-2850|copper|cu sn||3.5|2|2|350|0|0|||工2 兵1|銅加一點錫，硬很多\nlostw|失蠟鑄造|-2500|bronze|cu||3|3|1|30|0|0|||樂1|先用蠟做一個，再讓銅把蠟趕走\nkiln|封得住火的高溫窯|-1600|pot wheelp|||5|2|2|200|0|0|bronze5||工2|火往下倒著走，再熱兩百度\niron|鐵器|-1100|bronze/kiln|fe||5|1|1|900|0|0|||工3 兵2 糧2|鐵到處都有，難在火要更熱\ncupel|灰吹煉銀|-900|copper|pb||4.5|3|1|30|20|0|||運1|鉛給灰吸走，剩下一粒銀\ncarbur|把鐵打成鋼|-550|iron+|fe||2|3|1|120|0|0|||工1 兵2|放在炭裡燒一夜，折起來再打\ncastiron|生鐵高爐|-500|iron+|fe||3|2|2|120|60|5|kiln5 bronze3||工3|鐵水倒進模子，一次做一百把\nsteel|坩堝好鋼|-300|carbur|fe||0|3|1|14|60|0|castiron3||兵2|只有幾家會，火候說不清楚\nfry|炒鋼|-100|castiron+ carbur|fe||1.5|2|2|80|60|5|||工2|鐵水攤開來炒，炒到剛好\nbellows|水力鼓風|31|wheelw+ castiron|||0|2|2|60|60|8|gear5||工2|河水推風箱，爐子一天一夜不停\ncofus|生鐵裹著熟鐵的灌鋼|550|fry|fe||3.5|2|2|60|80|0|||工1 兵1|硬的化開，滲進軟的裡面\nporcelain|瓷器|600|kiln castiron|kao||3|3|1|60|80|0|||樂1 運1|一千三百度，差一點就裂\ncoke|燒煤煉鐵|1050|castiron+|coal fe||5.5|1|2|80|150|6|bellows5||工3|樹砍完了，改燒石頭\nzinc|煉鋅|1150|cupel distil|zn||2|3|1|20|80|0|||工1|還沒流出來就變成煙，要用罐子接住\ncobalt|青花|1325|porcelain+|co kao||1.5|3|1|40|100|0|||樂1|一種灰色的土，燒過變成藍色\npuddle|攪煉熟鐵|1784|coke+|coal fe||1|2|3|150|400|6|||工3|用長棍攪鐵水，攪到變黏\nbessemer|大量煉鋼|1856|steam coke+|coal fe|test|5.5|1|4|120|900|8|element10 puddle5||工3 房2|往鐵水裡吹氣，半小時一爐鋼\nopenh|要多硬有多硬的平爐鋼|1865|bessemer+|coal fe||0|1|4|120|900|10|element5||工2|慢一點，但每一爐都一樣\nalum|電解鋁|1886|dynamo+|al|element|2|0|4|60|1000|8|period3||運2|本來比金子貴，十年後拿來做鍋子\nstain|不鏽鋼|1913|openh+|ni fe|element|1|0|4|100|1200|10|||藥1 工1|加一點鎳和鉻，刀子不用擦了\ntitan|煉鈦|1940|alum|ti|element|1|1|4|30|1800|10|||運1|和鋼一樣硬，輕一半\ncompos|碳纖維|1963|plastic openh|oil||1|1|4|40|1800|8|||運1|線比頭髮細，比鋼還韌\nprint3d|一層一層印出來|1984|micro+ plastic|||0.5|0|5|120|1500|5|laser5||工1|圖傳過去，東西在那邊長出來\n", "\ntenon|榫卯木屋|-5000||||0|2|1|700|0|0|||房1|不用一根釘子，木頭咬住木頭\nrammed|夯土牆|-2800|farm|||4.5|1|2|600|0|0|||房1 防1|一層土打一層，城牆就是這樣來的\ncity|排好的街和水溝|-2600|rammed pot|||0|1|1|60|40|20|ditch3||房2 藥1|每家門口都有一條蓋起來的溝\ntile|屋瓦|-1000|kiln|||3|1|2|300|20|0|||房1 防1|下雨不漏，火也燒不過去\nbrick|磚瓦房|-300|iron tile|||3.5|1|2|400|40|0|castiron2||房2 防2|印度河邊更早就會燒磚；這裡指一般人家也蓋得起\narch|拱和穹頂|-150|brick measure|||0|2|2|80|60|0|||房1 運1|石頭互相擠著，越壓越緊\nash|火山灰水泥|-150|brick|ash||0|2|1|14|80|0|arch3||房2|羅馬人用它蓋港口，這張圖上要靠火山才有\npagoda|高塔|515|tenon iron measure|||5.5|3|1|20|100|0|||樂1|一百多公尺全是木頭，幾萬個榫頭\narchb|空著肚子的石拱橋|605|arch cofus/steel|||2|2|1|15|100|0|||運2|水大的時候，讓它從橋身中間過去\nyingz|蓋房子的標準書|1103|print pagoda|||2.5|0|2|40|150|0|dbook3||房1|一根柱子多粗、要幾個工，全國一樣\nironb|鐵橋和鐵骨架|1779|coke+|fe coal||5|1|3|60|400|40|puddle5||運2 房1|橋可以整座用鐵做\ncemen|水泥|1824|coke+||test|3.5|0|3|200|400|10|ash5 element3||房2|石灰和土一起燒，磨成粉，加水就變石頭\nlift|不會掉下去的電梯|1853|steam/electric|||3.5|0|3|40|700|15|||房1|繩子斷了，兩邊的齒會咬住\nsewer|自來水和下水道|1859|cemen/ash puddle|||3|0|3|100|600|40|germ10 plague5 newco3||藥3 房1|喝的水和髒的水，分兩條管子走\nsky|摩天樓|1885|openh+ lift+|fe||0.5|0|4|60|1200|60|laws3||房2|牆不扛重量了，鋼架子扛\nconcrete|鋼骨混凝土|1892|bessemer+ cemen|fe coal||1|0|4|250|1000|60|element5 laws5||房3 防2|石頭抗壓，鋼抗拉，合起來蓋三十層\nac|冷氣|1902|fridge+ electric+|||0.5|0|4|150|1200|12|||房1 藥1|熱的地方也能蓋大城\nquakeb|耐震的房子|1924|concrete+ seism|||0.5|0|4|80|1200|40|laws5 quake10||防3|讓它搖，但不要倒\neco|生態城|2065|solar+ batt+ web+ concrete||system|4|1|3|300|1900|20|ai5 vfarm5||房2 防2|示範的未來：一座城自己養自己\n", "\nweave|織布|-6000||||0|1|1|1200|0|0|||樂1|一根上一根下\nbrew|釀酒和發酵|-7000||||0|1|1|600|0|0|||糧1 樂1|放著，它自己會變\nsilk|養蠶抽絲|-2700|weave|||4|2|1|300|0|0|||運1 樂1|一個繭是一根一公里長的線\ncotton|棉布|-2500|weave|cot||2.5|1|2|400|0|0|||樂1|種在田裡的羊毛\ndye|染色|-2300|weave|||5|2|2|150|0|0|cotton3||樂1|藍的從草裡來，紅的從蟲子來\nlacq|漆器|-1300|tenon|||4.5|3|1|60|0|0|bronze3||樂1|割樹取漆，塗三十層\nglass|玻璃|-1100|kiln/bronze|||5|3|1|30|0|0|copper3||樂1|沙子燒化了，像冰一樣\njacq|提花機|-100|silk+ measure|||4|3|1|25|60|0|gear3||樂1|把圖案先編成線，再讓線去拉線\nblow|吹玻璃|50|glass+|||4.5|3|1|25|30|0|||樂1|吹一口氣，就是一個瓶子\nspinw|紡車|200|weave wheel|||6|1|2|500|0|0|gear5||工1|手搖一圈，線轉幾十圈\nwspin|水力大紡車|1313|spinw wheelw+|||3.5|2|2|30|150|8|gear5||工2|三十二個錠子一起轉\ncan|罐頭|1810|glass|sn|test|4.5|0|3|80|400|3|acid2||糧1 兵1|裡面的東西為什麼不壞，五十年後才知道\nstock|織襪機|1589|spinw gear|||5.5|2|2|30|200|8|spring5||工1|兩千個零件，比手快六倍\njenny|多錠紡紗機|1764|spinw|||6|1|3|300|200|5|market5 stock5 dbook3||工2|本來一個人紡一根線，現在紡八根\nrubber|硫化橡膠|1839|chem|rub sulf||1.5|1|3|50|600|3|||運2|夏天不黏，冬天不裂\nsew|縫紉機|1846|interch|||0.5|0|4|300|600|15|||工1|針眼開在針尖上\naniline|合成染料|1856|chem+ dye|coal|element|1|0|4|50|700|5|||樂1|本來想做藥，做出了紫色\nplastic|塑膠|1907|chem+|coal|element|4|0|4|150|1000|8|rubber5 period3||工2|第一種世界上本來沒有的東西\nnylon|人造纖維|1935|plastic+|oil||1|0|4|100|1200|5|||樂1 兵1|煤、水和空氣做的絲\n", "\nwrite|文字|-1300||||0|1|1|1200|0|0|||書3|從記帳來。第一次出現的年份由帳目那一套決定\ncal|曆法|-1250|write|||0|0|2|120|0|0|tally10||糧1 書1|什麼時候下種、什麼時候日蝕\nabac|籌算|-400|write|||3.5|0|2|200|0|0|tally3||書1 運1|擺幾根小棍子，加減乘除都在桌上\nschool|官學|-124|reason|||4.5|0|2|150|40|0|class3||書2|官府出錢，教人讀同一批書\nlibr|藏書和校書|-26|write reason|||4.5|0|1|40|60|0|paper5 school5||書2|同一部書收十種抄本，一個字一個字對\npaper|造紙|105|write|||5.5|1|2|80|60|0|canal3 silk3 libr3||書3|破布和樹皮，比竹簡輕，比絲便宜\nmap|照比例畫的地圖|267|measure paper/silk|||0.5|1|2|30|60|0|canal3||運1 兵1|一寸代表一百里，畫錯了走一趟就知道\ntrig|三角和正弦|499|proof sphere|||3.5|0|2|25|0|0|stars5 abac2||書1|量一個角，就知道多遠多高\nzero|十個數字和零|550|cal abac||measure|6|0|2|200|0|0|proof3||書2|沒有也算一個數，算盤可以搬到紙上\nexam|考試選人|605|school paper|||4|0|1|60|200|0|||書2|不看你爸爸是誰，看你寫的文章\nprint|雕版印書|700|paper|||5.5|1|2|60|120|0|exam5 reason2||書3|刻一次，印一千本\nalgebra|用字母算|820|zero||proof|3.5|0|2|60|0|0|trig3||書2|不知道的數先叫它某，再慢慢解\nmovable|活字印刷|1040|print|||2|1|2|60|200|0|bronze2 castiron2||書2|字可以拆下來再用\ndbook|兩邊都記的帳|1494|zero paper|||5.5|0|3|150|60|0|movable3 algebra3||運2 書1|每一筆記兩次，對不起來就是有人記錯\nnews|報紙|1605|movable+|||5|0|3|40|300|0|dbook3||書2|昨天的事，今天全城都知道\nlogar|對數|1614|algebra trig|||3.5|0|3|25|0|0|sun5||書1|把乘法變成加法，星象家多活一倍\ncoord|用算式畫圖|1637|algebra proof|||7|0|3|40|0|0|movable3 map3||書2|一條曲線就是一條算式\njournal|學會和學刊|1665|movable+ test|||2|0|3|40|200|0|news5||書3|想到什麼先寫下來寄出去，免得兩個人各想一次\ncalc|微積分|1684|coord inertia|||3.5|0|3|40|0|0|journal5 logar3||書2 工1|切成無限小，再加回來\nency|百科全書|1751|journal class|||2|0|3|30|300|0|||書2|把師傅的祕密畫成圖，印給所有人看\ntype|打字機|1868|interch|||0.5|0|4|200|700|10|||書1|字跡不好看也沒關係了\npubsch|人人都上學|1872|news|||5.5|0|4|600|300|0|mill5 rail5||書3|本來一百個人裡只有五個讀過書\npunch|打孔卡|1890|telegraph interch|||0.5|0|4|60|900|8|jacq5||書2|數六千萬個人，本來要八年，後來一年\n", "\ncanoe|獨木舟|-6000||||0|1|1|400|0|0|||運1|挖空一根木頭\nwheel|車輪|-2600|copper|||4|1|2|300|0|0|plough3 wheelp3||運2|有路才有用\nsail|帆船|-2500|canoe weave|||3.5|1|2|500|0|0|||運2|風替人划槳\nhorse|馬拉的戰車|-1700|wheel bronze|||3.5|2|2|80|0|0|||兵2|兩匹馬，一個人駕，一個人射\noutr|看星星過大洋|-1400|sail|||5|2|2|60|0|0|||運1|兩條船綁在一起，不怕翻\nride|騎馬打仗|-850|horse|||3|2|2|300|0|0|iron2||兵3 運1|人直接坐上去，不用車了\nroad|大路和驛站|-450|horse iron|||4|0|2|90|40|30|measure5||運3 書1|每三十里換一匹馬，消息跑得比軍隊快\ncollar|馬的胸帶和肩套|-150|horse|||5|1|2|200|0|0|||運2 糧1|繩子不勒脖子，馬多拉三倍\nrudder|船尾舵|50|sail|||5.5|1|2|80|0|0|iron3||運2|一個人就能轉一整條大船\nwbar|獨輪車|100|wheel|||5.5|0|2|600|0|0|road3||運2|走得過田埂，一個人推三百斤\nchariot|指南車|235|gear wheel||measure|4|3|0|3|200|0|castiron3||樂1|不靠磁石，全靠齒輪。歷史上忘了又重做好幾次\nstir|馬鐙|302|ride iron/bronze|||5|0|2|200|0|0|||兵2|腳有地方踩，整個人的力氣都用得上\nbulkh|隔成一間一間的船艙|410|sail iron|||4.5|1|2|60|20|10|rudder5||運2 防1|一間進水，船不會沉\nlock|船閘|984|canal+|||4|1|2|20|100|30|castiron3||運2|把水關起來，船自己就升上去\nship|遠洋帆船|1000|sail+ iron rudder|||4|1|3|200|60|15|compass10 bulkh5 cal3||運3|看不到岸也敢走\ncompass|羅盤|1088|carbur|||5.5|1|2|60|60|0|cal3 class3 tally2||運2|磁石先拿來看風水，後來才拿去航海\nchart|海圖|1300|compass map|||4|0|3|25|60|0|ship10 trig3||運2|幾度走幾天，畫在一張羊皮上\nlongit|船上走得準的鐘|1761|spring sphere||test|3.5|3|2|6|300|0|laws5 ship3||運2|知道現在幾點，就知道自己在哪裡\nballoon|熱氣球|1783|paper/silk pump|||3.5|0|3|10|300|0|element3||樂1|熱的空氣會往上跑，跑的時候可以帶一個人\nsteams|輪船|1807|steam/engine+ ship|coal||1|1|3|100|600|15|||運3|不用等風\nrail|鐵路|1825|steam/engine/electric+ coke+ puddle|fe coal||2|0|4|500|900|15|bessemer10||運3 兵1|把蒸汽機放到車上\nmetro|地下鐵|1863|rail+|fe||2|0|3|60|1500|20|dynam3 dynamo3||運1|路上太擠，往下挖\nbike|自行車|1885|interch rubber|fe||0|0|4|400|700|10|||運1|不吃草，也不燒煤\nengine|內燃機和汽車|1886|bessemer+ interch|oil|energy|1.5|1|4|500|1000|10|electric5||運3|在汽缸裡面燒，機器就小了\nplane|飛機|1903|engine+|oil|laws|0.5|1|4|150|1500|8|bike5 energy5||運2 兵2|算得出翅膀該彎多少\nheli|直升機|1939|plane+|oil al||0.5|1|4|60|1800|8|||運1 防1|停在半空中，把人吊上來\njet|噴射機|1939|plane+ steamt|oil al||0.5|1|4|80|2000|8|stain5||運2 兵1|空氣從前面進去，從後面噴出來\ncont|貨櫃|1956|engine+ openh|fe||1.5|0|5|80|900|10|||運3|一樣大的鐵箱子，船、火車、卡車都裝得下\nhsr|高速鐵路|1964|rail+ electric+|fe cu||4.5|0|4|80|1800|15|computer3||運2|早上在這個城，中午在那個城\nev|電動車|2008|batt+ engine|li rare||0|0|5|400|1500|8|micro5||運2|安靜，也沒有煙\nselfd|自己會開的車|2018|ai+ ev|||0|0|5|100|1800|5|gps5 radar3||運2|它一天開的路，比人一輩子還多\n", "\nlever|槓桿和滑輪|-400|wheel||measure|3|1|2|150|0|0|||工2|給我一個支點，我推得動地球\ngear|齒輪|-200|bronze wheel||measure|3|3|1|30|40|0|lever5||工2|一個轉，另一個也轉，快慢由齒數決定\nwindm|風車|900|sail gear|||5|2|2|80|30|10|wmill5||工2 糧1|沒有河的地方，靠風磨麥子\nclock|機械鐘|1092|wheelw gear||measure|3|3|0|5|200|20|cal5 armil5||書1|全天下只有幾個人修得好\nspring|發條鐘錶|1510|gear cofus/carbur|||6|3|1|15|150|0|clock10||工1|把時間放進口袋\npump|真空和氣壓|1650|bronze/castiron||test|4.5|1|3|30|200|5|scope5 coke3||工1|空氣有重量，壓得垮鐵桶\nnewco|抽水的火力機|1712|pump coke+|coal fe||1|2|2|60|300|20|gun5||工2|礦坑淹水，用火把水抽上來\nsteam|蒸汽機|1769|newco coke+|coal fe|test|1.5|1|3|200|500|10|spring3 laws3 journal3||工3|蒸汽到另一個桶子裡去冷，煤省四分之三\nmill|機器工廠|1785|wheelw/steam+ jenny|coal||1.5|0|3|800|500|8|wspin3 clock3 market5||工3|一個人看一百個紗錠\nlathe|會做機器的機器|1797|steam+ spring|fe||0|1|3|80|500|15|puddle5||工3|刀架自己走，切出來的螺絲都一樣\ninterch|可以互換的零件|1801|lathe+|||2|0|4|150|500|10|mill5||工2 兵1|壞了一個，拿另一個換上去就好\nturb|水輪機|1834|puddle calc|fe||0.5|1|3|40|500|15|mill3||工1|水從中間進去，整個輪子都在水裡轉\nfridge|冷凍機|1856|steam/electric+||energy|2|0|3|80|800|10|chem3||糧2 藥1|把熱搬出去，剩下的就是冷\nhydro|水壩發電|1882|turb dynamo+ cemen|cu||0|0|4|40|900|60|||工2|水白白流走，太可惜了\nsteamt|汽輪機|1884|steam+ openh|coal||0.5|1|4|40|1200|20|turb5 energy3||工2|不推活塞，直接吹葉片\nassem|流水線|1913|interch+ electric+|||1|0|4|600|1200|8|engine5||工3|人不動，東西動\nnuclear|核能|1954|electric+ radium|u|quantum|1|1|3|60|2200|25|computer5 relat5||工2|一公斤抵兩千噸煤\nsolar|太陽能板|1954|semi+||quantum|0|0|4|200|1200|25|space5||工2|光打在矽上，電就出來\nrobot|工業機器人|1961|assem+ semi+|||0|0|4|100|1500|8|computer5||工2|同一個動作做一億次，不會累\nwindt|風力發電|1980|dynamo+ compos|cu||1|0|4|80|1200|20|micro3||工2|葉片和飛機的翅膀一樣長\nbatt|鋰電池|1991|chem+ semi|li|element|2|0|5|150|1400|10|cellp3||工2 運1|電可以帶著走\nfusion|核融合|2060|nuclear ai|li|cowork|4|1|3|60|2600|25|laser3||工3|示範的未來：把太陽關進瓶子\n", "\nherb|本草和醫書|-200|write|||4|1|2|250|0|0|tally10 class5 plague3||藥2|哪種草治哪種病，一代一代試出來\nsurg|開刀|-500|iron write|||2.5|3|1|60|0|0|||藥1|一百多種刀和鉗子，還會補鼻子\nneedle|把脈和針|-180|herb|||2.5|2|2|150|0|0|||藥1|不開刀，從手腕上聽裡面\nquar|把病人隔開|638|herb|||6|0|2|100|40|0|plague10||藥2 防2|不知道為什麼，但分開住就少死人\ninoc|種痘|1550|herb|||6.5|1|2|90|0|0|print3 test10 plague5 quar3||藥2|故意得一次輕的\nvacc|牛痘|1796|inoc breed||test|3|0|3|150|0|0|journal5||藥3|擠牛奶的女孩不會得天花\nanes|麻醉|1846|surg element acid|||2.5|0|4|120|300|0|chem5||藥2|睡一覺，腿就鋸好了\ngerm|病菌和消毒|1865|scope anat||test|3|0|4|400|0|0|cell10 inoc3 plague5||藥3|開刀以前先洗手\nxray|X 光|1895|dynamo+ pump|||0.5|0|4|80|900|10|photo5||藥2|不用打開，就看得到骨頭\nblood|驗血型|1901|germ|||2.5|0|4|150|600|0|||藥2|為什麼有的人輸了血會死\nvitam|維生素|1912|germ element|||4|0|4|100|600|0|period3||藥2 糧1|吃白米的人腳氣病，吃糙米的沒事\ninsul|胰島素|1921|blood|||2.5|0|4|80|900|3|vitam5||藥1|以前得了糖尿病，只能等\nantib|抗生素|1928|germ chem+|||0.5|1|4|200|700|5|evolve5 vitam3 plague3||藥3|一塊發霉的培養皿\ntrans|換器官|1954|blood anes antib+|||0|2|4|40|1500|3|||藥1|別人的腎，在自己身體裡活下來\npolio|每個孩子都打疫苗|1955|vacc germ|||5|0|4|300|600|0|antib5 fridge5 pubsch5||藥3|排隊，捲起袖子，一種病就不見了\npill|避孕藥|1960|insul chem+|||2|0|5|100|900|3|||藥1|第一次可以自己決定要不要生\nct|切片一樣的掃描|1971|xray computer+|||2.5|0|4|60|1500|8|||藥2|把人轉一圈，電腦拼出裡面\ngene|基因工程|1973|antib computer heredity|||0|1|5|150|1800|5|quantum3 cell3||藥2 糧1|把生命的字剪下來再貼上去\ngenome|讀完一整套基因|2001|gene ic+|||0|0|5|100|1800|5|web5||藥2|三十億個字，從頭讀到尾\ncrispr|找得到地方的剪刀|2012|genome|||1.5|0|5|80|1800|5|||藥2 糧1|細菌早就會了，人只是借來用\nmrna|照著寫的疫苗|2020|genome polio|||1.5|0|5|80|1800|3|plague5||藥3|不送疫苗進去，送一張紙條，身體自己做\nlongev|讓老變慢|2085|crispr ai||cowork|5|1|4|60|2200|3|||藥3|示範的未來：八十歲還跑得動\n", "\ncharc|木炭|-6000||||0|1|1|500|0|0|||工1|悶著燒，火更熱\nsaltb|煮鹽|-2000|pot|||5|1|2|150|0|0|||糧2 運1|海邊和鹽湖才有，所以人人都要換\nalchem|煉丹|-130|kiln herb|||0|2|1|25|0|0|gold5||藥0 工1|想長生不老，什麼都丟進爐子試一次\ndistil|蒸餾|800|alchem|||6|2|2|50|0|0|glass5 brew3||藥1 樂1|把煙接起來，冷了又變成水\npowder|火藥|850|alchem|salt sulf||4.5|1|2|60|80|0|paper2 herb2||兵2|本來是煉長生不老藥\noilfire|猛火油|917|castiron alchem|sulf||4|3|0|4|200|5|powder3||兵2|水潑不滅的火，配方只有朝廷的作坊知道\ndrill|鑿深井|1041|lever carbur saltb|fe||5.5|1|2|30|100|15|||工1 糧1|一根竹子接一根，往下一千公尺撈鹽水\nrocket|火箭|1232|powder+ paper|salt sulf||4|1|2|40|100|0|||兵1 樂1|火往後噴，箭往前飛\ngun|火炮|1280|powder+ bronze/castiron|salt sulf||5|1|3|80|100|10|bronze5 rocket3||兵3|城牆不夠厚了\nacid|強酸|1300|distil|sulf||5|2|2|20|60|0|glass5||工1|能把鐵吃掉的水\nsoda|製鹼|1791|acid coke+|coal|element|3.5|0|3|60|400|5|glass2||工2|本來要燒海草，一船只有一點點\ngaslt|煤氣燈|1792|coke+|coal||6|0|3|60|600|10|newco5||樂1 工1|晚上的街可以走了\nchem|化學工業|1823|coke/oilwl+ mill+|coal|element|0.5|1|3|150|700|8|soda5 acid5 battery3||工3|照著式子配，要多少做多少\nmatch|火柴|1826|element|sulf||2.5|0|4|100|300|3|acid3||樂1|劃一下就有火\noilwl|鑽油井|1859|drill steam+|oil||1|1|4|80|700|8|||工2|本來只想要點燈的油\ndynam|炸藥|1867|chem+ acid|||0|1|4|40|700|3|||工1 兵1|軟軟的，怎麼摔都沒事，點了才炸\nperiod|元素排成一張表|1869|element|||4.5|0|4|40|0|0|chem5||書1|留了幾個空格，後來一個一個找到\nrefine|煉油廠|1913|oilwl+ chem+|oil||0.5|0|4|100|1000|8|engine5||工2 運1|長的斷成短的，一桶油多出一半汽油\nradium|放射線|1896|dynamo period||test|0|1|4|10|900|0|xray10 photo5||藥1 工1|放在抽屜裡的石頭，自己讓底片感光\ncarbc|把煙抓回來|2045|solar system|||4|0|4|60|1500|10|||防3|示範的未來：吐出去的，再吸回來埋掉\n", "\nmirror|銅鏡|-2000|bronze|||2|3|1|40|0|0|||樂1|第一次看清楚自己的臉\noptic|光走直線|1021|proof mirror|||6|0|2|15|0|0|glass5||書1|暗房子的牆上，外面的樹是倒過來的\nlens|透鏡和眼鏡|1286|glass optic|||2.5|2|2|25|120|0|proof3 blow3||書2|老了還能讀書，工匠多做二十年\nscope|望遠鏡和顯微鏡|1608|lens|||4.5|2|3|20|200|0|test5 movable3||書2|月亮上有山，水裡有蟲\nstatic|摩擦生電|1660|pump||test|0.5|1|3|15|200|0|||樂1|轉一顆硫磺球，手指會冒火花\nleyden|把電裝進瓶子|1745|static|||5|0|3|15|200|0|journal5||工1|一百八十個士兵手牽手，一起跳起來\nbattery|電池|1800|leyden|cu|test|3|0|4|40|200|0|element5 laws3||工2|兩種金屬夾一塊濕布\nemag|電會生磁|1820|battery+ compass|cu||1.5|0|4|40|300|0|laws3||工2|上課的時候，旁邊的指南針動了一下\nphoto|照相|1826|optic acid|pb||5|1|3|60|300|3|element5||書1 樂1|太陽自己畫畫\ntelegraph|電報|1837|emag|cu||1|0|4|200|600|12|rail5 laws3||書2 運1|話跑得比馬快\ndynamo|發電機|1866|emag steam/turb+|cu||2.5|0|4|80|700|15|energy5||工2|轉動磁鐵，要多少電有多少\nphone|電話|1876|telegraph|cu||0.5|0|4|300|900|12|||書2|不用學密碼，直接說話\nphono|留聲機|1877|telegraph interch|||0.5|0|4|60|700|15|phone5||樂2|人不在了，聲音還在\nbulb|電燈|1879|dynamo+ pump|cu||0.5|0|4|200|900|5|||樂1 工1|試了一千多種燈絲\nelectric|電力網|1882|bulb+ steam/hydro+|cu|field|0.5|0|4|900|1000|8|bessemer3||工3|一座廠點亮一座城\nfilm|電影|1895|photo bulb+|||0|1|4|40|900|8|||樂2|火車從布幕裡開出來，大家都躲\nradio|無線電|1895|dynamo+|cu|field|2.5|0|4|200|1300|8|||書2 防1|場的算式先說有這種波，後來才找到\nvtube|真空管|1904|bulb radio+|||0|1|4|60|1200|5|||工2|小小的聲音，放大一千倍\ntv|電視|1927|vtube/semi+ film|||0.5|0|4|400|1400|10|||樂2 書1|整個城市在同一個晚上看同一件事\nradar|雷達|1935|vtube/semi+|||0.5|0|4|40|1600|8|||兵2 防2|朝天上喊一聲，聽它的回音\nsemi|半導體|1947|vtube chem+||quantum|0|1|5|200|1300|5|radar5||工3|指甲大的一片，抵一屋子真空管\nlaser|雷射|1960|semi||quantum|0.5|0|5|60|1500|8|||工1 藥1|走得直直的光\nfiber|光纖|1970|laser glass|||0.5|0|5|80|1500|15|||書2|一根頭髮細的玻璃，裝得下一百萬通電話\nled|發光的晶片|1993|semi+|rare||3|0|5|200|1300|15|laser3||工1|藍色的最難，等了三十年\n", "\ncalcm|會進位的算機|1642|spring abac|||1.5|3|2|5|200|0|logar5||書1|轉過九，隔壁自己加一\nanaly|照著卡片跑的齒輪|1837|calcm lathe jacq|||4|3|1|2|500|0|calc5||書1|圖畫好了，錢花光了，沒做完\ncomputer|電腦|1945|vtube/semi+||compute|0|1|5|400|1500|6|punch5 radar5 semi5||書3|一秒算五千次加法\nsoftw|程式語言|1957|computer+|||1|0|5|300|1500|0|grammar5||書2|用像人話的話，叫機器做事\nic|積體電路|1958|semi+||quantum|0.5|1|5|150|1500|5|||工3|幾千個零件，一次印在一片上\nnet|數位網路|1969|computer+ ic+|cu|compute|0.5|0|5|1500|700|5|space3 info5||書3|每台電腦都接到每台電腦\nmicro|一片就是一部電腦|1971|ic+ softw|||0.5|0|5|300|1500|5|||工3|本來要一間房間，現在放在指尖上\ncrypto|公開的鑰匙|1976|net|||1.5|0|5|60|1200|0|info5||運1 書1|鎖可以給全世界看，只有我打得開\npc|個人電腦|1977|micro+|||0|0|5|800|1200|6|||書2 工1|一人一台，誰想得到\ncellp|行動電話|1983|micro+ radio+|||0.5|0|5|900|1200|6|phone5||書2|打給人，不是打給地方\nweb|全球資訊網|1991|net+ pc|||0.5|0|5|900|900|4|fiber5||書3|點一下，就到世界另一頭的那一頁\ncloud|雲端|2006|web+|||1.5|0|5|300|1500|3|fiber5||工1 書1|不知道在哪裡的一萬台電腦，替你算\nsmartp|智慧手機|2007|cellp+ batt+ web+|li rare||1.5|0|5|1500|1200|4|gps5||書3|地圖、相機、電話，全在一塊玻璃裡\nai|會學的機器|2012|web+ micro+|rare|chance|3|0|5|600|1500|4|cloud10 system5||書3 工2|不寫步驟，給它看一億個例子\nllm|會聊天的機器|2022|ai+ cloud+|rare||0.5|0|5|800|1800|3|||書3|把人寫過的字讀完，接下去說\nquantc|量子電腦|2040|laser ic|rare|quantum|5|1|5|40|2200|5|cowork10||工2|示範的未來：答案一次全部試一遍\n", "\nstars|星表|-350|cal measure|||2|1|2|25|0|0|tally3||書1|把八百顆星的位置記下來，以後的人才對得出變化\narmil|渾儀|-104|stars gear|||0|3|1|8|100|0|||書1|幾個銅圈套在一起，就是天\nquakem|候風地動儀|132|gear||measure|4|3|0|2|200|0|armil5 quake5||防1|龍嘴裡的銅球掉下來，那個方向就是震央\nweath|天氣預報|1861|telegraph+|||2|0|4|60|900|0|laws3 news3||防2|風暴在那邊，明天到這邊\nseism|地震儀|1880|spring telegraph||laws|1|1|3|30|600|0|quake10||防1|地動了，筆不動，畫出一條線\nrockt2|液體燃料的火箭|1926|rocket refine||laws|0|1|4|20|1800|3|plane5||兵1|第一次飛了十二公尺，兩秒半\nspace|人造衛星|1957|rockt2+ vtube|rare|laws|1|1|3|100|2600|12|computer5 semi5 radar5||書1 防1|牛頓三百年前就算過，扔得夠快就不會掉下來\nwsat|氣象衛星|1960|space+ weath|||0|0|4|40|2000|10|||防3|颱風還在海上，就看到它了\nmoon|登上月球|1969|space+ softw ic|rare||0|1|2|40|3000|0|||樂2|三個人去，全世界看\nspst|太空站|1971|space+|rare||0|1|3|40|3000|10|||書1|住在天上，一天看十六次日出\ngps|衛星定位|1995|space+ micro|rare|relat|3|0|5|60|1800|10|crypto3||運2 防1|四顆衛星，四個鐘，差一點點都不行\nwarn|地震預警|2007|seism web|||1.5|0|5|60|1200|5|plate5 cellp3 quake5||防2|電跑得比地震快，早十秒知道\nreuse|自己飛回來的火箭|2015|space+ web|rare||1|0|4|40|2600|5|ai5||運1|直直地降落，洗一洗再飛\nmoonb|月球基地|2050|reuse+ ai|rare|cowork|3|1|3|40|3000|5|robot5||書1|示範的未來：地底下的房間，用月亮的土蓋的\nmarsb|火星城|2090|moonb+ nuclear|rare u|cowork|5|1|2|60|3000|5|vfarm5||樂1|示範的未來：回家要走八個月\nstar|星際航行|2440|marsb fusion eco|rare|cowork|9|1|1|60|3000|40|||樂1|示範的未來\n", "\npali|壕溝和木柵|-6000||||0|1|1|500|0|0|||防1|繞著村子挖一圈溝，土堆在裡邊，再插一排木頭\nmoatw|引水的護城河|-3000|ditch pali|||2.5|1|1|200|20|30|||防1|把河水引過來，繞著牆走一圈\nbast|馬面和角樓|-2200|rammed|||1|1|1|80|30|40|measure5||防2|牆隔一段凸出去一塊，爬到牆腳的人兩邊都射得到\nbarb|甕城|-2200|rammed|||1.5|1|1|60|40|40|measure5||防2|城門外面再圍一圈牆。衝進第一道門的人，四面都是弓箭\nbeacon|烽火台|-800|rammed|||4.5|0|2|60|30|20|write3||防1 書1|白天放煙，晚上點火，一座看見一座\nlongw|長城|-800|beacon+|||1|1|1|20|150|60|||防2|一國的邊界，順著山脊築一道牆\ndefend|守城的辦法|-400|bast/barb iron|||0|0|2|60|40|10|write5 tally3 lever3||防2|懸門、滾木、埋在地下聽人挖地道的大甕，誰守哪一段都先寫好\nbrickw|磚包的城牆|100|brick bast/barb|||0|1|1|25|200|60|measure3||防3|土牆外面包一層磚，雨淋不垮，梯子也不好靠\nstarf|稜堡|1515|gun brick measure||proof|6.5|1|2|15|200|60|coord5||防3|牆改矮、改厚，角伸出去，沒有一處是自己的炮打不到的\nhollow|空心敵台|1569|brickw gun|||4|1|1|20|200|50|volley3||防2|牆上蓋一座空心的樓，人、糧和炮都在裡面\ntreaty|打仗也有規矩|1864|news school|||6.5|0|4|60|400|0|telegraph3 needle3||防1 藥1|插了紅十字的帳篷不能打，受傷的人不分哪一邊\nfortc|混凝土砲台|1888|cemen rifle|fe||1|0|3|20|400|60|dynam5||防2|整座砲台埋進土裡，只露出一個鋼的圓頂\nwire|鐵絲網和戰壕|1899|puddle/bessemer rifle|fe||1|0|4|100|300|5|mgun5||防2|一圈鐵絲、一條溝，幾個人就擋得住一大群\nshelt|防空洞和警報|1915|plane telegraph/radio|||1|0|4|100|600|20|||防2|聽見警報，往地下走\nsamx|防空飛彈|1953|rockt2 radar|||0|1|3|20|1500|8|semi5||防2|雷達先看見，再飛上去擋\ncyber|網路的守衛|1988|net|||1.5|0|5|200|1500|5|softw5||防2|沒有城牆了，守的是密碼和伺服器\n", "\ncbow|疊起來的弓|-1200|bronze|||3.5|2|2|120|0|0|horse5||兵2|木頭、牛角、牛筋黏在一起，短了一半，射得更遠\nhelm|銅盔和皮甲|-1200|bronze|cu||3|2|2|100|0|0|||兵1|頭先護住，胸口綁幾層牛皮\nxbow|弩|-600|bronze|cu||4|1|2|150|20|5|lever5||兵3|扳機卡住弦，學幾個月就射得準\nline|聽鼓聲走的隊伍|-500|bronze write|||4|0|2|60|50|0|||兵2|一個人會打沒有用，一排人聽鼓聲一起往前才擋得住\nladder|雲梯和衝車|-450|wheel tenon iron|||0|1|2|40|60|5|||兵1|城牆有多高，梯子就做多高，下面裝輪子\ntreb|人拉的投石機|-400|lever tenon|||0|1|2|50|60|5|||兵2|幾十個人一起拉繩子，石頭飛過城牆\ndraft|照名冊徵兵|-350|write line|||0|0|1|30|200|0|tally5||兵3|每一戶出一個人，練好了再回去種田\nlamel|鐵片編的甲|-300|iron helm|fe||0|2|2|100|0|0|carbur5||兵2|幾百片鐵用繩子編起來，彎腰也不卡\ncwt|配重的投石機|1270|treb measure|||6.5|1|1|15|150|5|gear3||兵2|不用人拉，吊一大箱石頭往下掉，甩出去的比人還重\nmlock|火繩槍|1510|gun carbur|salt sulf||3.5|1|3|150|100|5|||兵3|一根慢慢燒的繩子點火，兩隻手都空出來瞄準\nvolley|輪流開火|1594|mlock line|||2.5|0|3|50|100|0|print3||兵2|前一排打完，退到後面去裝，槍聲就不會斷\nflint|燧發槍和刺刀|1690|mlock spring/clock|salt sulf||3.5|1|3|200|150|5|||兵2|打火石一敲就響。槍口插一把刀，不用另外找人拿長矛\nrifle|有膛線的後裝槍|1855|flint lathe|fe||1.5|0|4|200|300|5|lathe5||兵3|槍管裡刻螺旋，子彈轉著飛，遠了好幾倍\nstaff|參謀和時刻表|1866|rail telegraph map|||0|0|4|20|500|0|draft5||兵2|哪一班火車、載哪幾個營，出發以前都排好\nmgun|機關槍|1884|rifle|fe||0|1|4|60|500|5|||兵3|按著不放，一分鐘六百發\ntank|坦克|1916|engine mgun|fe oil||0.5|1|4|40|900|8|||兵3|包鐵皮的車，壓過鐵絲網和壕溝\nmissl|導引飛彈|1944|rockt2 radio|||0|1|4|20|1800|5|||兵3|飛出去以後，還會自己修正方向\nabomb|原子彈|1945|quantum electric|u||0|2|1|5|3000|8|||兵3|一顆就毀掉一座城。有了以後，誰也不敢先用\ndrone|無人機|1995|plane radio semi|||1.5|1|5|80|1500|5|cellp3||兵2|人坐在幾千里外面看螢幕\n"],
    KEYS = ["myth", "farm", "ditch", "plough", "graft", "fallow", "pot", "wheelp", "copper", "gold", "bronze", "lostw", "kiln", "iron", "ironpl", "canal", "wheelw", "wmill", "curvep", "cupel", "carbur", "castiron", "steel", "fry", "bellows", "cofus", "porcelain", "coke", "cobalt", "puddle", "tenon", "rammed", "city", "tile", "brick", "ash", "ironb", "weave", "brew", "silk", "cotton", "dye", "lacq", "glass", "blow", "write", "tally", "grammar", "measure", "reason", "atom", "class", "proof", "test", "inertia", "deep", "element", "evolve", "plate", "breed", "arch", "pagoda", "archb", "cemen", "sewer", "jacq", "can", "cal", "sphere", "abac", "school", "libr", "paper", "map", "trig", "zero", "exam", "print", "yingz", "algebra", "sun", "chance", "heredity", "compute", "movable", "dbook", "market", "news", "logar", "coord", "laws", "energy", "field", "relat", "journal", "calc", "ency", "pubsch", "canoe", "wheel", "seedd", "spinw", "wspin", "jenny", "sail", "horse", "outr", "ride", "road", "collar", "rudder", "wbar", "stir", "bulkh", "lock", "ship", "champa", "compass", "chart", "newcrop", "lever", "chain", "gear", "stock", "chariot", "windm", "clock", "spring", "longit", "pump", "balloon", "newco", "steam", "bessemer", "openh", "stain", "concrete", "mill", "lathe", "interch", "sew", "type", "engine", "tract", "steams", "plane", "heli", "cont", "turb", "steamt", "jet", "herb", "surg", "anat", "needle", "quar", "inoc", "vacc", "charc", "saltb", "alchem", "distil", "zinc", "powder", "oilfire", "drill", "rocket", "gun", "acid", "anes", "soda", "gaslt", "match", "oilwl", "chem", "pest", "rubber", "aniline", "plastic", "drip", "compos", "nylon", "bike", "dynam", "period", "quantum", "refine", "mirror", "optic", "lens", "scope", "cell", "germ", "blood", "vitam", "insul", "antib", "trans", "polio", "pill", "static", "leyden", "battery", "emag", "photo", "telegraph", "info", "system", "cowork", "punch", "dynamo", "alum", "titan", "hydro", "windt", "xray", "radium", "phone", "phono", "bulb", "electric", "fert", "green", "lift", "sky", "rail", "metro", "hsr", "fridge", "ac", "assem", "nuclear", "film", "radio", "vtube", "semi", "solar", "robot", "batt", "ev", "carbc", "tv", "radar", "laser", "fiber", "led", "vfarm", "calcm", "analy", "computer", "ct", "gene", "gmo", "softw", "ic", "genome", "crispr", "mrna", "net", "micro", "print3d", "crypto", "pc", "cellp", "web", "eco", "cloud", "smartp", "ai", "selfd", "fusion", "longev", "llm", "quantc", "stars", "armil", "quakem", "weath", "seism", "quakeb", "rockt2", "space", "wsat", "moon", "spst", "gps", "warn", "reuse", "moonb", "marsb", "star", "pali", "moatw", "bast", "barb", "beacon", "longw", "defend", "brickw", "starf", "hollow", "treaty", "shelt", "samx", "cyber", "cbow", "helm", "xbow", "line", "ladder", "treb", "draft", "lamel", "cwt", "mlock", "volley", "flint", "rifle", "fortc", "wire", "staff", "mgun", "tank", "missl", "abomb", "drone"],
    OLD = ["farm", "bronze", "write", "iron", "canal", "brick", "print", "powder", "ship", "steam", "rail", "electric", "concrete", "net", "space", "eco", "star"],
    BY = {"steel": ["bessemer", 0], "clock": ["electric", 300], "ash": ["concrete", 0], "bronze": ["iron", 500], "print": ["movable", 700], "pot": ["bessemer", 200], "wheelw": ["electric", 200], "ship": ["engine", 500], "telegraph": ["radio", 200], "castiron": ["bessemer", 400], "inoc": ["vacc", 0], "compass": ["gps", 300], "porcelain": ["chem", 400], "coke": ["electric", 900], "paper": ["web", 700], "movable": ["computer", 0], "chariot": ["compass", 700], "oilfire": ["gun", 400], "myth": ["laws", 700], "ditch": ["canal", 700], "plough": ["ironpl", 100], "ironpl": ["curvep", 300], "curvep": ["tract", 300], "seedd": ["tract", 200], "wmill": ["mill", 200], "chain": ["engine", 100], "lostw": ["castiron", 500], "cupel": ["chem", 200], "carbur": ["bessemer", 200], "fry": ["puddle", 0], "bellows": ["steam", 100], "cofus": ["puddle", 0], "puddle": ["bessemer", 0], "bessemer": ["openh", 300], "tenon": ["concrete", 200], "rammed": ["brick", 300], "yingz": ["concrete", 100], "ironb": ["concrete", 200], "spinw": ["jenny", 200], "wspin": ["mill", 0], "stock": ["mill", 100], "jenny": ["mill", 0], "jacq": ["mill", 100], "dye": ["aniline", 200], "lacq": ["plastic", 300], "mirror": ["blow", 300], "saltb": ["chem", 200], "abac": ["computer", 100], "exam": ["pubsch", 300], "logar": ["computer", 0], "type": ["pc", 0], "punch": ["computer", 0], "news": ["web", 300], "canoe": ["sail", 500], "horse": ["ride", 100], "ride": ["engine", 100], "road": ["rail", 500], "collar": ["engine", 100], "wbar": ["engine", 300], "stir": ["engine", 100], "rudder": ["engine", 500], "bulkh": ["engine", 500], "outr": ["ship", 200], "longit": ["radio", 100], "chart": ["gps", 300], "steams": ["engine", 300], "balloon": ["plane", 200], "windm": ["electric", 100], "spring": ["semi", 200], "newco": ["steam", 0], "steam": ["steamt", 300], "needle": ["germ", 400], "quar": ["germ", 500], "vacc": ["polio", 0], "charc": ["coke", 300], "alchem": ["element", 0], "gaslt": ["bulb", 0], "match": ["electric", 400], "leyden": ["battery", 200], "static": ["battery", 200], "phono": ["semi", 200], "bulb": ["led", 100], "photo": ["micro", 200], "film": ["micro", 300], "vtube": ["semi", 100], "tv": ["web", 500], "phone": ["cellp", 200], "calcm": ["electric", 300], "analy": ["computer", 0], "armil": ["scope", 100], "quakem": ["seism", 0], "stars": ["scope", 600], "moon": ["reuse", 0], "pali": ["rammed", 300], "moatw": ["fortc", 100], "bast": ["fortc", 200], "barb": ["fortc", 200], "beacon": ["telegraph", 0], "longw": ["plane", 0], "defend": ["starf", 500], "brickw": ["fortc", 200], "starf": ["fortc", 0], "hollow": ["fortc", 0], "fortc": ["shelt", 300], "cbow": ["flint", 100], "helm": ["lamel", 500], "xbow": ["flint", 100], "ladder": ["gun", 300], "treb": ["gun", 300], "lamel": ["flint", 100], "cwt": ["gun", 0], "mlock": ["flint", 100], "volley": ["rifle", 300], "flint": ["rifle", 0]},
    GIVEN = ["myth", "farm", "pot", "write", "weave", "brew", "charc", "canoe", "tenon", "pali"],
    COAST = ["sail", "ship", "outr", "rudder", "bulkh", "steams"],
    FUTURE = ["cowork", "eco", "fusion", "longev", "carbc", "quantc", "moonb", "marsb", "star"],
    GRADE = [[0, "粗做"], [450, "熟手"], [750, "精良"]],
    COURT = ["clock", "chariot", "oilfire", "quakem", "armil", "jacq", "moon", "longw", "draft", "abomb"],
    HURT = {"iron": [40, 100], "canal": [90, 60], "ship": [0, 180], "rail": [30, 300], "electric": [120, 350], "fert": [250, 80], "net": [10, 60], "write": [0, 120], "farm": [400, 300], "ditch": [30, 10], "plough": [30, 20], "ironpl": [30, 20], "champa": [30, 20], "newcrop": [50, 20], "road": [0, 60], "saltb": [10, 40], "sewer": [20, 10], "germ": [30, 0], "engine": [30, 200], "cont": [0, 150], "tract": [60, 40], "green": [100, 30], "web": [0, 100], "steams": [0, 80], "polio": [10, 0], "dbook": [0, 30]},
    DIALS = {"spark": ["想出新東西多快", 1000, 0, 5000, "千分比", "同樣多的人，多久想出一樣"], "open": ["願不願意換想法", 1000, 0, 5000, "千分比", "越小，舊說法撐越久"], "teach": ["師傅肯不肯教", 1000, 0, 3000, "千分比", "一代帶出幾個徒弟"], "copy": ["抄書多勤", 1000, 0, 4000, "千分比", "會的人寫下多少"], "keep": ["書放得多久", 1000, 100, 5000, "千分比", "平常一百九十年壞掉一半"], "ore": ["材料好不好找", 1000, 0, 5000, "千分比", "越小，越容易斷料"], "talk": ["消息傳多遠", 1000, 0, 4000, "千分比", "鄰縣學得多快"], "ripe": ["多久才做得熟", 1000, 0, 4000, "千分比", "越大，剛學會的東西越久才撐得起下一樣"]},
    P = {"GEN": 25, "PUPIL": 2, "LUCK": 1.8, "SAFE": 5, "STUDY": 60, "HALF": 190, "BLIND": 20, "HEARD": 4, "BASE": 62500, "STEP": 2.4, "CRAFT": 2, "SLACK": 12, "IDLE": 120, "ODD": 5500, "RIPE": [12, 30, 60, 110], "START": {"0": 450, "1": 100, "2": 350, "3": 200, "4": 600, "11": 800, "12": 800}, "ABLE": 600, "EYES": 100, "BURN": {"quake": 350, "wave": 800, "slide": 500, "erupt": 700, "cold": 0, "storm": 350, "flood": 750, "drought": 0, "locust": 0, "plague": 0, "fire": 850, "solar": 0, "war": 550}, "TOLL": {"quake": 1300, "war": 1700, "fire": 1300}},
    LIT = [["", 0], ["write", 4], ["school", 6], ["paper", 9], ["print", 30], ["movable", 50], ["news", 80], ["mill", 200], ["pubsch", 450], ["electric", 550], ["web", 850]],
    COPY = [["", 0], ["write", 2], ["paper", 4], ["print", 14], ["movable", 22], ["journal", 30], ["mill", 40], ["web", 120]],
    WROTE = [1000, 500, 180, 50],
    READ = [1000, 420, 90, 12],
    GO = [1, 14, 30, 60, 110, 220],
    WIRE = [["telegraph", 1], ["radio", 1], ["web", 3]],
    STATE = ["沒聽過", "聽說過", "會，做不出來", "會，口傳", "會，有書", "沒人會，舊的還能用", "只剩書", "忘了"],
    CAUSE = ["", "自己想出來", "跟鄰縣學的", "照書做出來", "逃難的人帶來", "天災", "國家垮了", "材料斷了", "底子沒了", "沒人接手", "書也沒了", "本來就會", "從帳目長出來", "被新的東西取代", "人太少，養不起"],
    SEED = 8,
    U = 4294967296,
    fl = Math.floor,
    mn = Math.min,
    mx = Math.max;
  const F = ['name', 'year', 'need', 'stuff', 'mode', 'hard', 'hand', 'go', 'share', 'pop', 'life', 'aid', 'odd', 'gives', 'why'],
    words = (s) => s.split(' ').filter(Boolean),
    pair = (s) =>
      Object.fromEntries(
        words(s).map((x) => {
          const m = /^(.*?[a-z]|rockt2|print3d)(\d+)$/.exec(x);
          return [m[1], +m[2]];
        })
      ),
    NODES = {};
  // 一行一格的文字變成資料。need 是一串「有一樣就行」的清單；live 是要一直有的那幾項
  TREE.forEach((b, lane) => {
    for (const r of b.trim().split('\n')) {
      const [k, ...v] = r.split('|').map((x) => x.trim()),
        d = { lane };
      F.forEach((f, i) => (d[f] = v[i]));
      for (const f of ['year', 'hand', 'go', 'share', 'pop', 'life', 'hard']) d[f] = +d[f];
      const p = words(d.need);
      d.live = p.filter((x) => x.endsWith('+')).map((x) => x.slice(0, -1).split('/'));
      d.need = p.map((x) => x.replace('+', '').split('/'));
      d.stuff = words(d.stuff);
      d.aid = pair(d.aid);
      d.odd = pair(d.odd);
      NODES[k] = d;
    }
  });
  const KI = Object.fromEntries(KEYS.map((k, i) => [k, i])),
    SK = Object.keys(STUFF),
    NK = KEYS.length,
    TAG = { water: 'canal', brick: 'brick', paper: 'print', ship: 'ship', steam: 'steam', rail: 'rail', electric: 'electric', net: 'net' },
    ki = (a) => (a in KI ? KI[a] : a),
    ND = KEYS.map((k, i) => {
      const N = NODES[k];
      return {
        ...N, k, i,
        need: N.need.map((q) => q.map((p) => KI[p])),
        live: N.live.map((q) => q.map((p) => KI[p])),
        mode: N.mode ? KI[N.mode] : -1,
        stuff: N.stuff.map((s) => SK.indexOf(s)),
        aid: Object.entries(N.aid).map(([a, v]) => [ki(a), v]),
        odd: Object.entries(N.odd).map(([a, v]) => [ki(a), v]),
        think: N.lane === 0,
        by: k in BY ? [KI[BY[k][0]], BY[k][1]] : null,
        hurt: HURT[k],
        coast: COAST.includes(k),
        court: COURT.includes(k),
        given: GIVEN.includes(k),
      };
    }),
    NEEDM = SK.map((k) => STUFF[k][1]);
  const mix = (h, v) => {
      h = Math.imul(h ^ v, 0x9e3779b1) >>> 0;
      h = Math.imul(h ^ (h >>> 15), 0x85ebca77) >>> 0;
      return (h ^ (h >>> 13)) >>> 0;
    },
    ch = (v) => String.fromCharCode(35 + mx(0, mn(89, v))),
    ch2 = (v) => ((v = mx(0, mn(8099, v))), ch(fl(v / 90)) + ch(v % 90)),
    num = (v) => {
      if (v < 100) return v;
      const p = 10 ** (String(v).length - 2);
      return fl((v + fl(p / 2)) / p) * p;
    },
    isq = (v) => fl(Math.sqrt(v)),
    whole = (x, u) => {
      if (x <= 0) return 0;
      const a = fl(x);
      return a + ((x - a) * 1000 > u ? 1 : 0);
    };
  // ---------- 規則 ----------
  const pick = (table, tech) => {
      let v = table[0][1];
      for (const [k, x] of table) if (tech.has(k)) v = x;
      return v;
    },
    hard = (l) => {
      let v = P.BASE;
      const n = fl(l);
      for (let i = 0; i < n; i++) v = v * P.STEP;
      return l === n ? v : v * 1.549193338;
    },
    grade = (years, start, hand, ripe = 1000) => {
      const t = (P.RIPE[hand] * ripe) / 1000;
      return t + years > 0 ? 1000 - ((1000 - start) * t) / (t + years) : 1000;
    },
    meet = (v, k = 60) => fl((1000 * v) / (v + k)),
    odds = (rate, years) => {
      const v = rate * years;
      return v / (1 + v);
    },
    spark = (craft, scholar, head, level, aid, mode, heard, odd) => {
      let v = craft * (1000 - head) + scholar * head;
      v = (v * (10 + aid) * odd * (heard ? P.HEARD : 1)) / 10000000;
      return mode ? v / hard(level) : ((v / hard(level)) * P.BLIND) / 1000;
    },
    pupils = (men, want, years, hand, book, teach = 1000, think = false) => {
      if (men <= 0) return 0;
      if (men > want) return want + ((men - want) * P.GEN) / (P.GEN + years);
      const a = (((P.PUPIL * teach) / 1000) * (10 - (book ? 0 : think ? 5 : hand))) / 10;
      return mn(want, men * (1 + (a * years) / P.GEN));
    },
    shake = (men, years, u, book = 0) => (men <= 0 || men >= 400 ? men : men + ((((u - 500) / 500) * P.LUCK * (book ? P.SAFE : 10)) / 10) * Math.sqrt((men * years) / P.GEN)),
    rot = (book, years, keep = 1000) => {
      const h = ((P.HALF * keep) / 1000) * 1.443;
      return (book * h) / (h + years);
    },
    shelf = (book, want, years) => (want > book ? book + ((want - book) * years) / (years + 50) : book),
    judge = (men, book, readers, near, life) => (men > 0 ? 'know' : life > 0 ? 'run' : book > 0 && readers > 0 ? 'book' : near ? 'near' : 'lost');
  // 每一格多難。h：要改的幾格，{代號: 難度乘十}，半級一格，0 到 90
  const levels = (h = {}) => {
    const o = ND.map((d) => d.hard);
    for (const k in h) {
      if (!(k in KI)) throw new Error('樹上沒有：' + k);
      if (!Number.isInteger(h[k]) || h[k] < 0 || h[k] > 90 || h[k] % 5) throw new Error(NODES[k].name + '的難度要在 0 到 9，半級一格');
      o[KI[k]] = h[k] / 10;
    }
    return o;
  };
  const dials = (d = {}) => {
    const o = {};
    for (const k in DIALS) o[k] = DIALS[k][1];
    for (const k in d) {
      if (!(k in DIALS)) throw new Error('不認得的數字：' + k);
      if (!Number.isInteger(d[k]) || d[k] < DIALS[k][2] || d[k] > DIALS[k][3]) throw new Error(DIALS[k][0] + '超出範圍');
      o[k] = d[k];
    }
    return o;
  };
  const sum = (L) => {
    let s = 0;
    for (const v of L) s += v;
    return s;
  };
  class Tech {
    constructor(run, dial, seed, off, hard) {
      this.hard = levels(hard || {});
      this.r = run;
      this.d = dials(dial || {});
      this.seed = seed;
      this.off = off;
      const w = run.w,
        n = (this.n = w.n);
      this.tw = w.W.tw;
      const z = (A) => KEYS.map(() => new A(n));
      for (const k of ['men', 'book', 'since', 'tool', 'dry', 'wr', 'skill']) this[k] = z(Int32Array);
      for (const k of ['st', 'wh', 'on', 'had']) this[k] = z(Uint8Array);
      this.odd = z(Float64Array);
      this.ev = KEYS.map(() => new Array(n).fill(''));
      this.known = KEYS.map(() => 0);
      const N = [...new Array(n).keys()];
      this.cut = N.map(() => 1);
      this.burn = N.map(() => 1);
      this.bad = N.map(() => [1, 0, -1]);
      this.come = N.map(() => []);
      this.sick = N.map(() => -99999);
      this.shook = N.map(() => -99999);
      this.mess = N.map(() => 0);
      this.fell = N.map(() => -1);
      this.have = N.map(() => new Set());
      this.tags = N.map(() => new Set());
      this.n_on = KEYS.map(() => 0);
      this.n_men = KEYS.map(() => 0);
      this.first = KEYS.map(() => null);
      this.world = [];
      this.count = KEYS.map(() => []);
      this.lost_n = KEYS.map(() => 0);
      this.q = -1;
      this.last = run.y0 - 20;
      this.dead = KEYS.map(() => false);
      this.gone = [-1, -1, 0, -1];
    }
    reach(q) {
      const w = this.r.w,
        n = this.n,
        V = w.W.EV,
        s = w.W.E[q],
        ore = this.tw.ore,
        up = [...new Array(n).keys()],
        kids = up.map((c) => [c]),
        own = ore.slice(),
        o = SK.map((_, m) => ore.map((v) => ((v >> m) & 1 ? 999999999 : 0))),
        L = [];
      for (let i = 0; i < w.W.ed.length / 3; i++) if (s[i] !== '#') L.push([s.charCodeAt(i) - 35, i]);
      L.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
      for (const [v, i] of L) {
        let a = up[w.W.ed[i * 3]],
          b = up[w.W.ed[i * 3 + 1]];
        if (a === b) continue;
        for (const [x, y] of [[a, b], [b, a]]) {
          let g = own[x] & ~own[y],
            m = 0;
          while (g) {
            if (g & 1) for (const c of kids[y]) o[m][c] = V[v];
            g >>= 1;
            m++;
          }
        }
        if (kids[a].length < kids[b].length) [a, b] = [b, a];
        for (const c of kids[b]) up[c] = a;
        kids[a].push(...kids[b]);
        own[a] |= own[b];
      }
      return o;
    }
    hit(c, kind, dead, gone, people, hard_, ref) {
      if (this.off.has('loss')) return;
      const a = mx(0, 1 - mn(1000, fl(fl((1000 * dead * (P.TOLL[kind] ?? 1000)) / 1000) / people)) / 1000 - gone / people);
      this.cut[c] *= a;
      this.burn[c] *= 1 - (P.BURN[kind] * mn(1000, hard_)) / 1000000;
      if (a < this.bad[c][0]) this.bad[c] = [a, kind === 'war' ? 6 : 5, ref];
      if (kind === 'plague') this.sick[c] = this.r.y;
      if (kind === 'quake') this.shook[c] = this.r.y;
      if (kind === 'war') this.mess[c]++, (this.fell[c] = ref);
    }
    move(c, j, v, people) {
      this.come[j].push([c, v / people]);
    }
    old(d, c) {
      return !!d.by && d.by[1] < 500 && !!this.on[d.by[0]][c];
    }
    want(d, c, pop) {
      let v = (pop * d.share) / 1000000;
      if (d.court && !this.r.realm(c)) v = v * 0.15;
      return d.by && this.on[d.by[0]][c] ? (v * d.by[1]) / 1000 : v;
    }
    // 底子齊不齊：每一項有一樣就行
    has(L, c) {
      const on = this.on;
      for (let a = 0; a < L.length; a++) {
        const q = L[a];
        let k = false;
        for (let b = 0; b < q.length; b++)
          if (on[q[b]][c]) {
            k = true;
            break;
          }
        if (!k) return false;
      }
      return true;
    }
    // 底子夠不夠熟，撐不撐得起這一樣。0..1
    able(d, c) {
      let g = P.ABLE;
      for (const q of d.need) {
        let b = 0;
        for (const p of q)
          if (this.on[p][c]) {
            const v = grade(this.r.y - this.since[p][c], this.skill[p][c], ND[p].hand, this.d.ripe);
            if (v > b) b = v;
          }
        if (b < g) g = b;
      }
      return g / P.ABLE;
    }
    usable(d, c, pop, tr, was) {
      if (!this.has(was ? d.live : d.need, c)) return 8;
      if (d.coast && !this.r.w.co[c][7]) return 8;
      if (pop < d.pop * (was ? 600 : 1000) || (!was && this.want(d, c, pop) < 2)) return 14;
      if (!this.off.has('ore'))
        for (const m of d.stuff) {
          const v = mx(2, fl((pop * NEEDM[m]) / 1000000));
          if (fl((fl((this.mat[m][c] * tr) / 1000) * this.d.ore) / 1000) < (was ? fl(v / 3) || 1 : v)) return 7;
        }
      return 0;
    }
    step() {
      const { r, n, men, book, on, st, have } = this,
        y = r.y,
        w = r.w,
        D = this.d,
        dt = y - this.last;
      this.last = y;
      if (this.q !== r.q) (this.q = r.q), (this.mat = this.reach(r.q));
      const N = w.N,
        pop = N.map((c) => r.people(c)),
        tr = N.map((c) => r.tr(c)),
        lk = w.lk[r.q];
      r.edge(0);
      const V = r.E.v,
        wire = N.map((c) => {
          let s = 1;
          for (const [k, v] of WIRE) if (on[KI[k]][c]) s += v;
          return s;
        }),
        nP = new Int32Array(n + 1),
        nJ = [],
        nV = [],
        lit = [],
        craft = [],
        wise = [],
        calm = [],
        pen = [],
        W_ = KI.write;
      for (const c of N) {
        for (const [j, , i] of w.nb[c]) {
          const v = fl((V[i] * mn(tr[c], tr[j])) / 1000);
          if (v > 0) nJ.push(j), nV.push((meet(isq(v)) * mn(wire[c], wire[j]) * D.talk) / 1000000);
        }
        nP[c + 1] = nJ.length;
      }
      const near = [nP, nJ];
      for (const c of N) {
        const v = on[W_][c] ? pick(LIT, have[c]) : 0;
        lit.push(fl((pop[c] * v) / 1000));
        craft.push(isq(fl((pop[c] * P.CRAFT) / 1000)));
        wise.push(isq(lit[c]));
        pen.push(lit[c] * pick(COPY, have[c]) * D.copy);
        const z = w.own[c][r.q],
          s = z ? r.R[r.realm(c)] : null;
        calm.push(fl(((!z ? 1000 : s && !s.down ? 600 + fl(s.order / 2) : 600) * (500 + lk[c])) / 1000));
      }
      const bring = N.map(() => new Map());
      for (const c of N) {
        for (const [a, f] of this.come[c])
          for (let i = 0; i < NK; i++) {
            const m = men[i][a];
            if (m) bring[c].set(i, (bring[c].get(i) || 0) + m * f);
          }
        this.come[c] = [];
      }
      const nomind = this.off.has('mind'),
        nobook = this.off.has('book'),
        noloss = this.off.has('loss');
      for (const d of ND) {
        const { i, k } = d,
          M = men[i],
          B = book[i],
          O = on[i],
          S_ = st[i],
          H = this.had[i],
          seen = this.known[i] > 0;
        if (!d.given && !seen && (d.need.some((q) => q.every((p) => this.n_on[p] === 0)) || y < -3990)) continue;
        const head = d.think ? 1000 : d.mode >= 0 ? 700 : d.hand === 0 ? 300 : 0,
          go = GO[d.go] / 1000,
          spread = d.odd.length ? P.ODD * mx(1, this.hard[i]) : 0;
        let tot = 0;
        for (const c of N) {
          let m = M[c];
          const was = O[c] === 1;
          if (d.given && !H[c]) {
            if (k === 'write') {
              if (y < this.tw.write[c]) continue;
            } else if (k !== 'myth' && y < this.tw.farm[c]) continue;
            M[c] = mx(3, fl((pop[c] * d.share) / 1000000));
            const v = mx(r.y0, k === 'write' ? this.tw.write[c] : k !== 'myth' ? this.tw.farm[c] : r.y0);
            this.turn(d, c, k === 'write' ? 12 : 11, true, v);
            this.mark(i, c, 3, k === 'write' ? 12 : 11, -1, v);
            tot += M[c];
            continue;
          }
          if (k === 'farm') continue;
          let ready = -1,
            cause = 0,
            ref = -1;
          const u = mix(mix((this.seed + 1000 * i) | 0, y), c);
          if (m === 0) {
            if (!H[c] && !B[c]) {
              if (!this.has(d.need, c)) {
                if (S_[c] === 0 && seen) {
                  let x = 0;
                  for (let z = nP[c]; z < nP[c + 1]; z++) if (O[nJ[z]]) x += nV[z];
                  if (x > 0 && odds(go * 8 * x, dt) * 1000 > u % 1000) this.mark(i, c, 1, 0, -1);
                }
                continue;
              }
            }
            ready = this.usable(d, c, pop[c], tr[c], false);
            let x = 0;
            if (seen) for (let z = nP[c]; z < nP[c + 1]; z++) if (O[nJ[z]] && M[nJ[z]] > 0) x += nV[z];
            if (S_[c] === 0 && x > 0 && odds(go * 8 * x, dt) * 1000 > u % 1000) this.mark(i, c, 1, 0, -1);
            const b = bring[c].get(i) || 0;
            if (b && whole(b, mix(u, 1) % 1000)) (m = whole(b, mix(u, 1) % 1000)), (cause = 4);
            else if (ready === 0 && !(d.think && !lit[c])) {
              let g = go * x * (d.think ? D.open / 1000 : 1);
              if (spread) g = (g * (400 + 600 * mn(1, this.odd[i][c] / spread))) / 1000;
              if (x > 0 && odds(g, dt) * U > mix(u, 2)) (m = 2 + (mix(u, 3) % 3)), (cause = 2);
              else if (B[c] > 0 && lit[c] > 0 && odds((((READ[d.hand] / 1000) * P.STUDY) / 1000) * mn(3, B[c]) / 3, dt) * U > mix(u, 4)) (m = 1 + (mix(u, 3) % 3)), (cause = 3);
              else if (!d.given) {
                let aid = 0;
                for (const [a, v] of d.aid) {
                  if (a === 'plague') aid += y - this.sick[c] < 60 ? v : 0;
                  else if (a === 'quake') aid += y - this.shook[c] < 60 ? v : 0;
                  else if (on[a][c]) aid += v;
                }
                let full = 1000;
                if (spread) {
                  let a = this.odd[i][c] + this.puzzle(d, c, dt, lk) * (1 + wise[c] / P.EYES);
                  this.odd[i][c] = a;
                  a = mn(1000, fl((1000 * a) / spread));
                  full = fl((a * a) / 1000);
                }
                const p = (((spark(craft[c], wise[c], head, this.hard[i], aid, nomind || d.mode < 0 || on[d.mode][c], S_[c] > 0, full) * D.spark) / 1000) * calm[c]) / 1000 * (d.think ? D.open / 1000 : 1) * this.able(d, c);
                if (odds(p, dt) * U > mix(u, 5)) (m = 2 + (mix(u, 6) % 3)), (cause = 1);
              }
            }
            if (m === 0) {
              if (spread && ready) this.odd[i][c] = this.odd[i][c] * this.burn[c];
              if (B[c]) {
                const v = (pen[c] * WROTE[d.hand]) / 5000000000,
                  t = rot(B[c] * this.burn[c], dt, D.keep);
                B[c] = nobook ? 0 : whole(lit[c] ? shelf(t, v, dt) : t, mix(u, 7) % 1000);
              }
              this.settle_(d, c, 0, was, ready, cause, ref, near, lit, y, dt);
              continue;
            }
          } else {
            const b = bring[c].get(i) || 0;
            let v = m * this.cut[c] + b;
            if (noloss) v = mx(1, v);
            ready = this.usable(d, c, pop[c], tr[c], was);
            let want = this.want(d, c, pop[c]);
            if (ready) want = (want * P.IDLE) / 1000;
            if (k === 'write') want = (want * (w.own[c][r.q] ? 1000 : 350)) / 1000;
            if (want < 1) want = ready || this.old(d, c) ? want : 1;
            const hurt = this.cut[c] < 0.97;
            v = pupils(v, want, dt, d.hand, B[c], D.teach, d.think);
            m = whole(shake(v, dt, mix(u, 8) % 1000, B[c]), mix(u, 9) % 1000);
            if (noloss && m < 1) m = 1;
            if (m === 0) [cause, ref] = hurt ? [this.bad[c][1], this.bad[c][2]] : d.court && !r.realm(c) && this.fell[c] >= 0 ? [6, this.fell[c]] : [this.wh[i][c] || (this.old(d, c) ? 13 : 9), -1];
          }
          M[c] = m;
          if (lit[c] && !nobook) {
            const v = m ? (pen[c] * WROTE[d.hand]) / 1000000000 : 0;
            let a = shelf(rot(B[c] * this.burn[c], dt, D.keep), v, dt);
            if (a > v * 3 && v > 20 && !on[KI.electric][c]) a = a - ((a - v) * dt) / (dt + 10);
            B[c] = whole(a, mix(u, 7) % 1000);
          } else if (B[c]) B[c] = whole(rot(B[c] * this.burn[c], dt, D.keep), mix(u, 7) % 1000);
          this.settle_(d, c, m, was, ready, cause, ref, near, lit, y, dt);
          tot += m;
        }
        const was_ = this.n_men[i];
        this.n_men[i] = tot;
        if (was_ && !tot && k !== 'farm') {
          const c = this.gone[0] === i ? this.gone[1] : -1;
          this.world.push([y, i, 1, c, this.gone[2], this.gone[3], sum(B)]);
          this.dead[i] = true;
        }
        this.n_on[i] = sum(O);
      }
      for (const c of N) {
        this.cut[c] = this.burn[c] = 1;
        this.bad[c] = [1, 0, -1];
        this.mess[c] = 0;
        const t = new Set();
        for (const a in TAG) if (on[KI[TAG[a]]][c]) t.add(a);
        if (t.has('electric') && y - this.since[KI.electric][c] >= r.REBUILD) t.add('frame');
        if (t.has('brick') && w.co[c][0] >= 700) t.add('wood');
        if (t.has('brick') && w.co[c][0] < 580) t.add('earth');
        this.tags[c] = t;
      }
    }
    puzzle(d, c, dt, lk) {
      let a = 0;
      for (const [e, v] of d.odd) {
        if (e === 'chaos') a += v * 25 * this.mess[c];
        else if (e === 'trade') a += (v * dt * lk[c]) / 1000;
        else if (this.on[e][c]) a += v * dt;
      }
      return a;
    }
    close(i, c, [nP, nJ]) {
      for (let z = nP[c]; z < nP[c + 1]; z++) if (this.men[i][nJ[z]] > 0) return true;
      return false;
    }
    settle_(d, c, m, was, ready, cause, ref, near, lit, y, dt) {
      const i = d.i;
      let use = was,
        s;
      if (m > 0) {
        this.tool[i][c] = 0;
        if (ready === 0) {
          this.dry[i][c] = 0;
          this.wh[i][c] = 0;
          use = was || m >= 2;
        } else if (was) {
          if (ready === 7) {
            if (!this.dry[i][c]) this.dry[i][c] = y || 1;
            if (y - this.dry[i][c] + dt >= P.SLACK) use = false;
          } else use = false;
          if (!use) (cause = cause || ready), (this.wh[i][c] = ready), (this.wr[i][c] = -1);
        } else if (![7, 8, 14].includes(this.wh[i][c])) (this.wh[i][c] = ready), (this.wr[i][c] = -1);
      } else if (was) {
        if (!this.tool[i][c]) (this.tool[i][c] = y + d.life || -1), (this.wh[i][c] = cause), (this.wr[i][c] = ref);
        if (y >= this.tool[i][c] || ready === 8 || ready === 14) use = false;
      }
      if (m === 0 && (this.had[i][c] || was)) {
        s = { run: 5, book: 6, near: 7, lost: 7 }[judge(0, this.book[i][c], lit[c], this.close(i, c, near), use ? 1 : 0)];
      } else if (m === 0) s = this.st[i][c];
      else s = use ? (this.book[i][c] ? 4 : 3) : 2;
      if (use !== was || (m > 0 && !this.had[i][c])) this.turn(d, c, cause, use);
      if (s !== this.st[i][c]) {
        const o = this.st[i][c];
        if (s >= 5 && o >= 2 && o <= 4) this.gone = [i, c, cause || this.wh[i][c], ref];
        if ((s === 6 || s === 7) && o >= 2 && o <= 5) {
          this.lost_n[i]++;
          if (!cause) (cause = this.wh[i][c]), (ref = this.wr[i][c]);
        }
        if (s === 7 && o === 6) cause = 10;
        this.mark(i, c, s, cause, ref);
      }
    }
    turn(d, c, cause, use, year) {
      const { i } = d,
        r = this.r,
        y = year ?? r.y;
      if (use && !this.on[i][c]) (this.since[i][c] = y), (this.skill[i][c] = P.START[cause] ?? 450), this.have[c].add(d.k);
      if (!use && this.on[i][c]) {
        this.have[c].delete(d.k);
        if (d.hurt && !(d.by && this.on[d.by[0]][c])) {
          const [a, b] = d.hurt;
          if (a) r.setm(c, fl((r.now(c) * (1000 - a)) / 1000));
          r.sett(c, fl((r.tr(c) * (1000 - b)) / 1000));
        }
      }
      this.on[i][c] = use ? 1 : 0;
      if (!this.had[i][c]) (this.had[i][c] = 1), this.known[i]++;
      if (this.first[i] === null && this.men[i][c] > 0) {
        const isN = (e) => typeof e === 'number';
        this.first[i] = [y, c, cause, d.odd.filter(([e]) => !isN(e) || this.on[e][c]).map(([e]) => (isN(e) ? [KEYS[e], y - this.since[e][c]] : [e, 0])), d.aid.filter(([a]) => isN(a) && this.on[a][c]).map(([a]) => KEYS[a])];
        this.world.push([y, i, 0, c, cause, -1, 0]);
      } else if (this.dead[i] && this.men[i][c] > 0) {
        this.dead[i] = false;
        this.world.push([y, i, 2, c, cause, -1, this.book[i][c]]);
      }
    }
    mark(i, c, s, cause, ref, year) {
      this.st[i][c] = s;
      this.ev[i][c] += ch2((year ?? this.r.y) + 4000) + ch(s) + ch(cause) + (cause === 5 || cause === 6 ? ch2(ref + 1) : '');
    }
    snap() {
      for (let i = 0; i < NK; i++) this.count[i].push(this.n_on[i], this.n_men[i], sum(this.book[i]));
    }
    result() {
      return { ev: this.ev, first: this.first, world: this.world, count: this.count.map((a) => a.map(num)), lost: this.lost_n, dial: this.d, seed: this.seed };
    }
  }
  root.HazTech = { Tech, ND, NODES, GIVEN, COAST, COURT, FUTURE, GRADE, grade, KEYS, KI, OLD, LANES, STUFF, SK, DIALS, P, LIT, COPY, WROTE, READ, GO, WIRE, BY, HURT, STATE, CAUSE, SEED, odds, spark, pupils, shake, rot, shelf, judge, whole, hard, meet, pick };
})(typeof window === 'undefined' ? globalThis : window);
