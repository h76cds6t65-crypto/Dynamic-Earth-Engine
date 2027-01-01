# 待辦與停止條件｜2027-01-01

最新安全點見 [CURRENT.md](CURRENT.md) 和 [LATEST.json](LATEST.json)。M1 **NOT_ADMITTED**。兩個開發分支已完成遠端讀回。交接不代替全文指引、正式驗收或獨立驗證。

## 2027-01-01 授權維護

四個公開分支的適格原創部分採用 [MITNC-1.1](docs/LICENSE_MIGRATION.md)。舊版發行與第三方權利保留。遊戲與交付兩個目錄的公開和私人 Git 樹一致。這次 main 授權僅適用這批授權文件。沒有新世界或大型資產，不重建封存。

- 上游 v1.1、專案新舊授權全文、三支原還原工具及四個分支宣告均通過核對。執行引擎分支的 `make verify-license`，另以 `tools/check_license.py` 核對其他分支。保留舊版還原工具的精確雜湊。
- 除兩支授權驗證工具，56 份程式只換標頭。補齊 I33、I62、I65、原運行包及河谷依賴後，66 項 Sea、5 項河谷、2 組授權測試及河谷資料重產比對通過。首次快速回歸因缺歷史庫跳過 test_original_rows。另核對 I66、I68、I70、I72 四批增量的雜湊、CRC 和內部清冊，依序復原到新副本。重跑快速回歸 16 項全部通過，零跳過。未重跑整批世界，不重設停滯輪數。

## 先確認保存狀態

1. 沿用原始 23 件與恢復依賴。檢查私人索引中的補充備份分支，核對兩份增量清冊、原始庫、末事件和工具版本。新一秒終點可由原封存加各自的增量在空目錄復原。禁止直接續寫封存、拼接歷史或重新上傳相同分卷。
2. 2026-12-28 Dots L4／A1 兩份 Release 的 24＋14 件大小和 SHA-256 均與讀回清冊一致。原前綴 672／816 ms 保留。兩庫重播前後的資料庫 SHA-256、末事件、1,001／1,020 列與五項零殘差相符。L4 收支 JSON 按排序及兩格縮排重建，末尾無 LF 為 6,954 bytes（605595e1），有 LF 為 6,955 bytes（4070daf0），恰為兩份紀錄的雜湊。兩庫皆為同模型、異環境從原點重播。獨立求解器仍待驗證。
3. 生產環境使用 Python 3.13.5、SQLite 3.46.1、Node 22.16.0 和 zstd 1.5.7。[一秒重現方法](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_ONE_SECOND.md)保留各項證據。新段的同模型外部重播與獨立求解器分列。未執行新生產時不要再跑昂貴前綴。

## M1 主線

- **現有證據**　自由海域固定區的兩段泥沙差距為 81.461138 和 104.836632 kg，嚴格縮小 FAIL。原始三解析度正式驗收仍待執行。[粗格重建](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_NEARFACE.md)和[侵蝕、沉降對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DONOR.md)未能同時改善來源和輸運。停用這條單步修正路線。不得取用細格答案、調摩擦或放寬起點差。
- **AMR**　[原始粗化決策與對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_RELEASE.md)及[海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DISCONNECT.md)已有可重現證據。23 個父格在細化後的第一個同步點都有水量差，6,736 次請求無可逆機會。保持細格。50 ms 對照已驗預排合併後的混合輸運及重播，未證明自動粗化及全域能量。只有新物理證據支持時才重訪合併機會。
- **能量核算第 1 輪**　[已完成兩解析度水面帳](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_ENERGY.md)，重建每格面交易、床面移動、摩擦、孔隙與捨入。完整物理能量仍未驗證。原生面收據從第 1 步就沒有逐面能量通量。不得把牆面衝量的代數分項當成外部功或把剩餘變化全轉為熱。
- **下一項實作**　回查 E018 既有通量、靜水平衡及乾濕邊界對照。預先寫明能量定義與壓力功的離散方式，用反射牆靜水、床階與乾濕對照驗證。優先重用既有求解器和全秒 L1 證據。若插入唯讀量測，須逐筆核對修改前後的原始狀態與收據。通過才移到 L2 與 A1，分開時間子步和通量校正。
- **預算與停止**　單工作 180 秒，新輸出 100 MB 內。先用已核實的收據，若無法唯一重建必需項，明列第一處缺件，改在既有模型隔離重播中量測，逐筆核對不變的原始狀態與收據。超時就保存進度。若需改模型、原始驗收或信任邊界，依原批准制度處理。
- **防停滯**　泥沙近面方向第 2 輪後已停，正式差距沒有改善。AMR 取得實際混合海岸拒絕、海域斷開、隔離粗化後演化和原決策一致性證據，該項連續停滯 0。遊戲完成八卷家族樹與收據隔離，連續停滯 0。保留此前短窗口追數、固定細格接縫不可達、無回流平衡與單獨摩擦路線的失敗。兩線分開計數，不以交接或新增報告重置。

## 電腦版遊戲

- 從[八卷整合版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/b6721d41f8327ac608bc7f31a932933b6417e8b1/games/shanhe-v1/desktop)接續。已核對 13 份原檔及兩庫完整遊戲樹，不重傳。保留舊版存檔、區域擴充與家族樹。地圖、模型館及 I73 分開驗收。各卷獨立，模型展示不代表全部物件已放入城鎮。

- 保留可單獨玩的《河谷一年》。從[兩村一河](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b6721d41f8327ac608bc7f31a932933b6417e8b1/games/shanhe-v1/audit/VILLAGES.md)和[實際水情](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b6721d41f8327ac608bc7f31a932933b6417e8b1/games/shanhe-v1/audit/RIVER.md)繼續。已驗角色、移動、送達、換檔取消、晚到舊讀取與合成隱藏事件。下一步在隔離副本驗證地塊按地面座標跨網格世代重新定位及舊格號拒絕。另在實體桌面驗隱藏分頁。把合成觀察者和玩家可見資料分開，禁止把完整歷史交給連線角色。
- 真實水深只作當刻投影。若無完整持續時間、河段支撐及作物參數，不能由一秒海盆外推收成。後續可在隔離副本依既有提案測試運糧、在途、冪等及回滾。未獲批准不得變更 schema19 或寫入正式世界。
- 電腦版待測 Windows 啟動與實體 GPU。舊地圖 SwiftShader 兩次逾時仍保留。模型館分開測過軟體渲染。接著量測實機首幀、縮放、選取及人物進入場景。第三方權利待核，舊私人原包與正式世界繼續保密。
