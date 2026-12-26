# 生成程式

重跑一次約三十五分鐘，建築圖另需約二十分鐘。種子固定，從包裡的資料重跑任何一步，結果都相同。建築圖重算可能有肉眼看不出的細微差異。

## 資料

在這個資料夾放好：

- `bm/`：解開 PyPI 的 `basemap_data-2.0.0-py3-none-any.whl`
- `topo10.nc`：`fatiando-data/earth-topography-10arcmin` 發布檔，SHA256 `e45628a3f559ec600a4003587a2b575402d22986651ee48806930aa909af4cf6`
- `ne_10m_land`、`ne_10m_minor_islands`、`ne_10m_lakes`、`ne_10m_rivers_lake_centerlines`、`ne_50m_glaciated_areas` 五個 `.geojson`

Python 套件：numpy、scipy、opencv-python-headless、netCDF4、rapidfuzz、fonttools、pillow；`CLEAN=1` 另要 brotli。

## 地圖

```sh
mkdir -p out && gcc -O3 -march=native -o erode erode.c -lm
python tex.py        # 真實地球貼圖
python geoworld.py   # 縣、國、河、商路、森林
python valley.py     # 示範河谷
python stars.py      # 恆星圖
python assemble.py   # 雲、行星、港口，組成 world.json
python history.py    # 技術、勢力、聚落位置、道路、森林，寫 history.json
python han.py        # 只看不寫：印出 18 個字的音變，和八種方言比對
export PAGE=../page/ && rm -f ../page/turn.json ../page/econ.json ../page/disaster.json
export NOTURN=1                          # 先假設沒有人換字
python world_prep.py reset               # 疆域和技術的年份先改回原本寫好的
NOECON=1 python culture.py               # 口語與文字史，還沒有經濟；寫 culture.json 和 han.json
python world_prep.py                     # 人口、路、技術、危險的地方整理成 haz_world.json
CTRL=1 node disaster.mjs                 # 七千年的大災和科技，連四組對照約一分半，寫 disaster.json、tech.json，也改 history.json 的疆域和技術年份
#   CTRL=1 python disaster.py 結果相同，但科技樹有兩百多格，要二十多分鐘
NOECON=1 python culture.py               # 人口的底有了，再跑一次
NOECON=1 python ledger.py                # 往來、記帳、文字的年份，寫 ledger.json，並改寫 history.json
python econ.py                           # 經濟第一遍，約一分鐘，寫 econ.json
python culture.py                        # 人口變了，也有人搬來改口
SHUFFLE=1 python ledger.py               # 對照：把往來打亂，寫 ledger_control.json
python ledger.py
NOWAR=1 python econ.py; NOLEAGUE=1 python econ.py; NOPULL=1 python econ.py; NODZ=1 python econ.py    # 四組對照，寫 econ_control.json
python econ.py                           # 經濟第二遍：寫字的年份變了
python culture.py
FIRST=1 python lore.py                   # 信仰先跑一遍，換文字要看經書從哪裡來
unset NOTURN
NOLEAGUE=1 python turn.py; NOWAR=1 python turn.py    # 對照，寫 turn_control.json
python turn.py                           # 整套換文字和各地寫法，寫 turn.json
python culture.py                        # 換了字，拼法重新定
FIRST=1 python lore.py                   # 傳說第一遍：給下一步的圖像看
python imagery.py                        # 圖像史，寫 images.json
python lore.py                           # 傳說第二遍：補上文化
python marks.py                          # 部落、徽記、最早的地名
python verse.py                          # 九首詩
bash ../port/mk.sh /tmp/sim_mods.js && node ../port/fix.mjs /tmp/sim_mods.js ../page    # 帳、錢、口語互相影響，反覆跑到不再變，約五到十分鐘
bash build.sh ../page                    # 規則台要的檔：sim.js、sim_data.json、dials.json、store.js
node ../port/chain.mjs /tmp/sim_mods.js ../page all   # 用預設的數字重算九步，全部要「相同」
python check_pace.py                     # 核對人越多變得越快、有上限，約兩分鐘
python check_culture.py                  # 核對可重現、隔離與接觸、文字和口語分開
python check_lore.py                     # 變得夠不夠慢；加 NOLANG=1 是口語從來不變的對照
python check_tales.py                    # 以下都是頁面和生成程式比對。先在 page/ 開 http.server，網址用 URL 指定
python check_voice.py                    # 換文字、詩、口音
python check_econ.py                     # 經濟、聯盟、人口、改口
python check_disaster.py                 # 天災：兩份規則、人口、買賣、疆域、朝代、說明文字
node check_engine.mjs                    # 天災機制：網頁版和 Python 版
python check_tech.py                     # 科技：每縣每格的狀態、每一次學會和忘掉、說明文字
node check_tech.mjs                      # 科技機制：網頁版和 Python 版
node tech_compare.mjs ../page/haz_world.json 1 64 /tmp/a.jsonl && node tech_compare.mjs sum tech_compare.json /tmp/a.jsonl   # 選做，約十五分鐘：和真實的年份比
node history_compare.mjs ../page/haz_world.json 40 history_compare.json   # 選做，約兩分鐘：和真實的次數、朝代壽命比
PAGE=../page/ python check_ledger.py     # 頁面和 ledger.json 比對，網址用 URL 指定
PAGE=../page/ python check_marks.py      # 頁面和 marks.json 比對，網址用 URL 指定
python combine_packs.py ../packs ../page/packs.json   # 檢查文字包，合成頁面用的檔
python parity.py ../page/rules.js       # Python 和 JavaScript 兩份規則逐字比對，要有 node
python strokes.py    # 選做：重取筆順骨架，要先 npm install hanzi-writer-data@2.0.1
```

