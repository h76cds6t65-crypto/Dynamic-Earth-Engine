# I73 Sea｜六庫已重播至保存點，四庫完成一秒

2026-12-26 更新交接，2026-12-22 的物理結果不變。M1 **NOT_ADMITTED**。已讀回 [dev/m1-i73 實作與數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/51a75c8bbf600fa6de01e0f66cd7cce5c849623a)，程式提交 `51a75c8bbf600fa6de01e0f66cd7cce5c849623a`。舊指定水位均勻格的一秒泥沙 6.044779016883456% 與嚴格縮差僅適用原配置。

## 開發接續提示詞

**先讀完整總指引，再用交接定位進度。** 公開政策為摘要。依專案擁有者提供的私人索引，在同一提交讀取完整總指引，核對版本、摘要、章節順序及末行。現行版為 2026-12-26 第三版，第一至二十一章及最終執行指令均須讀取。若讀取不全，標記「全文未核實」並列出缺口，繼續能獨立核實的工作。保留原始物理、驗收、權限和歷史證據。

> 大肥龍，繼續 Dynamic-Earth-Engine。先依私人索引讀完長期總指引全部章節與最終執行指令，核對版本並說明是否完整。再讀 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/handoff 的 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md、CURRENT.md 和 docs/UNIFIED_ENGINE_POLICY.md。核對最新開發提交、私人備份和重播證據，按已驗證的進度接續。依完整總指引和公開政策第 16 節，以 M1 為主線，每個實作輪也修改並測試《山河與人》。分開驗收，保留可單獨玩的《河谷一年》，完整地圖只留在私人備份。按原制度保存、上傳、讀回、更新交接，回報兩邊的成果、阻礙和下一步。

[統一工程指引第 16 節](docs/UNIFIED_ENGINE_POLICY.md#16-m1-研究與遊戲整合)與總指引第二十一章同步。記錄兩邊各自的驗收結果，沿用原有資源比例與 M1 批准條件。以下為已讀回的基線，執行時先核對是否已有更新。

## 《山河與人》v1 ｜ 地圖存檔修正

[遊戲原始碼](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1) · [《河谷一年》單檔版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/page/human.html) · [整合審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/REVIEW.md) · [重現數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/results.json)

[地圖存檔修正](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/STORAGE.md) · [本輪數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c678409d44b07c012d534bd4debdb78ed7e469eb/games/shanhe-v1/audit/storage_results.json)

地圖三種歷史產生三個鍵、跨讀為零。241 筆重開後保留 241 筆，重送不再入帳。7 項新增儲存測試通過，公開版 668 項通過、1 項跳過。Chromium 131 啟動單檔版並在私人地圖副本完成收據重開及重送。WebGL 關閉，未驗收 3D 和手機。舊存檔保留原樣，不自動匯入。程式仍為候選，尚未接入 I73，無正式世界寫入。

**遊戲接續**　在引擎端依角色、地點、消息到達時刻篩選資料，再驗證回應、存檔、快取與重連沒有未來或越權資訊。完成後接 L1 唯讀水情，接著測兩村一河。保留獨立版與私人地圖邊界。

## I73 海盆實驗

[第 10 區塊開步診斷](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/51a75c8bbf600fa6de01e0f66cd7cce5c849623a/integration/i73/SEA_OPENING.md)　L1 與 L2 完整一秒、5,000 個格步的 1,898 筆局部侵蝕需求與原收據完全一致。淨釋出差 +78.462883 kg。侵蝕需求差 +79.009492 kg，單寬流量、水深、非共同遮罩各對應 +58.306257、+14.606903、+6.096332 kg。這是代數拆分，尚未確認流量分歧根因。

| 有限庫存自由面試驗 | 已存 | 原點重播（含 Dots 回報） | 證據與限制 |
|---|---:|---|---|
| C1、C2 瞬時均混 | 各 1,000 ms | PASS | 回流 FAIL，停止延伸 |
| L1、L2 局部自由面 | 各 1,000 ms | PASS | 連通面積 3 → 22 m²。L2 第 46 面在 397、423 ms 有水、懸沙及碳反向支付 |
| L4 細格 | 672 ms | PASS 至保存點 | 673 列，存檔、事件鏈和收支已核實 |
| A1 自適應 Fan8 | 816 ms | PASS 至保存點 | 835 列，18 次重映射，3,176 個跨區粗細非零水流時段，粗化尚未發生 |

各庫到已保存端點的地表與孔隙水、固體、碳和兩軸含衝量動量殘差均為 0。已取回整批保存檔，兩次實際還原通過。Dots 於 2026-12-24 回報 23/23 檔案讀回、六庫還原及同模型異環境重播通過。本輪在新目錄還原六庫，以指定環境從原點重播 L4 至 672 ms 並重驗收支，未延伸時刻。L4、A1 各還缺 328、184 ms。獨立物理解 NOT_RUN。舊均勻格、預排 Fan8、Front 已由 Dots 在獨立環境重播已存範圍，不重傳。舊 Front 細格只有 128 ms，固定選區跨區覆蓋 FAIL 保留。

先核對 BACKUP_INDEX、指定 Release、Dots 結果和工作區既有證據。整批包含 21 個 ZIP、JSON 清冊與 Dots.md，另有離線核對頁。核實 I33、I62、I65，其他覆蓋層隨 runtime。以外部可信清冊摘要及工具提交 `5d91c5e7d15caa66d915a619ae82fc1797a950cf` 還原。各世界自足，不依賴舊世界增量。缺件只補失敗項目，原有完整四庫不重跑。

以 CURRENT、LATEST 的 sea 欄及 WORK_IN_PROGRESS 為現行路線。凍結版本以實際提交和驗證證據為準。資料恢復後再看公開開發分支新增的唯讀逐格收支工具。新工具不修改舊封存。

[海盆與收支報告](docs/history/I73-SEA.md) · [實測資料](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/51a75c8bbf600fa6de01e0f66cd7cce5c849623a/integration/i73/sea_results.json) · [封存工具與操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md) · [上一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/f94447942b2cb89f25a3e3d6fc09667b8b435f7f) · [Front 歷史](docs/history/I73-FRONT.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md)

[上次完整 Front 交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/d853dd61fc518c29a22bbce3c41285abc19e00a7) · [預排 AMR](docs/history/I73-AMR.md) · [均勻格](docs/history/I73.md) · [歷史索引](docs/history/pre-I73/) · [部署和地形接口](docs/DEPLOYMENT_AND_TERRAIN.md)。

適格原創部分採 [MITNC-1.0](LICENSE)，自訂代碼 `LicenseRef-MITNC-1.0`。[授權紀錄](docs/LICENSE_MIGRATION.md)與[第三方清冊](THIRD_PARTY_NOTICES.md)繼續有效。保留 v0.11、三輪防停滯、30/25/20/10/10/5、原始驗收與批准制度。本提示詞仍然有效，可以繼續使用。
