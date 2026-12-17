# I69 — exhaustive parallel original-model replay (not admitted)

## 2026-12-18｜M1-I69：I68 中網格全歷史平行原模型重播通過（非正式准入）
恢復 I68 c1500914a4141240494823397bfc9a117f0b54da，讀回 handoff 三文件及其 I68 指標、I68 三文件、政策、BBBB 索引/Release。Dots 已記錄 I68 VERIFIED_REMOTE_BYTES、8附件遠端核對、三DB精確恢復，原版完整重播仍 IN_PROGRESS（2026-12-17T16:21:25.728Z），不重傳，不冒稱 Dots 全重播。GPT 本地 I33/I62/I65/I66/I68 526 payload、v0.11 170 SHA/CRC、I68七卷重組126255081B及原SHA通過；三個現有DB bytes/SHA不變，非本輪私人遠端binary下載或新DB恢復。新 parallel_replay.py 使用原 I65 model_for、Ledger.next、choose及原 I58收據 audit，SQLite唯讀 immutable、釘選DB、四個獨立程序分段全覆蓋，每事件實際重演、canonical/hash、起源、段界、逐步守恆與累計出口；不修改模型或資料庫，不取代原串行驗收或獨立求解器，假定信任環境、固定檔案無並行寫入。10個拒絕控制PASS（含重新雜湊的假物理事件）。歷史 I65粗112步全重演/收據/既有science欄位完全一致，6.592s；原歷史19.746s非本輪控制比較，不宣稱加速倍率。I68 中網格464/464全事件重演及收據PASS、分段邊界精確、庫存殘差0、最大CFL0.06479088237795673、泥沙853325927047455ng、碳31743293022994ng，DB SHA d1c35a7575e29fb710059326fba07e329a1259fbf4dffd86265270ea1395b46d 不變，wall239.111s，四段42.581/89.668/161.515/238.408s，退出0。後期事件資料量大，四等事件段明顯不均；byte-balanced僅觀察提案，未採用。無新演化事件、無新唯一大型資產、無新私人封存；安全點仍I68粗1000/中464/細272ms。原一秒三解析度10%及嚴格縮小未執行、M1 NOT_ADMITTED；I63–65停滯紀錄保留，不重置。下一輪先核對Dots原串行完整重播，資格通過後只接續中細至原1秒，不重做粗，不再重複短窗研究；動態海岸有限海域、真AMR/reflux、E/M0/LC07仍待。統一政策與30/25/20/10/10/5不變；全球速度未實測。提示詞VALID。不改main、不刪、不付費。詳見 docs/m1_integration_i69_review.md。

## Reproduction
Restore pinned I33/I62/I65/I66/I68 using the original archive READMEs into a fresh workspace with sibling directories I33, I62, I65, I66, I67, I68, I69; the pinned I33 archive is at ../files/I33.zip. Copy integration/i69/*.py into I69. Python 3.13.5, Node 22.16.0, SQLite 3.46.1, assertions on, PYTHONHASHSEED=0, PYTHONDONTWRITEBYTECODE=1, PYTHONPATH=$PWD/I62/code:$PWD/I65. From workspace root:

```bash
python I69/test_parallel_replay.py
python I69/parallel_replay.py "$PWD" 1 "$PWD/I65/f1.sqlite" "$PWD/I65/f1.json" "$PWD/I69/f1_reference.json" --workers 4
python I69/parallel_replay.py "$PWD" 2 "$PWD/I68/f2.sqlite" "$PWD/I68/delta/f2/structural.json" "$PWD/I69/f2_replay.json" --workers 4
```
Use fresh result paths. The original serial verification remains required as specified by I68. No mutation or concurrent writer, no untrusted-process adversarial attestation. Evidence files are original execution JSON, no full engine speedup comparison. No active background process at handoff.
