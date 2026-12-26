# I73 Sea｜六庫已重播至保存點，四庫完成一秒

2026-12-26 更新交接，2026-12-22 的物理結果不變。M1 **NOT_ADMITTED**。已讀回 [dev/m1-i73 實作與數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/1c1cd50ee3a2d843c0accfb6b50623691aadb3ca)，程式提交 `1c1cd50ee3a2d843c0accfb6b50623691aadb3ca`。舊指定水位均勻格的一秒泥沙 6.044779016883456% 與嚴格縮差僅適用原配置。

## 開發接續提示詞

> 大肥龍，繼續 Dynamic-Earth-Engine。請先讀 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/handoff 的 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md、CURRENT.md 和 docs/UNIFIED_ENGINE_POLICY.md，按最新核實進度和統一指引第 16 節，優先處理一項阻礙 M1 驗收的問題，同一輪也要修改並測試《山河與人》，讓遊戲逐步接上引擎。兩邊分開驗收，保留獨立版，完整地圖留在私人備份。完成後按原制度保存、上傳、讀回並更新交接，告訴我世界和遊戲各多了什麼能力、還卡在哪裡。

[統一工程指引第 16 節](docs/UNIFIED_ENGINE_POLICY.md#16-m1-研究與遊戲整合)與總指引第二十一章同步。記錄兩邊各自的驗收結果，沿用原有資源比例與 M1 批准條件。以下為已讀回的基線，執行時先核對是否已有更新。

## 《山河與人》v1 ｜ 獨立遊戲原型

[遊戲原始碼](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1) · [《河谷一年》單檔版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/page/human.html) · [整合審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/REVIEW.md) · [重現數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/audit/results.json)

2026-12-26。公開 `dev/shanhe-v1` 的候選程式、測試與可單獨玩的《河谷一年》，完整地圖只保留於已驗證還原的私人原包。遊戲尚未接入 I73。M0R265 重建的 15 幀與遊戲微型診斷檔逐位元組相同。公開測試 668 項通過、1 項跳過，完整原包加舊引擎匯出測試 774 項通過、1 項跳過。兩組重疊。另有兩項地圖存檔缺陷已重現，瀏覽器及 3D 操作未驗證。

**遊戲接續**　先修復不同氣候與戰爭歷史共用存檔鍵、重開只保留最後 240 筆收據的問題。由引擎先篩選玩家有權看見的資訊，再用兩村一河測試 L1 唯讀水情。5×5 公尺試驗只能驗證局部事件，一秒的水情不足以代表一年的變化。世界演化仍依原有優先順序進行。

## I73 海盆實驗

| 有限庫存自由面試驗 | 已存 | 原點重播（含 Dots 回報） | 證據與限制 |
|---|---:|---|---|
| C1、C2 瞬時均混 | 各 1,000 ms | PASS | 回流 FAIL，停止延伸 |
| L1、L2 局部自由面 | 各 1,000 ms | PASS | 連通面積 3 → 22 m²。L2 第 46 面在 397、423 ms 有水、懸沙及碳反向支付 |
| L4 細格 | 672 ms | PASS 至保存點 | 673 列，存檔、事件鏈和收支已核實 |
| A1 自適應 Fan8 | 816 ms | PASS 至保存點 | 835 列，18 次重映射，3,176 個跨區粗細非零水流時段，粗化尚未發生 |

各庫到已保存端點的地表與孔隙水、固體、碳和兩軸含衝量動量殘差均為 0。已取回整批保存檔，兩次實際還原通過。Dots 於 2026-12-24 回報本批 23/23 檔案讀回、六庫還原及同模型異環境重播通過。2026-12-26 已比對私人索引的六組生產與重播紀錄、末事件、列數及保存時刻，未在此輪另跑求解器。L4、A1 只通過已保存的前綴，仍分別缺 328、184 ms。獨立物理解 NOT_RUN。舊均勻格、預排 Fan8、Front 已由 Dots 在獨立環境重播已存範圍，不重傳。舊 Front 細格只有 128 ms，固定選區跨區覆蓋 FAIL 保留。

先核對 BACKUP_INDEX、指定 Release、Dots 結果和工作區既有證據。整批包含 21 個 ZIP、JSON 清冊與 Dots.md，另有離線核對頁。核實 I33、I62、I65，其他覆蓋層隨 runtime。以外部可信清冊摘要及工具提交 `5d91c5e7d15caa66d915a619ae82fc1797a950cf` 還原。各世界自足，不依賴舊世界增量。缺件只補失敗項目，原有完整四庫不重跑。

以 CURRENT、LATEST 的 sea 欄及 WORK_IN_PROGRESS 為現行路線。凍結版本以實際提交和驗證證據為準。資料恢復後再看公開開發分支新增的唯讀逐格收支工具。新工具不修改舊封存。

[海盆與收支報告](docs/history/I73-SEA.md) · [實測資料](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1c1cd50ee3a2d843c0accfb6b50623691aadb3ca/integration/i73/sea_results.json) · [封存工具與操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md) · [上一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/e499a805d1e55467e157523afe0fae24b2dbe373) · [Front 歷史](docs/history/I73-FRONT.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md)

[上次完整 Front 交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/d853dd61fc518c29a22bbce3c41285abc19e00a7) · [預排 AMR](docs/history/I73-AMR.md) · [均勻格](docs/history/I73.md) · [歷史索引](docs/history/pre-I73/) · [部署和地形接口](docs/DEPLOYMENT_AND_TERRAIN.md)。

適格原創部分採 [MITNC-1.0](LICENSE)，自訂代碼 `LicenseRef-MITNC-1.0`。[授權紀錄](docs/LICENSE_MIGRATION.md)與[第三方清冊](THIRD_PARTY_NOTICES.md)繼續有效。保留 v0.11、三輪防停滯、30/25/20/10/10/5、原始驗收與批准制度。本提示詞仍然有效，可以繼續使用。
