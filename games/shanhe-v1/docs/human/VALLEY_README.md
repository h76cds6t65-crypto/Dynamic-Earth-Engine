# 河谷一年

Dynamic Earth Engine 的玩法候選，電腦版，2026-12-24。狀態 `PROPOSED`，尚未接上引擎，也沒有通過任何正式驗收。

兩個村子共用一條河。三季、36 旬，選一個人，或自己創建一個人，過完這一年。人物是 3D 的，身體和臉由 DNA 捏出來。可以交朋友、成家、懷孕生子、打聽祕密、要挾人，也會被自己的壓力壓垮。重複的事可以交給別人辦。

**最新：第一人稱。** 在「天下」走進任何一塊地，按 V 就從自己的眼睛看，再按一次回到背後。滾輪往前推到底也會進去。怕暈就按 P 暫停，把「走路的晃動」關掉，或把看的範圍調窄、調寬。

**親手做：** 在「天下」走進任何一塊地，鏡頭就跟在背後。WASD 走，滑鼠轉頭，左鍵按住舉起、放開揮，右鍵擋，E 拿東西或上馬，1 到 4 換手上的東西，V 換第一人稱，Shift 跑，P 暫停，Esc 回到用點的。不熟的話不用管方向，預設會自動幫你對好；想自己來就按 T。

**職業：** 「天下」右邊最上面，按「選一個目標」。先看目標，再看五個時代怎麼叫它。接下來以後按「親手做一班」。可以同時接好幾種。想換時代，按「換一張」。

**「誰說了算」：** 開始畫面按「誰說了算」。七種社會，從三個位子的遊群到十一個位子的工業國家。點一個位子，可以裁掉、分出去、合併、換人、換選人的方法；按之前先看到誰點頭、哪件事會做不完。皇帝一句話就能裁，別的社會要有人同意，出過事比較容易。

**一件事占好幾塊地：** 在「天下」的清單最下面。船隊、進香、大會戰、水災。想看船隊拉開四十公里，按「換一張」，一格選 5 公里，再選「船隊長途」，用「卸好的先走」和「照原來的走」。

**「天下」：** 開始畫面按「天下」。一張立體的地圖，點一格，就走進一塊和它一樣大的 3D 場景：村裡的節慶、山上的祭祀、海上的船隊、兩千八百人的戰場，或只是去走走。離開以後場景會整個刪掉，只留下發生過的事。不想去也可以交給別人辦。

**玩法「一輩子」：** 開始畫面按黃色的「活一輩子」。選狩獵採集、山林部落、農耕、游牧或城鎮，選時代（早期農村到現代，共五個）和家裡的階級，從出生過到老，走了以後由家裡的人接著過。山林部落的孩子活過最危險的幾年，會在額頭刺上平安紋。

**想直接看婚姻：** 在「活一輩子」選好人家，按「從十八歲說親開始」。地主要走十四步，佃農五步還要先問主家，奴婢由主人配。按「別的人家怎麼成家」可以比較同一個時代的所有人家。越晚的時代越晚成家。

**想看孩子怎麼長大：** 開始畫面會寫這樣的家裡一天怎麼過。進去以後按「同一個年紀，別的孩子在做什麼」，可以換時代、年紀、性別比較。

**有一件事刻意和史實不同：** 任何時代，滿十八歲才成家、懷孕。古人其實更早，畫面上有寫。

想在河谷裡直接看出生：開始畫面選「創建自己的人物」，在「處境」選已經成家、快生了，約四旬後就會陣痛。同一頁可以選時代，也可以關掉因生產過世。

**先說一聲：** 預設是古代，難產、產後過世和嬰兒夭折都會照史料的程度發生，玩家自己的人物也可能過世。

## 直接玩

用電腦的瀏覽器打開 `河谷一年.html`（Chrome、Edge 皆可）。不用安裝。沒有網路也能玩，只是標題字體會換成系統字。

- 需要支援 WebGL2 的顯示卡或內顯。開不起來時會自動改用平面人像和平面地圖，玩法一樣。
- 視窗至少 1000 寬才是電腦版畫面。更窄會變成單欄。
- 進度存在這個瀏覽器裡，也可以在「歷程」複製存檔代碼。

