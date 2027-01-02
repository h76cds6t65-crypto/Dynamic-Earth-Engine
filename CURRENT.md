# 工程現況｜2027-01-02

**M1-I73 · NOT_ADMITTED**。E017、E018 在隔離案例串接通過，完整准入仍待驗證。未改物理、正式門檻或 [MITNC-1.1](docs/LICENSE_MIGRATION.md)。

## 核實位置

| 對象 | 版本或證據 |
| --- | --- |
| dev/m1-i73 | [02648c90883bbeb70c30e0754bd526dede645507](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/02648c90883bbeb70c30e0754bd526dede645507) |
| dev/shanhe-v1 | [61509b05668bfc9ba0e2cd411f92b3ce9546ed83](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1) |
| Sea 生產與恢復工具 | [5d91c5e7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md)，保留原模型及基底 |
| 前一份交接 | [0fa2334a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/0fa2334a49aaf2460212b778337e83470b960918) |

沿用已核對的 v0.11 三份原包、CRC 及 170 項內部雜湊。沿用已核實依賴、原始 23 件 Sea 封存、六庫與重播證據。未覆寫原庫。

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
- 第一交界的流量分歧無法由摩擦單獨解釋。近面第 2 輪後停止。

- [A1 粗化與隔離對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_RELEASE.md)核對 1,000 個時間窗。原 A1 重映射 19 次、細化 23 個父格、釋放 0，終點 186 格。6,736 次請求都有精確水量差。共同粗化函式已能提早拒絕這種有損合併，逐次決策與原收據相同。
- [海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DISCONNECT.md)另以高度分層算法核對 1,020 個狀態、127,819 格次。第 78 ms 的混合海岸拒絕強制合併。985.5 ms 起有 20 次子格退出海域，均仍有水。
- [v0.11 防停滯審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8aa05301518fdfebb702542fcd27d289d8870955/integration/i73/M1_STALL_REVIEW.md)列出原始 11 項。[E018 解析輸運與同步對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8aa05301518fdfebb702542fcd27d289d8870955/integration/i73/E018_REFERENCE.md)在預排 0–1 ms、A1 175–176 ms 只同步第二半步，成對局部正餘項超線面數 2、5 均降到 0。兩路五項收支精確閉合，但全域能差方向不一，結束第 3 輪局部能量追查。三角格逐位靜水仍 FAIL。
- 12 組接觸面各通過 0.001 kg。潰壩共 36 例，其中 32 ms 的動量絕對誤差逐級擴大。256 ms 粗到細在相同區帶的水深平均絕對誤差為 4.19、2.65、1.63 cm，原生列仍非單調。
- [E017 與 E018 聯合輸運](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/02648c90883bbeb70c30e0754bd526dede645507/integration/i73/AMR_TRANSPORT.md)。12 組 32 ms 平床潰壩的 224 窗、2,900 次校正與重播通過。合併後固定遮罩的 106 窗與原對照相同。19 個追加細化列全在解析波前外，微量數值擴散會觸發選格。
- [自由海岸自行選格](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/02648c90883bbeb70c30e0754bd526dede645507/integration/i73/SEA_ADAPTIVE_CYCLE.md)。隔離動床案例從 25 格預選細化為 53 格，1 ms 自動合併至 46 格，37 ms 在另一處細化至 53 格。到 128 ms 增至 67 格。開局後 127 次決策與海岸選格器相符。新增子格與粗格的交界有 298 筆非零床載及各 34 筆非零懸浮物和懸浮碳。五項殘差為零，重開與無快取全量重播通過。原 A1 沒有自然合併。
- 本輪引擎回歸 113 項通過，零跳過。本輪無正式測速，全球年度速度無法估算。完整能量、正式動態 AMR、E002–006、E013–018、M0、LC07、全球幾何、鏡頭、獨立驗證與批准仍待辦。

## 《山河與人》

[河谷水情簿](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/audit/RIVER.md)。按「潰壩試驗」可逐步查看公開固定床解的 22 筆事件、6 代格網與逐格水深，棕線另列解析波前。兩個入口核對通過，切入時撤銷舊觀測。L1、L2 仍為分開的唯讀快照。 8 份投影、10 個拒絕案例與 7 項存檔測試通過，重開與重送後仍為 241 筆。

[整體回歸與重現方法](docs/history/SHANHE-DESKTOP-20261231.md)　公開副本原有 668 項通過，文字包 1 項跳過。以家族補丁所附五個示例包在隔離目錄補驗，該項通過。

[電腦版及啟動方式](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/desktop) · [整合前交付](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/f3238619ae512874da8b7841946ad3a19ab0ab75/deliveries/shanhe-20261230) · [測試結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/desktop/proof/results.json)

先保存 13 份原檔，共 217,100,787 bytes。從公開端取回 26 件資料，逐卷及整檔 SHA-256、12 份 ZIP CRC 通過。整合後兩庫的遊戲目錄 449 檔、交付目錄 30 檔，Git 物件與大小一致。先前輸出清冊 1,551 檔通過。第三方資料保留[原條件](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/DISTRIBUTION.md)。

此前 Chromium 131 在八卷各抽一地、四種角色，家族樹共 32 組通過。家族規則跨語言比對 816 次，差異 0。八卷儲存測試共 56 項通過，含重開 241 筆及重送去重。模型館 SwiftShader 小視窗逐件載入 470 件。Windows 啟動器與實體 GPU 未驗。保留[早期地圖逾時及雙村證據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2174a60e79cfa170b07010909761d98eb4aba49f/CURRENT.md)。各卷獨立存檔，河谷預設合成案例，未接入正式世界。

[下一輪操作](WORK_IN_PROGRESS.md) · [版本與歷史索引](LATEST.json) · [公開政策](docs/UNIFIED_ENGINE_POLICY.md)
