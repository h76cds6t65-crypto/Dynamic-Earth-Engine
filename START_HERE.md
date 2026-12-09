# Dynamic Earth Engine — 開發接續入口
固定公開入口：https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/handoff
本 ZIP 內的快照不是永遠最新；先讀 handoff 分支的 LATEST.json，再讀 WORK_IN_PROGRESS.md。不要依分支名稱大小、聊天時間或文件名稱猜最新版本。若連線失敗，使用最後已核對的完整 ZIP，清楚標明離線與落後風險。
原始規格：guidance/Dynamic_Earth_Engine_v0.11.zip（SHA256 2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99）；完整原始 ZIP 保留，先閱讀 05_Continuation.md、README、73/78、75/76/77/79 及 OPT01–10，按本階段回讀相關科學規格。不要用本摘要取代規格。公開版本可能只含程式及公開證據；原規格 ZIP 與完整證據另在使用者檔案庫。
恢復順序：1. 核對固定入口記載的完整 Git SHA；2. 找到同版本 ZIP 及外部 SHA256，核對內部 SHA256SUMS.txt；3. 讀 gate review、fixture、raw logs、尚未完成的工作；4. 在乾淨副本補測/接續，不改歷史；5. 每個安全小節點先保存可復現源碼、命令、狀態與原始輸出，再提交版本、讀回核對，最後原子更新 handoff 指標。不得將未測試、未發布或不完整結果冒充完成。無法找回的未持久化內容只能重做最小缺段。
本專案獨立於自成之境，不改 main 或其他 repo，不啟用付費算力。原 331 E、13 PLAY NOT_RUN；E299 BLOCKED，M1 15.72% 未通過。SHA256 證明內容一致而不是科學驗收或身分簽名。

永久規則（使用者 2026-12-09 確認）：每輪必須保留 handoff 固定入口，不得刪除、覆蓋歷史或將尚未驗證的 WIP 標為 latest_verified。更新指標採預期父提交校驗，不強制推送；先保存小階段來源、測試原始輸出及封存校驗，驗證後再推進。此規則不保證未存檔的工作可恢復。

2026-12-09 使用者確認後續螺旋式開發，詳見 DEVELOPMENT_DIRECTION.md：60% 物理、30% 微型世界及地圖、10% 基礎工具；先求小而完整，再求大而精確。保留原始規格、科學驗收及依賴，不以診斷地圖冒充放行。

2026-12-09 現實觀測比對要求已增補至 DEVELOPMENT_DIRECTION.md；每次真實性聲明須依資料來源、適用域與獨立驗證證據，不以合成守恆代替實地驗收。

2026-12-09 使用者確認宏觀統計約束與多尺度物理驗證原則，見 MACRO_VALIDATION_PRINCIPLES.md；先查閱再進行任何真實性校準或驗收，保留原始資料、分層/排除理由與獨立驗證。

2026-12-09 使用者確認保留自主核心、借鑑成熟科學模型，詳見 SCIENTIFIC_MODEL_REUSE.md；先讀取方法/授權/比較規則，不得以外部求解器取代權威核心或跳過驗收。

2026-12-09 難題暫緩及回訪規則見 BLOCKER_ROTATION_POLICY.md；三次有效嘗試後評估轉移，保留阻斷與回訪條件。


2026-12-10 使用者確認避免重複開發及恢復水流研究：見 REUSE_AND_WATER_RESUMPTION.md。先盤點既有證據，從 M0R36 W01 有限通過接續 W02 非平坦河床靜水平衡；歷史暫緩紀錄保留，此次同意僅解除研究暫緩，不代表正式啟用。真實 DEM 下載另行安排。