| 操作 | 按鍵 |
|---|---|
| 過一旬／快轉到有事 | 空白鍵／Shift＋空白鍵 |
| 右邊五頁 | 1 至 5 |
| 選事件選項 | 1、2、3… |
| 一輩子：過一年／快轉到有事 | 空白鍵／F |
| 看自己／看所有按鍵 | C／? |
| 天下：走進去／離開／暫停／換鏡頭／過一天 | Enter／Esc／空白鍵／C／N |
| 自己走的時候：第一人稱／第三人稱 | V，或滾輪 |
| 移動、縮放、看全圖 | WASD 或拖曳；滾輪；0 |
| 看說明 | 滑鼠停在人、數字、操作上 |
| 直接選要做的事 | 在人或村子上按右鍵 |

## 給 GPT 的閱讀順序

1. 這一頁。
2. `docs/DEE_gameplay_spec_v0.13.md`：玩法規格。親手操縱（第三人稱、第一人稱）在 4.30 節，職業 4.31，占好幾塊地的大事在 4.28 節，「誰說了算」4.29，「天下」4.27，「一輩子」4.22，婚姻 4.23，動作 4.24，長大 4.25，現代與成家年齡 4.26，開場提示詞在附錄 C。
3. `docs/tile_scene.md`：地塊場景的入口怎麼運作、怎麼加新的場合和占好幾塊地的大事、接引擎時換掉哪裡。
4. `docs/valley_review.md`：跑過什麼、出過什麼錯、還缺什麼。
5. `src/hand_candidate.py`、`src/work_candidate.py`、`src/span_candidate.py`、`src/polity_candidate.py`、`src/tile_candidate.py`、`src/valley_candidate.py`、`src/life_candidate.py`、`src/saga_candidate.py`、`src/wed_candidate.py`、`src/grow_candidate.py`：遊戲規則以這十個檔為準。
6. `docs/birth_history.md`、`docs/life_history.md`、`docs/marriage_history.md`、`docs/growth_history.md`、`docs/polity_history.md`、`docs/work_history.md`：生產、夭折、紋面、婚姻、長大、各社會風俗、權力結構與改制、職業的依據，目標範圍與算出來的結果。
7. `docs/CREDITS.md`：用了誰的東西。

## 檔案

