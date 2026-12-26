# 工程現況｜2026-12-27

**M1-I73 · NOT_ADMITTED**。五項殘差為零與跨解析度泥沙收斂分別驗收。水情頁為離線唯讀候選。

## 核實位置

| 對象 | 版本或證據 |
| --- | --- |
| dev/m1-i73 | [766b6ad8e679efb2703db51317c975de5cd2e1dc](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/766b6ad8e679efb2703db51317c975de5cd2e1dc) |
| dev/shanhe-v1 | [2dcae30531bf13cb0f8dc7cbf691f440e635b07c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/2dcae30531bf13cb0f8dc7cbf691f440e635b07c/games/shanhe-v1) |
| Sea 生產與恢復工具 | [5d91c5e7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md)，保留原模型及基底 |
| 前一份交接 | [2c95bb31](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/2c95bb31f91da99bc13a444d01aca14cdaf494ff) |

已核對 v0.11 原包和 170 項內部雜湊、I33／I62／I65 恢復依賴、原始 23 件 Sea 封存、六座資料庫與既有外部重播範圍。預設最新 Release 排序不能取代逐版索引。原保存庫未覆寫。

| 世界 | 當前本機 ms | 當前列數 | 原 Dots 重播 ms | 移動海域回流 |
| --- | ---: | ---: | ---: | --- |
| C1、C2 各自 | 1,000 | 1,001 | 1,000 | FAIL |
| L1、L2 各自 | 1,000 | 1,001 | 1,000 | PASS |
| L4 | 1,000 | 1,001 | 672 | PASS |
| A1 | 1,000 | 1,020 | 816 | PASS |

L4、A1 各在新工作副本從原點重推前綴再延伸，依序執行。全鏈 64、66 段同模型重播、SQLite 完整性及終點核對通過。含孔隙水、固體、碳及兩軸含衝量動量殘差均為零。兩份增量共 21 + 11 卷，遠端讀回與本地逐位元組還原通過。重建後的共同區比較與原結果相同。Dots 新 Release 與新增區段的異環境重播 PENDING，獨立求解器 NOT_RUN。

## 物理與驗收

- [共同區域比較](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/766b6ad8e679efb2703db51317c975de5cd2e1dc/integration/i73/sea_compare_results.json)在 3 m² 固定內部區域測得固體淨流入 64.363412、145.824550、250.661181 kg。L1–L2 絕對差 81.461138 kg，L2–L4 絕對差 104.836632 kg。後者為 L4 的 41.82404%，嚴格縮小 FAIL。A1 另列 214.983949 kg。
- 原指定水位 I60 篩查的 6.044779016883456% 及嚴格縮小只適用舊配置。自由海域尚缺適用配置的完整正式驗收，原門檻為三解析度、相同物理支撐、完整一秒、泥沙差距不超過 10% 且嚴格縮小。不得移植舊成績。保留起點 50 ng 水量、250 ng 活動層與底層反向差異。
- [一秒診斷](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/766b6ad8e679efb2703db51317c975de5cd2e1dc/integration/i73/SEA_ONE_SECOND.md)及[後續對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/766b6ad8e679efb2703db51317c975de5cd2e1dc/integration/i73/SEA_DRAG.md)核對 21,000 格步。第一步總水量和動量積分相同，北側非零流量集中在 1/1、2/4、4/16 格。第二步只統一摩擦因子仍保留超過 99.99998% 的四邊水量差。水深和單寬流量共同平均才大幅改變差異。僅限單步敏感度，不證明整秒原因。
- A1 真實重映射 19 次、細化 23 個父格、釋放 0，終點 186 格。待驗粗化後演化、斷開、全能量、完整動態 AMR、E002–006、E013–018、M0、LC07、全球幾何、視角與鏡頭、獨立驗證及正式批准。
- 引擎定向測試 28 項 PASS。單次運算耗時見[原始摘要](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/766b6ad8e679efb2703db51317c975de5cd2e1dc/integration/i73/sea_one_second_results.json)。未作正式效能前後比較，不能推估全球一年速度。

## 《山河與人》

[地圖與水情測試](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2dcae30531bf13cb0f8dc7cbf691f440e635b07c/games/shanhe-v1/audit/RIVER.md) · [初版審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2dcae30531bf13cb0f8dc7cbf691f440e635b07c/games/shanhe-v1/REVIEW.md) · [存檔修復](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2dcae30531bf13cb0f8dc7cbf691f440e635b07c/games/shanhe-v1/audit/STORAGE.md)

原包七卷與內部清冊核對通過。完整地圖只在私人副本測試。二維縮放、拖曳、行政區點選與水情按鈕通過。SwiftShader 桌面端操作逾時，實體 GPU 和完整 3D 畫質 NOT_RUN。未單獨核實 Opus 來源。手機暫緩。

公開 415 檔以 git 物件核對。25 個 Python 模組共 668 通過、1 跳過，存檔 7/7，241 筆重開與重送去重通過。水情頁通過 8 份真實資料投影、10 份異常拒絕案例。L2 第 46 面流向反轉與收據相符。L1 居民的第 397 ms 觀測於 423 ms 收到鄰格消息。角色授權與送達時間為合成案例。重新限閱或按 Esc 可清除舊畫面，無法撤回既有檔案。原型歷史預載、線上身分驗證、雙村結算和正式世界寫入均未接入。

[下一輪操作](WORK_IN_PROGRESS.md) · [版本與歷史索引](LATEST.json) · [公開政策](docs/UNIFIED_ENGINE_POLICY.md)
