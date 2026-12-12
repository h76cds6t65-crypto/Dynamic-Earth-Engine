# M198 第九批整合驗收

合成資料由 8 個獨立 M172 世界、16 次提交、112 個階段、24 份快照組成。每次輸出 3 個時刻各 3 個視窗，包含全域、裁切與全空視窗。5×5 使用獨立分數面積檢查，64×64 對照既有分軸計算及原生庫存和身分。共 9 項錯誤請求被拒絕。三份驗收輸出相同，地圖和時間軸的規範化 JSON 皆逐位元相等，資料庫保持原樣。8 項選定測試含 2 項新測試，另有 M197 全模組掃描結果與歷史失敗。

## 同工作量直接比較

所有量測均在同一 Linux x86_64、CPython 3.12.16 執行，屬暖機後單機觀察。每側每次 9 個 64×64 視窗，地圖 1,352,506 bytes、時間軸 96,781 bytes。參考使用 M186 分軸計算加原生 JSON 與 M195 快速時間軸。候選用 M190 稀疏區間、M193 平鋪編碼，直接從同一批已驗證地圖結果組合 M195 時間軸，免除再次解析。新捕獲每次仍完整重演 16 次提交。下表取直接 10 對樣本。中位比按每對耗時相除後取中位，與兩個中位數直接相除略有差異。

| 工作範圍 | 參考中位 ms | 候選中位 ms | 耗時中位比 | 候選較快 | Python 配置峰值 bytes |
|---|---:|---:|---:|---:|---:|
| 含完整重演 | 78.14 | 44.37 | .57204 | 10/10 | 6,598,069 → 4,433,399 |
| 已有捕獲 | 41.03 | 10.88 | .26242 | 10/10 | 6,523,502 → 4,353,712 |

原五對分階段樣本仍保留。稀疏與平鋪對參考的中位比為 .61735 和 .29835，再合併時間軸後相對上一階段為 .94702 和 .89816。後者有一個較慢樣本，31.39 ms 對 12.41 ms。兩階段皆通過原先門檻。直接比較另行實測，沒有相乘不同負載的倍率。原始樣本見 evidence/M0R198-delivery-cost.json 及 evidence/M0R198-delivery-direct-cost.json。

## 使用與限制

測試條件下可選 src.regional_delivery_candidate.render 的 mode='joined' 同時輸出地圖與時間軸。mode='standard' 保留為預設對照。小圖採原路徑。時間軸中的可見性 None 是未宣告位置，False 是已知但在視窗外。水量差值為完整庫存差，不能當成流量。無跨域共同交易、即時資料承諾、全球年度速度或物理演化提速推論。全域排程與實地驗證仍未執行。

## 重現方式

從合併根目錄使用 PYTHONHASHSEED=0、PYTHONDONTWRITEBYTECODE=1、PYTHONPATH=.:tests。下列各實驗無參數輸出科學結果，加 cost 量測配對成本。M194 另有 cost uncached，M198 另有 cost direct。M197 使用正常 Python 環境並把輸出重新導向根目錄外，其餘實驗在本次使用 python -S。測試使用 python -m unittest -v 加表列模組名。

| 模組（以 python -m 執行） | 選定測試模組 |
|---|---|
| tools.experiment_m0r194_stencil | test_m0r194_stencil test_m0r184_slope test_m0r128_mixed_terrain test_m0r_swe_topography |
| tools.experiment_m0r195_regional | test_m0r195_regional test_m0r172_geometry test_m0r182_multidomain |
| tools.experiment_m0r196_grain | test_m0r196_grain test_m0r124_weathering test_m0r_catchment_exchange |
| tools.experiment_m0r197_batches | test_m0r197_batches test_m0r177_regression_audit test_m0r_w04_cost |
| tools.experiment_m0r198_delivery | test_m0r198_delivery test_m0r195_regional test_m0r193_scale |

第九批 10 個工作包都有結果。M194 明確保留精度缺口。第十批調整及回訪條件見 ROADMAP_ADAPTIVE_BATCH10_523.md。未更動 main、原生物理、正式基線或准入狀態。
