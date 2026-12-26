# I73 Sea｜分庫恢復，繼續自由海岸與共同核心

2026-12-26 更新交接，2026-12-22 的物理結果不變。M1 NOT_ADMITTED。[海盆與收支報告](docs/history/I73-SEA.md) · [實測資料](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1c1cd50ee3a2d843c0accfb6b50623691aadb3ca/integration/i73/sea_results.json) · [封存工具與操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md) · [上一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/e499a805d1e55467e157523afe0fae24b2dbe373) · [Front 歷史](docs/history/I73-FRONT.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md)

## 下個實作輪

依[統一工程指引第 16 節](docs/UNIFIED_ENGINE_POLICY.md#16-m1-研究與遊戲整合)先核對分支與保存點。若下列基線仍有效，按這個順序執行。

1. **M1**　先用新副本驗證 L4 已存的 672 ms，核實全段重播後才補到 1,000 ms，A1 分開做。不能取得副本時，先用已核實的 L1、L2 證據查區塊 10 的差異，寫明資料限制。
2. **遊戲**　在 `games/shanhe-v1` 執行 `node audit/probe_saves.mjs`。先修三種歷史共用存檔，再修第 241 筆後的去重。分別核對三種歷史的存檔鍵是否相異、是否會誤讀另外兩份紀錄、重送後有沒有再次入帳。若僅修好第一項，整組仍記 FAIL。兩項通過再驗角色資訊與唯讀水情。
3. **交接**　列出各自的提交、已驗範圍、失敗或缺件、接續點與共同測例。兩邊若尚未使用同一份引擎資料，明記尚未接入。

## 《山河與人》v1 ｜ 獨立遊戲原型

[遊戲原始碼](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1) · [《河谷一年》單檔版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/page/human.html) · [整合審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/REVIEW.md) · [重現數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ce4816a99707d644c769f24f811b7bf55cdbc38/games/shanhe-v1/audit/results.json)

2026-12-26。公開 `dev/shanhe-v1` 的候選程式、測試與可單獨玩的《河谷一年》，完整地圖只保留於已驗證還原的私人原包。遊戲尚未接入 I73。M0R265 重建的 15 幀與遊戲微型診斷檔逐位元組相同。公開測試 668 項通過、1 項跳過，完整原包加舊引擎匯出測試 774 項通過、1 項跳過。兩組重疊。另有兩項地圖存檔缺陷已重現，瀏覽器及 3D 操作未驗證。

**遊戲接續**　先修復不同氣候與戰爭歷史共用存檔鍵、重開只保留最後 240 筆收據的問題。由引擎先篩選玩家有權看見的資訊，再用兩村一河測試 L1 唯讀水情。5×5 公尺試驗只能驗證局部事件，一秒的水情不足以代表一年的變化。世界演化仍依原有優先順序進行。

## I73 海盆實驗

先核對 BACKUP_INDEX、指定 Release、Dots 結果和工作區既有證據。整批包含 21 個 ZIP、JSON 清冊與 Dots.md，另有離線核對頁。核實 I33、I62、I65，其他覆蓋層隨 runtime。以外部可信清冊摘要及工具提交 `5d91c5e7d15caa66d915a619ae82fc1797a950cf` 還原。各世界自足，不依賴舊世界增量。缺件只補失敗項目，原有完整四庫不重跑。

1. 以原封存工具在新目錄核實各世界。Dots 於 2026-12-24 回報本批 23/23 檔案讀回、六庫還原及同模型異環境重播通過。2026-12-26 已比對私人索引的六組生產與重播紀錄、末事件、列數及保存時刻，未在此輪另跑求解器。L4、A1 只通過已保存的前綴，仍分別缺 328、184 ms。在準備延伸的工作副本上核對原封存與重播證據。以 check_sea_set.py 的 --only 選項逐庫重驗，任何單庫成功只記該庫。不得因重啟換掉可信頭。避免同時啟動兩個昂貴工作。
2. 先查三格中缺少的 L4。按 SEA.md 用新副本和已保留末事件檢查，通過完整重推前綴才可接續，目標 1,000 ms，保留每批收據。每庫上限 4 GiB，生產與重播各 2,400 秒。若執行時間不足就先交付，保留錯誤紀錄，不做相同的雙庫並跑。補齊後按固定 3 m² 初始海域和 25 個共同支撐核對新結果。這條斷面與指定水位出口意義不同。
3. 已有 L1、L2 全秒，逐格懸沙核對見新增 make sea-sources。區塊 10 的床層淨釋出差約 78.46 kg，最值得查開步水深、流量、剪應力與活動質量。保留付款前需求和實付兩組數。先重用已存資料，不任意調係數或移植演化答案。原始孔隙水 +50 ng 與活動層 +250 ng 仍須獨立處理，時間零試算不授權新起點。
4. A1 副本驗證與延伸後續驗真實細化、通量替換、同步、粗化、再演化及退潮斷開。A1 已存 18 次重映射、22 個原格細化、釋出 0。不可強制移動接縫或強迫粗化。保留 64 ms 斜向拒絕、均混回流 FAIL、舊 Front 固定細格接縫 FAIL 和早期短窗三輪停止紀錄。共同整合連續停滯 0 輪，備份與重試不累計。
5. 依 v0.11 核對待准入配置起點、三解析度原一秒、泥沙不超 10% 與嚴格縮差、守恆、非負、供體、動量與能量、E002–006、E013–018、M0、LC07、全球面積與球面拓撲、座標、視角與鏡頭、恢復、獨立驗證及其他前置。全通過後才按制度提請放行。禁止更動 main、舊世界和批准邊界。

MITNC 適格原創、第三方例外、網路防護選配與具身接口規劃不變。無全球速度估計。維持既定權重及提示詞。
