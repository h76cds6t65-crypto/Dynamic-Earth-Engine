# 第三方資料與程式

| 來源 | 用在哪 | 授權 | 取得方式 |
|---|---|---|---|
| Natural Earth 1:10m 陸地、小島、湖泊、河流，1:50m 冰川 | 海岸、湖、河、縣的陸地範圍 | 公有領域 | `raw.githubusercontent.com/nvkelso/natural-earth-vector` 的 geojson |
| Natural Earth 地貌暈渲 `shadedrelief.jpg` | 明暗 | 公有領域，套件檔案為 MIT | PyPI `basemap_data 2.0.0` |
| NASA Blue Marble Next Generation `bmng.jpg` | 地表與海洋顏色 | NASA 影像，可自由使用，請註明來源；套件檔案為 MIT | 同上 |
| ETOPO1，NOAA NGDC，DOI 10.7289/V5C8276M | 高程與海深 | 公有領域；10 角分整理版由 Fatiando a Terra 以 CC BY 4.0 提供，**要標示** | `fatiando-data/earth-topography-10arcmin` |
| 鄰近恆星的位置和距離 | 星圖 | 事實資料，自行整理。20 光年內距離參考 Wikipedia「List of nearest stars」 | `generators/starlist.py` |
| HYG v4.1 星表 | 只拿來核對，**沒有收錄** | CC BY-SA 4.0 | 不在包內 |
| 漢典書法字形：甲骨文、金文、隸書，經 `zhouyongh/hanzi-glyphs-svg`（`0760adb`）整理 | `ancient.json` 的 `o`、`b`、`c`，283 字次，逐件有著錄號或器名 | 漢典以 **CC0 1.0** 貢獻，但聲明「不及第三方依法享有之權利」，底本列有《金文編》《新甲骨文編》等書。**公開發行前請再確認** | GitHub；條款 `zdic.net/terms` |
| 開元小篆，`frankslin/kaiyuan-small-seal-font` | `ancient.json` 的 `s`，148 字，描自清陳昌治本《說文解字》 | **SIL OFL 1.1**，全文在 `page/glyph-sources.txt`，散布時要一起附上 | GitHub |
| Oracular 字型，Copyright (c) Peichao, Qin, 2023 | 只用在 `generators/ancient-clean.json` | **SIL OFL 1.1**，見 `generators/oracular-OFL.txt` | npm 套件 `dsh-plugin-zhenren` 內附 |
| Baxter & Sagart 上古音構擬，2015-10-13 版 | `han.json` 的 `oc`、`verse.json` 的 `h.oc` 和 `real` | 作者公開的資料表，沒看到授權條款，**請標示作者與書名** | `sites.lsa.umich.edu/ocbaxtersagart`，文字檔取自 `yawnoc/baxter-sagart-old-chinese` |
| HYDE 3.2，Klein Goldewijk 等，2017 | `culture.json` 的 `pi`；四大區總人口在 `generators/hyde_pop.csv` | 取自 Our World in Data 的公開資料庫，該站的整理以 CC BY 發布；HYDE 原始資料的授權頁沒有查到條款，**公開發行前請確認**，並標示作者 | `owid/owid-datasets`，「Land Use Data - HYDE (2017)」 |
| WikiHan | `han.json` 的 `mc`、`d`；`lore.json` 裡同音字的讀音；`verse.json` 的 `h` 和 `real` | CC0 1.0 | `cmu-llab/wikihan` |
| hanzi-writer-data 2.0.1（取自 Make Me a Hanzi） | 光字、以及沒有古文字的 9 個字的筆順骨架，取 173 字、座標縮小取整 | **Arphic Public License**，散布時要附上授權全文，見 `page/strokes-license.txt` | npm |
| USGS 地震目錄（ANSS ComCat），1973 年以後六級以上 | `generators/haz_src/usgs_m6.csv`；`haz_world.json` 的 `cell`，`disaster.json` 的 `q8`、`eq` | 美國政府資料，公有領域 | `datasets/earthquakes` 的整理檔，只取編號是 `us`、`usp` 開頭的。那個整理檔本身是 CC BY-SA 4.0，因為含有 ISC-GEM 的早年紀錄；**那些紀錄沒有收錄**，只拿來核對 |
| PB2002 板塊邊界，Bird（2003） | `generators/haz_src/plates.csv` | **ODC-By 1.0，要標示** | `fraxen/tectonicplates` |
| IBTrACS v04r01 颱風路徑，NOAA NCEI，DOI 10.25921/82ty-9e16 | `generators/haz_src/storms.csv`；`haz_world.json` 的 `trk`，`disaster.json` 的 `ts8`、`trk` | NOAA 公開資料；套件檔案為 MIT | PyPI `huracanpy 1.5.0` 內附的 JTWC 子集 |
| 59 座火山的名字、座標、最大噴發等級 | `generators/hazard.py`；`disaster.json` 的 `vol` | 事實資料，自行整理 | Smithsonian GVP 的資料庫只准非商業使用，**沒有收錄**，只拿來核對 |
| 真實災害的年份、規模、水高、死亡人數，朝代壽命 | `src/history_cases.py`、`generators/history_compare.*` | 事實數字，自行整理，沒有複製表格或文字 | 逐筆出處寫在 `history_cases.py` 的 `SRC`；人口密度、災區大小是自己估的 |
| 發明的年份、失傳的例子、手抄本剩下的比例、太平洋十個島的人口和工具種數 | `src/tech_tree.py` 的年份、`src/tech_history.py` | 事實數字，自行整理，沒有複製表格或文字 | 出處寫在 `tech_history.py` 的 `SRC`；沒列出處的年份照一般說法填，可能差一兩百年 |
| 材料的產地 | `generators/ore.py` | 自己手寫的大概範圍 | 沒有用礦產資料庫 |
| 上古音表、方言表、四大區人口（同上面三列） | `page/sim_data.json` | 和原本的來源相同，**要一起標示** | 規則台重算時要用，只留用得到的字 |
| ETOPO1 高程，NOAA，10 角分版，Fatiando a Terra 整理 | `page/relief.json`：573 縣各 9×15 格的高程小圖，給「走進這塊地」用，由 `tools/relief.py` 產生。`page/way.json`、`page/hard.webp`：664 條路的走法和每一格走起來多費力，由 `tools/way.py` 產生 | CC BY 4.0，**要標示** | Fatiando a Terra 資料庫的 `etopo1-10arcmin` |
| CRU CL 2.0，New, Lister, Hulme, Makin 2002：1961 到 1990 年的月平均氣溫、下雨日數、結霜日數，十角分 | `page/climate.json` 的 `t`、`f`，`page/clim.webp`；雨量細分時的權重 | 東英吉利大學 CRU 公開提供，資料由 Mark New 持有，**使用要註明上面那篇論文；商業使用請先問 CRU** | GitHub `dondealban/getcrucldata` 裡轉好的 GeoTIFF |
| GPCP 2.3 月降水長期平均，NOAA PSL | `page/climate.json` 的 `p`，`page/clim.webp` | NOAA 公開資料，請註明 | GitHub 上的整理檔 |
| Temperature 12k，Kaufman 等 2020 | `page/climate.json` 的 `c`，前 4000 到 1850 年 | **CC BY 4.0，要標示** | GitHub `nickmckay/Temperature12k` |
| PAGES 2k 2019 全球氣溫 | 同上，1 到 1850 年的起伏 | CC BY 4.0，**要標示** | GitHub 上的整理檔 |
| HadCRUT5，英國氣象局與 CRU | 同上，1850 到 2020 年 | 英國開放政府授權 v3，**要標示** | GitHub 上的整理檔 |
| three.js 0.170.0 | 只在生成建築圖時使用，頁面不載入 | MIT | npm |
| LXGW WenKai TC、Noto Sans、Noto Sans TC、Noto Serif TC、Cactus Classical Serif、Chocolate Classical Sans、WDXL Lubrifont TC | 頁面與介面字型，由 Google Fonts 載入 | SIL OFL 1.1 | 不在包內 |

