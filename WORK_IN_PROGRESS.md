# 待辦與停止條件｜2026-12-27

最新安全點見 [CURRENT.md](CURRENT.md) 和 [LATEST.json](LATEST.json)。M1 **NOT_ADMITTED**。兩個開發分支已完成遠端讀回。交接不代替全文指引、正式驗收或獨立驗證。

## 先確認保存狀態

1. 沿用原始 23 件與恢復依賴。檢查私人索引中的補充備份分支，核對兩份增量清冊、原始庫、末事件和工具版本。新一秒終點可由原封存加各自的增量在空目錄復原。禁止直接續寫封存、拼接歷史或重新上傳相同分卷。
2. 檢查 Dots 是否已完成新 Release、重新下載與獨立環境重播。若仍待辦，先處理 L4，再處理 A1，每次一座庫。原外部重播覆蓋範圍維持原值直到有新證據。不要只看 writer 狀態、Release 排序或最新日誌。
3. 生產環境使用 Python 3.13.5、SQLite 3.46.1、Node 22.16.0 和 zstd 1.5.7。[一秒重現方法](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_ONE_SECOND.md)保留各項證據。新段的同模型外部重播與獨立求解器分列。未執行新生產時不要再跑昂貴前綴。

## M1 主線

- **現有證據**　自由海域固定區的兩段泥沙差距為 81.461138 和 104.836632 kg，嚴格縮小 FAIL。原始三解析度正式驗收仍待執行。[粗格重建](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_NEARFACE.md)和[侵蝕、沉降對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_DONOR.md)未能同時改善來源和輸運。停用這條單步修正路線。不得取用細格答案、調摩擦或放寬起點差。
- **AMR**　[原始粗化決策與對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_RELEASE.md)及[海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_DISCONNECT.md)已有可重現證據。23 個父格在細化後的第一個同步點都有水量差，6,736 次請求無可逆機會。保持細格。50 ms 對照已驗預排合併後的混合輸運及重播，未證明自動粗化及全域能量。只有新物理證據支持時才重訪合併機會。
- **下一項實作**　重讀原始能量驗收與既有帳本，從已封存 L1 的完整一秒開始。對照各步水深、床面、動量、摩擦耗散、孔隙交換、雨水、動床和邊界功的時間與單位。分開可直接重建、缺失或僅有上下界的項。只在支撐一致時移到 A1，逐一對應每對微步和粗細通量校正，防止同面重算。不能用零質量殘差或瞬時重映射的動能檢查替代整秒能量條件。
- **預算與停止**　單工作 180 秒，新輸出 100 MB 內。先用已核實的收據，若無法唯一重建必需項，明列第一處缺件，改在既有模型隔離重播中量測，逐筆核對不變的原始狀態與收據。超時就保存進度。若需改模型、原始驗收或信任邊界，依原批准制度處理。
- **防停滯**　泥沙近面方向第 2 輪後已停，正式差距沒有改善。AMR 取得實際混合海岸拒絕、海域斷開、隔離粗化後演化和原決策一致性證據，該項連續停滯 0。遊戲完成獨立雙村對照，連續停滯 0。保留此前短窗口追數、固定細格接縫不可達、無回流平衡與單獨摩擦路線的失敗。兩線分開計數，不以交接或新增報告重置。

## 電腦版遊戲

- 保留可單獨玩的《河谷一年》。從[兩村一河](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/audit/VILLAGES.md)和[實際水情](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/audit/RIVER.md)繼續。先在受控離線副本，測試角色、位置、消息到達與觀測世代變化時的交付邊界，切換後不得顯示前一角色資料。把合成觀察者和玩家可見資料分開，禁止把完整歷史交給連線角色。
- 真實水深只作當刻投影。若無完整持續時間、河段支撐及作物參數，不能由一秒海盆外推收成。後續可在隔離副本依既有提案測試運糧、在途、冪等及回滾。未獲批准不得變更 schema19 或寫入正式世界。
- 只驗電腦版。完整地圖和受限資料保持私人。SwiftShader 兩次逾時後不重複相同測法，待實體 GPU 分段量測啟動、首幀、縮放及選取。