| 位置 | 內容 |
|---|---|
| `src/valley_candidate.py` | 遊戲核心，只用 Python 標準函式庫，全整數，可重播 |
| `src/life_candidate.py` | 時代、懷孕、生產、難產、過世、新生兒、生平、創建人物 |
| `src/saga_candidate.py` | 一輩子：社會、時代、階級、從出生到老、接續 |
| `src/wed_candidate.py` | 一輩子的婚姻：說親、聘禮、成禮、婚後、分開、守寡 |
| `src/grow_candidate.py` | 一輩子的長大：一天的時數、身高、認字 |
| `src/tile_candidate.py` | 天下：地形、進場、四種場合、離場、收據 |
| `src/hand_candidate.py` | 親手操縱：一秒二十拍的移動、揮、擋、馬、箭、做活的步驟 |
| `src/work_candidate.py` | 職業：目標、每天的變化、兼好幾種、一班有哪些步驟 |
| `src/span_candidate.py` | 天下裡占好幾塊地的大事：路線、脫隊、會戰、水災 |
| `src/polity_candidate.py` | 誰說了算：位子、工作量、權、危機、表決、改制 |
| `src/genome_candidate.py` | DNA |
| `web/core.js`、`life.js` | 同一套規則的 JavaScript 版，瀏覽器跑的是它 |
| `web/saga_core.js`、`saga.js`、`saga_looks.js` | 一輩子：JavaScript 規則、畫面、各社會的衣服與背景 |
| `web/wed_core.js`、`saga_wed.js` | 婚姻：JavaScript 規則、婚事與婚後的畫面、婚服 |
| `web/grow_core.js`、`saga_scene.js` | 長大的 JavaScript 規則；婚事與每一年的排演 |
| `web/tile_core.js`、`tile.js`、`tile_looks.js` | 天下：JavaScript 規則、畫面、隊伍穿什麼 |
| `web/hand_core.js`、`hand.js` | 親手操縱：JavaScript 規則；鍵盤、滑鼠、手指和畫面上的準心 |
| `web/work_core.js`、`craft.js` | 職業：JavaScript 規則；選目標、進度、成績 |
| `web/span_core.js`、`big.js` | 占好幾塊地的大事：JavaScript 規則、地圖和面板 |
| `web/polity_core.js`、`polity.js` | 誰說了算：JavaScript 規則、畫面、點擊引導 |
| `web/folk.js` | 創建人物、孕期、備產、生產、過世、新生兒與生平的畫面 |
| `web/desk.js` | 電腦版外殼：資源列、清單、名牌、停留說明、右鍵選單、快捷鍵 |
| `web/ui.js`、`page.html` | 視窗內容、事件、引導、版型 |
| `web/body3d/` | 3D 原始碼。`base` 身體與姿勢、`face` 臉、`hair` 頭髮、`cloth` 衣服、`person` 組裝、`baby` 新生兒、`props` 產房與送別的擺設、`wear` 蓋頭與花冠、`wedprops` 婚禮的東西、`move` 動作、`crowd` 賓客、`sets` 場景、`tools` 手上的工具、`stage` 舞台、`world` 河谷；`atlas` 天下的沙盤、`tile` 一塊地的場景、`terra` 天地水樹草、`folk` 人海、`tileset` 房子和船、`span` 路線、水災、神廟、營地、`hand` 第三人稱的手、鏡頭、對手和做活的東西 |
| `web/body3d.min.js`、`body.bin` | 打包好的 3D 程式與人體底模 |
| `web/cast.js` | 誰站上舞台、大頭照快取 |
| `web/portrait.js`、`map.js` | 沒有 3D 時用的平面人像與地圖 |
| `content/saga/base.json`、`events.json`、`wed.json`、`grow.json` | 社會與每一歲的危險、245 件事、19 種成家的做法、64 種人家的孩子一天怎麼過。由 `tools/saga_base.py`、`saga_events.py`、`saga_wed.py`、`saga_grow.py` 產生，不要直接改 |
| `content/saga/alive.json`、`wedstat.json` | 畫面上的存活點與成家年紀。由 `tests/lives.js`、`tests/weds.js` 產生 |
| `content/tile/tile.json` | 天下的地形參數、村子、四種場合和四種大事的段落與選項、兵種、痕跡、文字 |
| `content/hand/hand.json` | 工具、對手、動物、搬的東西。由 `tools/hand_content.py` 產生 |
| `content/work/work.json` | 十三個目標、五個時代的名字和工具、互相幫忙或打架的組合、文字。由 `tools/work_content.py` 產生 |
| `content/polity/polity.json` | 七種社會的位子、選人方法、危機、換社會的條件、文字。由 `tools/polity_content.py` 產生，不要直接改 |
| `content/valley/world.json` | 人物、村子、工程、政策、特徵與平衡數字 |
| `content/valley/bonds.json` | 對人做的事、習慣、關係、職務 |
| `content/valley/events.json` | 事件、選項、效果、各身分的目標 |
| `content/valley/life.json` | 時代、工具、出生、死因與創建人物的數字和文字 |
| `content/valley/looks.json` | 髮型與衣服 |
| `content/valley/guides.json`、`text.zh-Hant.json` | 點擊引導、原因碼與紀錄文字 |
| `tests/`、`tools/` | 測試與打包 |

## 跑測試

在這個資料夾，或把檔案疊到含有 `src/` 的引擎分支根目錄後執行。不會蓋掉分支裡既有的檔案。