`basemap_data` 套件裡的 GSHHG 海岸線和 `lsmask` 屬於 LGPL，這個包沒有使用，也沒有收錄。

建議的標示文字：

> 氣候：CRU CL 2.0（New 等 2002）、GPCP（NOAA）、Temperature 12k（Kaufman 等 2020，CC BY 4.0）、PAGES 2k（2019，CC BY 4.0）、HadCRUT5（英國氣象局，OGL v3）。地形與海岸：Natural Earth。地表影像：NASA Blue Marble。高程：ETOPO1（NOAA），Fatiando a Terra 整理，CC BY 4.0。國界與數值為合成示範。古文字：漢典、開元小篆。古音：Baxter & Sagart（2014）。方言：WikiHan。歷史人口：HYDE 3.2（Klein Goldewijk 等，2017）。地震：USGS。颱風：NOAA IBTrACS。板塊邊界：Bird（2003）PB2002，ODC-By。

建築、樹、船、太空設施、行星圓盤、雲、人像、像框、介面邊框、五套自創字母、六張圖案和十種畫法都由包內程式生成，沒有使用遊戲或其他外部素材。

`packs/` 五套示範文字的授權欄寫「由專案擁有者決定」，散布前請填好。之後收進來的自創文字，授權跟著各自的 `license` 欄，要逐套列進這張表；那一欄是作者自己填的，沒有查證。

包內新檔案的授權由使用者決定，見 `HANDOFF.md` 第 3 點。
