# 待辦與停止條件｜2027-01-02

最新安全點見 [CURRENT.md](CURRENT.md) 和 [LATEST.json](LATEST.json)。M1 **NOT_ADMITTED**。兩個開發分支已完成遠端讀回。交接不代替全文指引、正式驗收或獨立驗證。

## 2027-01-01 先前的授權維護

四個公開分支的適格原創部分採用 [MITNC-1.1](docs/LICENSE_MIGRATION.md)。舊版發行與第三方權利保留。遊戲與交付兩個目錄的公開和私人 Git 樹一致。這次 main 授權僅適用這批授權文件。沒有新世界或大型資產，不重建封存。

- 上游 v1.1、專案新舊授權全文、三支原還原工具及四個分支宣告均通過核對。執行引擎分支的 `make verify-license`，另以 `tools/check_license.py` 核對其他分支。保留舊版還原工具的精確雜湊。
- 除兩支授權驗證工具，56 份程式只換標頭。補齊 I33、I62、I65、原運行包及河谷依賴後，66 項 Sea、5 項河谷、2 組授權測試及河谷資料重產比對通過。首次快速回歸因缺歷史庫跳過 test_original_rows。另核對 I66、I68、I70、I72 四批增量的雜湊、CRC 和內部清冊，依序復原到新副本。重跑快速回歸 16 項全部通過，零跳過。未重跑整批世界，不重設停滯輪數。

## 先確認保存狀態

1. 沿用原始 23 件與恢復依賴。檢查私人索引中的補充備份分支，核對兩份增量清冊、原始庫、末事件和工具版本。新一秒終點可由原封存加各自的增量在空目錄復原。禁止直接續寫封存、拼接歷史或重新上傳相同分卷。
2. 2026-12-28 Dots L4／A1 兩份 Release 的 24＋14 件大小和 SHA-256 均與讀回清冊一致。原前綴 672／816 ms 保留。兩庫重播前後的資料庫 SHA-256、末事件、1,001／1,020 列與五項零殘差相符。L4 收支 JSON 按排序及兩格縮排重建，末尾無 LF 為 6,954 bytes（605595e1），有 LF 為 6,955 bytes（4070daf0），恰為兩份紀錄的雜湊。兩庫皆為同模型、異環境從原點重播。獨立求解器仍待驗證。
3. 生產環境使用 Python 3.13.5、SQLite 3.46.1、Node 22.16.0 和 zstd 1.5.7。[一秒重現方法](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_ONE_SECOND.md)保留各項證據。新段的同模型外部重播與獨立求解器分列。未執行新生產時不要再跑昂貴前綴。

## M1 主線

