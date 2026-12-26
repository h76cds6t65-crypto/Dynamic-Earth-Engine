# I73 Sea｜分庫恢復，繼續自由海岸與共同核心

2026-12-26 更新交接，2026-12-22 的物理結果不變。M1 NOT_ADMITTED。[海盆與收支報告](docs/history/I73-SEA.md) · [實測資料](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/51a75c8bbf600fa6de01e0f66cd7cce5c849623a/integration/i73/sea_results.json) · [封存工具與操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md) · [上一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/5e0ddcd44a4eb886e5a730e9e950c15d73055b0d) · [Front 歷史](docs/history/I73-FRONT.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md)

## 下個實作輪

依[統一工程指引第 16 節](docs/UNIFIED_ENGINE_POLICY.md#16-m1-研究與遊戲整合)先核對完整二十一章、分支與保存點。若下列基線仍有效，按這個順序執行。

1. **M1**　L4 的 672 ms 已從原點重播通過。僅在新工作副本依 SEA.md 使用 paired_sea 或 range_sea 重新推導可信頭後延伸至 1,000 ms，A1 另行處理。若無法延伸，沿用已保存資料，按共同邊界與方向找第 10 區塊首個單寬流量分歧。分列面水量、動量、床坡和摩擦衝量，先查前 500 ms 再對帳完整一秒。
2. **遊戲**　在引擎端依角色、地點、消息到達時刻篩選資料，再驗證回應、存檔、快取與重連沒有未來或越權資訊。完成後接 L1 唯讀水情，接著測兩村一河。保留獨立版與私人地圖邊界。保留 node audit/probe_saves.mjs 與 node --test audit/test_live_storage.mjs 的通過條件。
3. **交接**　列出各自的提交、已驗範圍、失敗或缺件、接續點與共同測例。兩邊若尚未使用同一份引擎資料，明記尚未接入。

## 《山河與人》v1 ｜ 地圖存檔修正

[遊戲原始碼](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1) · [《河谷一年》單檔版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/page/human.html) · [整合審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/REVIEW.md) · [重現數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/results.json)

[地圖存檔修正](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/STORAGE.md) · [本輪數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/storage_results.json)

地圖三種歷史產生三個鍵、跨讀為零。241 筆重開後保留 241 筆，重送不再入帳。7 項新增儲存測試通過，公開版 668 項通過、1 項跳過。Chromium 131 啟動單檔版並在私人地圖副本完成收據重開及重送。WebGL 關閉，未驗收 3D 和手機。舊存檔保留原樣，不自動匯入。程式仍為候選，尚未接入 I73，無正式世界寫入。

**遊戲接續**　在引擎端依角色、地點、消息到達時刻篩選資料，再驗證回應、存檔、快取與重連沒有未來或越權資訊。完成後接 L1 唯讀水情，接著測兩村一河。保留獨立版與私人地圖邊界。

## I73 海盆實驗

[第 10 區塊開步診斷](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/51a75c8bbf600fa6de01e0f66cd7cce5c849623a/integration/i73/SEA_OPENING.md)　L1 與 L2 完整一秒、5,000 個格步的 1,898 筆局部侵蝕需求與原收據完全一致。淨釋出差 +78.462883 kg。侵蝕需求差 +79.009492 kg，單寬流量、水深、非共同遮罩各對應 +58.306257、+14.606903、+6.096332 kg。這是代數拆分，尚未確認流量分歧根因。

先核對 BACKUP_INDEX、指定 Release、Dots 結果和工作區既有證據。整批包含 21 個 ZIP、JSON 清冊與 Dots.md，另有離線核對頁。核實 I33、I62、I65，其他覆蓋層隨 runtime。以外部可信清冊摘要及工具提交 `5d91c5e7d15caa66d915a619ae82fc1797a950cf` 還原。各世界自足，不依賴舊世界增量。缺件只補失敗項目，原有完整四庫不重跑。

1. 以原封存工具在新目錄核實各世界。Dots 於 2026-12-24 回報 23/23 檔案讀回、六庫還原及同模型異環境重播通過。本輪在新目錄還原六庫，以指定環境從原點重播 L4 至 672 ms 並重驗收支，未延伸時刻。L4、A1 各還缺 328、184 ms。在準備延伸的工作副本上核對原封存與重播證據。以 check_sea_set.py 的 --only 選項逐庫重驗，任何單庫成功只記該庫。不得因重啟換掉可信頭。避免同時啟動兩個昂貴工作。
2. 先查三格中缺少的 L4。按 SEA.md 用新副本和已保留末事件檢查，通過完整重推前綴才可接續，目標 1,000 ms，保留每批收據。每庫上限 4 GiB，生產與重播各 2,400 秒。若執行時間不足就先交付，保留錯誤紀錄，不做相同的雙庫並跑。補齊後按固定 3 m² 初始海域和 25 個共同支撐核對新結果。這條斷面與指定水位出口意義不同。
3. 已有 L1、L2 全秒，逐格懸沙核對見新增 make sea-sources。沿用已保存資料，按共同邊界與方向找第 10 區塊首個單寬流量分歧。分列面水量、動量、床坡和摩擦衝量，先查前 500 ms 再對帳完整一秒。保留付款前需求和實付兩組數。先重用已存資料，不任意調係數或移植演化答案。原始孔隙水 +50 ng 與活動層 +250 ng 仍須獨立處理，時間零試算不授權新起點。
4. A1 副本驗證與延伸後續驗真實細化、通量替換、同步、粗化、再演化及退潮斷開。A1 已存 18 次重映射、22 個原格細化、釋出 0。不可強制移動接縫或強迫粗化。保留 64 ms 斜向拒絕、均混回流 FAIL、舊 Front 固定細格接縫 FAIL 和早期短窗三輪停止紀錄。共同整合連續停滯 0 輪，備份與重試不累計。
5. 依 v0.11 核對待准入配置起點、三解析度原一秒、泥沙不超 10% 與嚴格縮差、守恆、非負、供體、動量與能量、E002–006、E013–018、M0、LC07、全球面積與球面拓撲、座標、視角與鏡頭、恢復、獨立驗證及其他前置。全通過後才按制度提請放行。禁止更動 main、舊世界和批准邊界。

MITNC 適格原創、第三方例外、網路防護選配與具身接口規劃不變。無全球速度估計。維持既定權重及提示詞。