```bash
python3 -m unittest tests.test_valley tests.test_life   # 81 項；兩核心比對需要 Node.js
python3 -m unittest tests.test_saga tests.test_wed tests.test_grow   # 一輩子，81 項，約 2 分鐘
python3 -m tests.fuzz_saga 60 220 | node tests/check_saga.js   # 一輩子的兩核心比對
node tests/lives.js 1000                          # 一輩子的死亡率和史料比對，約 30 分鐘
node tests/weds.js 600                            # 各種人家幾歲成家、聘禮、分開，約 30 分鐘
node tests/grows.js 120                           # 各種人家的孩子長多高、認得幾個字，約 5 分鐘
python3 -m unittest tests.test_tile                # 天下，26 項，約半分鐘
python3 -m tests.fuzz_tile 60 200 | node tests/check_tile.js   # 天下的兩核心比對，bad 要是 0
python3 -m tests.tile_ui "$PWD/河谷一年.html"      # 天下的畫面，約 12 分鐘。可加 flat、scene、mem、size 分開跑
python3 -m unittest tests.test_hand tests.test_work    # 親手操縱、職業，37 項，約 1 分半
python3 -m tests.fuzz_hand 60 160 | node tests/check_tile.js   # 親手操縱和職業的兩核心比對，bad 要是 0
python3 -m tests.bots                              # 機器人把十三種活各親手做一次
python3 -m tests.work_rates                        # 每一種職業做得到的比例，約 5 分鐘
python3 -m tests.hand_ui "$PWD/河谷一年.html" work  # 畫面。另外有 shift、war、keys、view（第一人稱）、phone、old
python3 -m unittest tests.test_span tests.test_polity   # 占好幾塊地的大事、誰說了算，54 項，約 1 分鐘
python3 -m tests.fuzz_polity 160 90 | node tests/check_polity.js   # 誰說了算的兩核心比對，bad 要是 0
python3 -m tests.rule_ui "$PWD/河谷一年.html" flat  # 兩個新玩法的畫面。另外有 link、size、rule、voyage、front、flood、pilgrim
python3 -m tests.saga_ui "$PWD/河谷一年.html"      # 一輩子的畫面，需要 playwright
python3 -m tests.wed_ui "$PWD/河谷一年.html"       # 婚姻的畫面，十七種人家各走一遍
python3 -m tests.grow_ui "$PWD/河谷一年.html"      # 長大的畫面、每一種活動的 3D 場面
python3 -m tests.rates 40000                      # 四個時代的母子死亡率，約 1 分鐘
python3 -m tools.build_web 河谷一年.html           # 重新打包

# 較長的隨機比對
python3 -m tests.fuzz_valley 120 260 > /tmp/fuzz.json
node tests/check_core.js < /tmp/fuzz.json          # bad 要是 0

# 以下需要 playwright 與 chromium
python3 -m tests.bot_guides                        # 機器人只點亮起來的地方，玩完一年
python3 -m tests.desk_ui                           # 滑鼠、右鍵、快捷鍵、創建人物、生產、過世、七種視窗大小
python3 -m tests.smoke_3d                          # 每個人、每種 3D 場面；沒有顯示卡約 10 分鐘，可加 people、birth、era、event 分開跑
```

改 3D 程式：

```bash
cd web/body3d && npm install && npm run build      # 產生 ../body3d.min.js
python3 -m tools.build_body <MakeHuman 的 data 資料夾>   # 只有要重做底模才需要
```

## 改程式時要守的事

- 改 `src/valley_candidate.py` 就要同步改 `web/core.js`，改 `src/life_candidate.py` 就要同步改 `web/life.js`，改 `src/saga_candidate.py`、`src/wed_candidate.py`、`src/grow_candidate.py` 就要同步改 `web/saga_core.js`、`web/wed_core.js`、`web/grow_core.js`，改 `src/tile_candidate.py` 就要同步改 `web/tile_core.js`，改 `src/span_candidate.py` 就要同步改 `web/span_core.js`，改 `src/polity_candidate.py` 就要同步改 `web/polity_core.js`，改 `src/hand_candidate.py` 就要同步改 `web/hand_core.js`，改 `src/work_candidate.py` 就要同步改 `web/work_core.js`，再跑兩邊比對。比對只抓得到兩邊不同，抓不到兩邊一起寫錯，所以新規則要另外寫測試。
- 天下：場景裡的東西不准存進世界。離開只能多一筆收據，人和東西要對得上，3D 要全部拆掉。
- 職業：主鍵是目標，不是名字。不要做成升級階梯。加職業先寫一句和別人不同的目標。
- 親手操縱：所有結果都要從一拍一拍的輸入算出來，畫面不可以自己加傷害、加分數或移動人。
- 誰說了算：不要做成升級階梯，也不要用劇情硬改。要改就改工作量、人手、選人方法和誰點頭。
- 新樣式不要用已經有的類別名稱。六個畫面共用一份 CSS。
- 所有改動只走 `do()` 與 `step()`，資源只用 `move()` 搬。
- 畫面、引導與委託的決定，只能用角色知道的事。畫面只讀 `view()` 與 `acts()`。
- 未成年人物不進入感情、婚姻、權謀與職務，永遠穿著完整衣物。成家、懷孕、上戰場、出海、當官一律滿十八歲，典妻與搶親也只發生在大人身上。童養媳只寫在說明文字裡。
- 平衡數字放在 `world.json`、`bonds.json` 與 `life.json`，改了要重跑 `Lives` 三個測試。

## 來源與授權

程式、內容與文件由 Claude（Anthropic 的模型）應專案擁有者要求製作。授權與來源登記還沒決定，請先問擁有者，再放進公開倉庫。人體底模與第三方程式見 `docs/CREDITS.md`。沒有使用其他遊戲的名稱、數值、圖像或文字。