- **現有證據**　自由海域固定區的兩段泥沙差距為 81.461138 和 104.836632 kg，嚴格縮小 FAIL。原始三解析度正式驗收仍待執行。[粗格重建](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_NEARFACE.md)和[侵蝕、沉降對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DONOR.md)未能同時改善來源和輸運。停用這條單步修正路線。不得取用細格答案、調摩擦或放寬起點差。
- **AMR**　[原始粗化決策與對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_RELEASE.md)及[海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_DISCONNECT.md)已有可重現證據。23 個父格在細化後的第一個同步點都有水量差，6,736 次請求無可逆機會。保持細格。舊預排對照與新試驗分開保留。
- **能量核算第 1 輪**　[已完成兩解析度水面帳](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/844aabdf4540dedce99f530820bdfcc7547b588e/integration/i73/SEA_ENERGY.md)，重建每格面交易、床面移動、摩擦、孔隙與捨入。完整物理能量仍未驗證。原生面收據從第 1 步就沒有逐面能量通量。不得把牆面衝量的代數分項當成外部功或把剩餘變化全轉為熱。
- **能量核算第 2 輪**　[方法、結果和重現指令](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8aa05301518fdfebb702542fcd27d289d8870955/integration/i73/SEA_FACE_ENERGY.md)。L1、L2 各 1,000 步，28 萬次面交易的兩側水量、兩軸動量和先前完整水面帳相符。牆面能量通量零。方格靜水、床階及濕潤前緣控制通過。四分與 Fan8 三角格因斜邊壓力付款有微小非零動量，保留逐位失敗。測試能重現此失敗。最後引擎回歸 97 項通過、零跳過，與物理准入分開記錄。
- **AMR 能量**　預排 50 ms、A1 舊 816 ms 原封存每次重映射及下一步分別核對 596、478 筆校正。切勿回退或改寫最新一秒世界。A1 核對 835 列鏈，重新推導 36 個事件。各父格重映射能量不變。第二子步超過 1e−10 J 的局部正餘項，預排 60 次均在粗格間，A1 樣本 46 次在粗格間、1 次在牆面。對相同面同步重算後超界為零。同一面兩子步相加，預排組有 60 次、A1 樣本有 47 次超過界線。不可從單面實驗推論泥沙根因。全能量 NOT_RUN。
- **防停滯審查**　[v0.11 防停滯審查](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8aa05301518fdfebb702542fcd27d289d8870955/integration/i73/M1_STALL_REVIEW.md)完成。原始 E018 的合成輸運前輪已補入獨立解析對照，尚無完整物理解法的獨立驗證。[E018 解析輸運與同步對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8aa05301518fdfebb702542fcd27d289d8870955/integration/i73/E018_REFERENCE.md)兩窗的首半步、來源起點及原收據均一致。刷新粗格使兩窗的超線面數由 2、5 各降到 0，基線及同步收支皆通過，總水面能差未呈一致改善。未改生產。
- [E017 與 E018 聯合輸運](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/02648c90883bbeb70c30e0754bd526dede645507/integration/i73/AMR_TRANSPORT.md)。12 組 32 ms 平床潰壩的 224 窗、2,900 次校正與重播通過。合併後固定遮罩的 106 窗與原對照相同。19 個追加細化列全在解析波前外，微量數值擴散會觸發選格。
- [自由海岸自行選格](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/02648c90883bbeb70c30e0754bd526dede645507/integration/i73/SEA_ADAPTIVE_CYCLE.md)。隔離動床案例從 25 格預選細化為 53 格，1 ms 自動合併至 46 格，37 ms 在另一處細化至 53 格。到 128 ms 增至 67 格。開局後 127 次決策與海岸選格器相符。新增子格與粗格的交界有 298 筆非零床載及各 34 筆非零懸浮物和懸浮碳。五項殘差為零，重開與無快取全量重播通過。原 A1 沒有自然合併。
- **下一項實作**　以既有選格收據區分 174 格次延後細化的動量表示與碳承載限制，找出首個受阻父格並核對守恆，不再延長同一短窗。若需改數值表示，先按原制度登記與核准。
- **預算與停止**　單工作 180 秒，新輸出 100 MB 內。先用已核實的收據，若無法唯一重建必需項，明列第一處缺件，改在既有模型隔離重播中量測，逐筆核對不變的原始狀態與收據。超時就保存進度。若需改模型、原始驗收或信任邊界，依原批准制度處理。
- **防停滯**　泥沙近面第 2 輪停止。最近三輪及本輪均無自由海域正式泥沙改善。局部面能量第 3 輪停止，不再延長同一統計。32 ms 兩方向動量誤差增大，均勻格也有反例。保留 128、256 ms 追加對照。本輪 AMR 串接有實質進展，正式泥沙沒有改善。遊戲連續停滯 0。保留短窗口、接縫、無回流及摩擦反例。

## 電腦版遊戲

- 從[八卷整合版](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/desktop)接續。已核對 13 份原檔及兩庫完整遊戲樹，不重傳。保留舊版存檔、區域擴充與家族樹。地圖、模型館及 I73 分開驗收。各卷獨立，模型展示不代表全部物件已放入城鎮。

- 保留可單獨玩的《河谷一年》。從[兩村一河](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/audit/VILLAGES.md)和[實際水情](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/61509b05668bfc9ba0e2cd411f92b3ce9546ed83/games/shanhe-v1/audit/RIVER.md)繼續。已驗角色、移動、送達、換檔取消、晚到舊讀取與合成隱藏事件。兩個入口已驗合成地塊毫米定位、細化與合併、舊回呼拒絕，200 個三角形與原生 T01 頂點順序相同。Chromium 131 回歸 8 份唯讀投影、10 份拒絕案例，Node 22 的 7 項存檔測試及 241 筆去重通過。兩庫 449＋30 檔逐一相符。 按「潰壩試驗」可逐步查看公開固定床解的 22 筆事件、6 代格網與逐格水深，棕線另列解析波前。兩個入口核對通過，切入時撤銷舊觀測。L1、L2 仍為分開的唯讀快照。 6 份可見投影另測不同鏡頭路徑，快照與選點不變。下一步在潰壩試驗依實際多邊形交集核對固定田區平均水深，保留範圍不足與時刻限制，勿外推農業年度。
- 真實水深只作當刻投影。若無完整持續時間、河段支撐及作物參數，不能由一秒海盆外推收成。後續可在隔離副本依既有提案測試運糧、在途、冪等及回滾。未獲批准不得變更 schema19 或寫入正式世界。
- 電腦版待測 Windows 啟動與實體 GPU。舊地圖 SwiftShader 兩次逾時仍保留。模型館分開測過軟體渲染。接著量測實機首幀、縮放、選取及人物進入場景。第三方權利待核，舊私人原包與正式世界繼續保密。
