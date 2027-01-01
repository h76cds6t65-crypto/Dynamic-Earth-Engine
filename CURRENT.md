# 工程現況｜2027-01-01

**M1-I73 · NOT_ADMITTED**。本輪新增 E018 能量與通量校正量測，以及電腦版河谷地塊定位。未改物理、正式門檻或 [MITNC-1.1](docs/LICENSE_MIGRATION.md)。

## 核實位置

| 對象 | 版本或證據 |
| --- | --- |
| dev/m1-i73 | [cf8308b428036b7adae25ea975998b95d74321e6](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/cf8308b428036b7adae25ea975998b95d74321e6) |
| dev/shanhe-v1 | [5fd0189a9672074c3957ad508058cd55d1b73032](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/5fd0189a9672074c3957ad508058cd55d1b73032/games/shanhe-v1) |
| Sea 生產與恢復工具 | [5d91c5e7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md)，保留原模型及基底 |
| 前一份交接 | [00682edd](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/00682edd7203614586115e42a046531cead19803) |

沿用先前已核對的 v0.11 原包和 170 項內部雜湊、I33／I62／I65 恢復依賴、原始 23 件 Sea 封存、六座資料庫與既有外部重播範圍。預設最新 Release 排序不能取代逐版索引。原保存庫未覆寫。

| 世界 | 已核實保存 ms | 已核實列數 | Dots 重播 ms | 移動海域回流 |
| --- | ---: | ---: | ---: | --- |
| C1、C2 各自 | 1,000 | 1,001 | 1,000 | FAIL |
| L1、L2 各自 | 1,000 | 1,001 | 1,000 | PASS |
| L4 | 1,000 | 1,001 | 1,000 | PASS |
| A1 | 1,000 | 1,020 | 1,000 | PASS |

L4、A1 各在新工作副本從原點重推前綴再延伸，依序執行。全鏈 64、66 段同模型重播、SQLite 完整性及終點核對通過。含孔隙水、固體、碳及兩軸含衝量動量殘差均為零。兩份增量共 21 + 11 卷，遠端讀回與本地逐位元組還原通過。重建後的共同區比較與原結果相同。2026-12-28 Dots 兩份 Release 共 38 件讀回、兩庫重建及同模型異環境重播至一秒 PASS。L4 清冊僅差末行換行。獨立求解器 NOT_RUN。

## 物理與驗收

- [共同區域比較](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/sea_compare_results.json)在 3 m² 固定內部區域測得固體淨流入 64.363412、145.824550、250.661181 kg。L1–L2 絕對差 81.461138 kg，L2–L4 絕對差 104.836632 kg。後者為 L4 的 41.82404%，嚴格縮小 FAIL。A1 另列 214.983949 kg。
- 原指定水位 I60 篩查的 6.044779016883456% 及嚴格縮小只適用舊配置。自由海域尚缺適用配置的完整正式驗收，原門檻為三解析度、相同物理支撐、完整一秒、泥沙差距不超過 10% 且嚴格縮小。不得移植舊成績。保留起點 50 ng 水量、250 ng 活動層與底層反向差異。
- 第一個交界的跨解析度流量分布不同，單獨摩擦無法解釋。保留先前一秒診斷及反例。
- [近面試驗](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_NEARFACE.md)與供體濃度對照未能共同改善來源和輸運。第二輪後停止，不改係數。
- [A1 粗化與隔離對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_RELEASE.md)核對 1,000 個時間窗。原 A1 重映射 19 次、細化 23 個父格、釋放 0，終點 186 格。6,736 次請求都有精確水量差。共同粗化函式已能提早拒絕這種有損合併，逐次決策與原收據相同。預排的 SeaCoast 小例由 25 → 53 → 46 格，50 ms 內共 100 微步、596 次粗細通量校正，重開重播與五項殘差通過。未把測例當作 A1 自動粗化。
- [海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DISCONNECT.md)另以高度分層算法核對 1,020 個狀態、127,819 格次。第 78 ms 的混合海岸拒絕強制合併。985.5 ms 起有 20 次子格退出海域，均仍有水。原生末 15 ms 的 30 個微步重算後狀態與收據相符。只驗本配置的幾何分類。
- [面能量及同步對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/cf8308b428036b7adae25ea975998b95d74321e6/integration/i73/SEA_FACE_ENERGY.md)核對 28 萬次面付款。方格靜水通過，三角格逐位靜水失敗。50 ms 預排組和 A1 前綴 18 次重映射後首窗分別有 60／47 次第二子步局部正餘項超過 1e−10 J。同一面兩子步相加，預排組有 60 次、A1 樣本有 47 次超過界線。沒有全域面步增能。完整能量尚未驗證。
- 引擎先前 56 項與後續定向 16 項均 PASS，兩批部分重疊。[局部效能](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/sea_release_bench.json)每版冷暖各 6 次。第 900 ms 的單批 15 筆粗化候選，預熱後 p50 從 24.148 降至 20.026 ms。全球年度速度無法估算。全能量、動態 AMR 完整閉環、E002–006、E013–018、M0、LC07、全球幾何、視角與鏡頭、獨立驗證及正式批准仍待辦。

## 《山河與人》

[河谷水情簿](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5fd0189a9672074c3957ad508058cd55d1b73032/games/shanhe-v1/audit/RIVER.md)的合成示例可點選河岸，細化成八個三角形，再合併回母格。位置用地面毫米座標保留。真實 L1、L2 仍各自唯讀，不接受未授權世代。

[整體回歸與重現方法](docs/history/SHANHE-DESKTOP-20261231.md)　公開副本原有 668 項通過，文字包 1 項跳過。以家族補丁所附五個示例包在隔離目錄補驗，該項通過。

[電腦版及啟動方式](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/5fd0189a9672074c3957ad508058cd55d1b73032/games/shanhe-v1/desktop) · [整合前交付](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/f3238619ae512874da8b7841946ad3a19ab0ab75/deliveries/shanhe-20261230) · [測試結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5fd0189a9672074c3957ad508058cd55d1b73032/games/shanhe-v1/desktop/proof/results.json)

先保存 13 份原檔，共 217,100,787 bytes。從公開端取回 26 件資料，逐卷及整檔 SHA-256、12 份 ZIP CRC 通過。整合後兩庫的遊戲目錄 449 檔、交付目錄 30 檔，Git 物件與大小一致。輸出清冊 1,551 檔通過。第三方資料保留[原條件](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5fd0189a9672074c3957ad508058cd55d1b73032/games/shanhe-v1/DISTRIBUTION.md)。

此前 Chromium 131 在八卷各抽一地、四種角色，家族樹共 32 組通過。家族規則跨語言比對 816 次，差異 0。八卷儲存測試共 56 項通過，含重開 241 筆及重送去重。模型館 SwiftShader 小視窗逐件載入 470 件。Windows 啟動器與實體 GPU 未驗。保留[早期地圖逾時及雙村證據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2174a60e79cfa170b07010909761d98eb4aba49f/CURRENT.md)。各卷獨立存檔，河谷預設合成案例，未接入正式世界。

[下一輪操作](WORK_IN_PROGRESS.md) · [版本與歷史索引](LATEST.json) · [公開政策](docs/UNIFIED_ENGINE_POLICY.md)