`ledger.py` 每次都從 `base_writing.json` 記的年份重新算，所以重跑幾次結果都一樣。改了 `history.py` 之後，先跑一次 `SNAP=1 PAGE=../page/ python ledger.py` 把新的起點存下來。`BASE=1` 會把 `history.json` 還原成起點。

從頭重跑時，先把舊的 `turn.json` 刪掉，不然 `NOTURN=1` 以外的步驟會讀到上一次的結果。`scr.py` 是「這裡這年用哪套字」的唯一入口，沒有 `turn.json` 時就當作沒有人換過字。危險圖 `hazard.json` 已經附上，不用重做。要重做：先放好上面的 `bm/`、`topo10.nc` 和河流檔，跑 `python raster.py`（從縣界還原每一格屬於哪一縣），再跑 `PAGE=../page/ python hazard.py`。`haz_src/check_isc.csv` 沒有附，有的話會多印一段核對。

`disaster.py` 的條件不含經濟和口語，所以排在最前面。`CFG=檔名` 用自己的數字，格式見 `DISASTER_RULES.md`；`SEED2=數字` 換種子。`NODZ=1` 可以讓其他程式當作沒有天災，疆域也用 `base_own.json` 原本的。

規則台：`RULES=規則檔 python 任何一支產生器.py` 就會用改過的數字，格式見 `RULE_DESK.md`。每一個能改的數字，名字和範圍寫在 `spec.py`，預設值寫在規則模組和 `dials_candidate.py`。`store.src.js` 是 `page/store.js` 的原始檔，`build.sh` 會把資料的雜湊填進去，資料換了，瀏覽器裡存的舊結果就不再用。

`fast.py` 是最重的幾段運算，`port/fast.js` 是網頁版。

`ore.py` 是哪一縣有什麼材料：金屬照 `econ.py` 原本抽出來的礦（`ore_econ.json`），銅、錫另外補上幾條真實的礦帶，其餘照真實產地手寫大概的範圍。`base_tech.json` 是原本寫好的技術年份，加上 `W`：文字開始的年份，已經和帳目對到一致。

`econ.py` 只看祖上的語系，所以可以排在口語前面。`culture.py` 加 `STAY=war` 是征服的人不搬來，`STAY=move` 是誰都不搬。`turn.py` 加 `TECH=300` 是學校晚三百年的對照，`DRY=1` 只印不寫。`poems.py` 是九首詩，`words.py` 查某縣某年怎麼叫某樣東西。

考古字形要先把兩個來源庫放到同一個資料夾，再跑：

```sh
SRC=來源資料夾/ OUT=../page/ancient.json python ancient.py
CLEAN=1 ORAC=orac.woff2 SRC=來源資料夾/ OUT=ancient-clean.json python ancient.py   # 只用授權沒有疑問的來源
```

`hyde_pop.csv` 是四大區的歷史人口，`culture.py` 會讀。

`check_images.py` 用瀏覽器打開 `http://127.0.0.1:8765/index.html`，和 `imagery.py` 逐縣逐版比對。先在 `../page/` 開 `python3 -m http.server 8765`，再跑 `PAGE=../page/ python check_images.py`，要有 playwright。

`need.json` 是地圖用到的字，`ancient_sel.json` 是每個字對到來源庫的哪些檔案，`han_src/` 是只留這些字、諧音字、傳說裡會同音的字和詩裡用字的上古音和方言表。

把 `world.json`、`history.json` 和 `out/*.webp` 複製到 `../page/`，再跑 `python check_in_cell.py` 確認沒有房子出格。

`python starlist.py hygdata_v41.csv` 可以拿 HYG 星表核對恆星位置，只印出差異。

## 建築

```sh
cd sprites && npm install
pip install playwright && playwright install chromium
python3 -m http.server 8767 &
python render.py     # 用無頭 Chrome 逐一算圖，存到 png/
python pack.py       # 裁邊、排成圖集，寫到 ../../page/
```

`render.py 名稱` 可以只重算開頭相符的模型，例如 `render.py 0/1 t3`；開頭的 `0/2`、`1/2` 可以分兩份同時跑。`base.js` 是各地域的房屋和主體建築，`eras.js` 是八個時代的組合。要加時代，在 `settle()` 加一個分支，再到 `app.js` 的 `LOOK` 和 `lookAt()` 加條件。
