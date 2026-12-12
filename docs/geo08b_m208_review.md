# GEO08B 全球地形圖整合紀錄

2026-12-13，獨立附加工作。以 M208 的 d21b0947ecf998244f37686135b3cafffcdc65bc 為底。使用者提供的 Opus 地圖源自 M170。核對外層壓縮檔與內層 85 個校驗項，另在原 M170 文件和清單上驗證舊修補檔。保留 M208 所有內容與原路線。舊版說明、修補檔、入口建議與測量報告只記錄當時狀態。新結論見 [整合摘要](../evidence/GEO08B-integration-summary.json)。

## 適用範圍

這張圖適合觀察全球山脈和海溝位置、測試地圖接縫及比較大範圍海陸分布。來源是 NOAA NGDC 的 ETOPO1 Ice Surface，經 GFZ ICGEM 生成最高 720 階的球諧網格，由 [Fatiando a Terra](https://github.com/fatiando-data/earth-topography-10arcmin/tree/12acaccdd698fe3b00b56febd8f1a6d1ff775d4c) 提供 10 角分檔案，套件採 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。海岸、冰與湖泊使用 [Natural Earth](https://github.com/nvkelso/natural-earth-vector/tree/ca96624a56bd078437bca8184e78163e5039ad19)。原始來源說明和授權隨累積補充包保存。地形轉成公尺整數，移除重複的東經 180 度一列，保留 1081 × 2160 個格點。三維顯示可以放大起伏，數值讀取不受放大倍率影響。

12 個地標全部通過原本的寬範圍檢查。與 Natural Earth 的海陸分類按面積加權吻合 98.6846%，移位一格降至 98.4578%。原本無法讀取的 GEO08 獨立遮罩已用 2,332,800 格補測，加權吻合 98.4831%。海洋面積、平均深度、體積對原文獻基準偏差分別 −0.327%、+0.463%、+0.134%。這些比率無法代表逐點高程精度。平滑後聖母峰附近只有 5,856 m，局部山峰與海溝已被削弱。不可用來判斷街道高度、地方淹水或海岸線演化。未轉換 EGM2008，未接入水流求解。原始 ETOPO 2022 來源仍為 BLOCKED_NETWORK。

## 修正與驗證

原解析器曾接受非有限經緯度，也接受兩筆合成一行再插入空白行的資料。現逐筆檢查三欄與有限值，限制 ASCII 和解壓長度，拒絕多餘壓縮串流。保留原雜湊、接縫與極點條件。修正前的重現紀錄隨包保存。71 項選定測試通過。兩次整批重算與一次分塊重算產生的 11 個檔案逐一相同。和使用者提供的舊輸出比較，5 個檔案原始位元一致，3 個 zlib 與 2 個 PNG 解碼後相同。摘要差異包含環境與新補做的遮罩檢查。

從同一份已解壓的 126,147,487 位元組 GDF 開始，五組交替試驗的分塊耗時中位比 0.909286，5 組都較快。Python 追蹤的配置峰值由 189,222,940 降到 93,471,064 位元組。只對解析階段成立，整體處理仍保留解壓資料與輸出陣列。用 `--blocked` 啟用。無全程序 RSS 或全球運行速度推算。

離線網頁從原始整數格點取得讀值。以 Chromium 138 軟體繪圖在離線模式測試桌面、手機尺寸和人為損壞 WebP 的副本。每次各 318 點與 Python 相同，6 條橫跨一般地點、兩極與換日線的剖面各 61 點一致。主要檔案檢核失敗時轉用另一份經驗證的 PNG。材質與網格和原參考算法一致。靜止 700 ms 沒有額外繪製，操作能喚醒畫面。未實測實體手機或 Safari。讀圖指南內的概念插畫只用於說明，未提供任何高程。Three.js r128 的 MIT 授權包含在網頁中。

## 重現

在 M34 與累積補充包合併的乾淨目錄執行，保留原始輸出。原 GEO08B 檔案由補充包內的 `evidence/geo08b_raw/integration/originals` 優先提供，其餘取自合併目錄。舊提案與 M170 清單不可覆蓋現行入口。公開樹只含程式、模板和摘要。材料、對照圖、瀏覽器測試紀錄與第三方資料隨包保存。

```sh
export PYTHONPATH=.:tests PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
python -m tools.experiment_geo08b_real_dem --out ../map1
python -m tools.experiment_geo08b_real_dem --out ../map2
python -m tools.experiment_geo08b_real_dem --blocked --out ../map3
python -m tools.experiment_geo08b_blocks
python -m tools.geo08b_offline ../Dynamic_Earth_Globe.html
python -m tools.check_geo08b_offline ../Dynamic_Earth_Globe.html evidence/geo08b_raw/output ../shots
```

瀏覽器測試需 Playwright，可用 CHROME 指向本機 Chromium。初始系統啟動器未附二進位檔，改用 @sparticuz/chromium 138.0.2。檢查腳本改成由測試端輪詢載入狀態，保留頁面的離線內容安全設定。
