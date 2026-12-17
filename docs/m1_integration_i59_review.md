# I59 — Atomic batches and 100ms durable I58 continuation

## 2026-12-17｜M1-I59 原子批次帳本與兩解析度100ms持久演化（非正式准入）
報告 docs/m1_integration_i59_review.md。I58 handoff cf26428d083989e5eccf989b9c3d746e8fe50fe9。核對原v0.11 170 SHA/CRC、I33 438 payload及380 positive來源、I46 15 payload、兩來源DB SHA/integrity/FK、I55–I58 Python程式雜湊；重用stage51，非fresh I36全世界恢復。Dots I46 VERIFIED_RESTORE、I45既有獨立證據及原v0.11遠端metadata核對；GPT遠端binary下載NOT_RUN。
不改I58物理，新增BatchLedger繼承原Ledger，BEGIN IMMEDIATE內完整opening replay一次，再執行1–128個原格式advance事件，逐步opening hash、每筆原canonical hash及收據保存，任一步拒絕則整批rollback；未啟用可信checkpoint跳過歷史。3個合成測試PASS 4.551s，10步原逐筆55次model calls對批次10次，逐筆內容與hash完全相同，8個拒絕含中途故障、過期、篡改、非法參數；子程序實際exit81/82提交前後恢復0/3事件。初次fork測試也PASS但有DeprecationWarning，改用subprocess重測。非物理海岸斷電驗收，非全引擎加速比例。
兩I46 snapshot獨立genesis，沿原I58連續30+70筆1ms批次，f1/f2 39/114格，各100ms持久歷史。兩原Ledger重新開啟完整重播100/100，另逐步獨立物質/動量/碳/餘數收據核對合計200筆，庫存殘差exact 0、取消subunits 0；3ms event hash與I58原持久歷史exact，30ms state pin與I58原direct歷史exact，無拼接。f1/f2最大分母160/197 bits，state max68563/123840 B，receipt max74236/206422 B，DB 11554816/26419200 B；批次提交11.2028+35.0980s/14.0476+86.6708s，原完整重播68.4393/70.0175s，並行環境非受控測速。100ms累計gross E66.870148/72.926416kg、B.334624/.574626kg，非原始跨解析度驗收。前10ms I57獨立於候選的精確對照歷史head exact；碳單格床/懸沙及累計出口最大abs差2/2/1及3/1/1ng，床/懸沙L1最大4/4及4/5ng。不是長期碳誤差保證。
新私人候選封存 M1_I59_100ms_CANDIDATE.zip 8318938 B SHA256 b82c8d152b95aaf64ef54aae715399a1ea1dda482e223455464bfbb491b3093b，9 payload，內manifest SHA256 cca6a08e0c394773736c5b684730698962677aa0b6888818c3ae39a022ab3e07，不需分卷。解壓後全部SHA/CRC/成員集合、兩DB完整性/FK/101筆含genesis及末head exact。完整物理重播在同bytes原DB完成，恢復副本只做bytes/schema/head，Dots待傳/遠端回讀/獨立重播（PENDING_TRANSFER）。I59候選不是I36世界增量，不覆蓋原世界。新archive不放公開庫。
無f4、新一秒、完整長期誤差預算、動量餘數回饋、動態海岸/有限海域、真AMR/reflux、獨立環境或M0/LC07新驗收。E017/E018/M0/M1 NOT_ADMITTED，保留I45 6.044779%/306及歷史FAIL。下一步使用同I58物理及I59持久候選，優先f4來源與原始收斂規格、延長至一秒、重播與存檔成本，並推進動態海域/有限庫存、濕異質AMR及M0/LC07；不降低門檻。提示詞VALID，不改main、不刪、不付費。

## Reproduction and restore
Use the pinned I53 preparation through 51 from I33/I46 archives, exact I55–I58 sources and Python 3.13.5 / Node 22.16.0. The original physics is unchanged. Set absolute paths.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=CHECKOUT/integration/i59:CHECKOUT/integration/i58:CHECKOUT/integration/i57:CHECKOUT/integration/i56:CHECKOUT/integration/i55:NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python CHECKOUT/integration/i59/test_batch.py
python CHECKOUT/integration/i59/window.py NEW_STAGE/i46/candidate 1 NEW_F1.sqlite --steps 100
python CHECKOUT/integration/i59/window.py NEW_STAGE/i46/candidate 2 NEW_F2.sqlite --steps 100
python CHECKOUT/integration/i59/verify_checkpoint.py NEW_STAGE/i46/candidate RESTORED_ARCHIVE/candidate
```

The fresh window commands produce new candidates and refuse existing destinations. For archive restore, first check the private outer manifest, archive SHA256, CRC, exact member set and all nine member hashes, extract to a new directory, then use verify_checkpoint.py without --bytes-only for complete replay and receipt reconstruction. The read-only verifier was locally run with --bytes-only on the extracted archive; full original Ledger replay and all receipt audits were performed on the original byte-identical two DBs. Dots should execute full verifier independently. A first streaming invocation was rejected before execution, normal invocation completed. Initial synthetic fork test passed with a warning, replaced by separate subprocess before recorded final test. No claim of independent hardware qualification or controlled wall-time speedup. Batch amortizes opening verification without discarding any event; it is not a persistent checkpoint-trust scheme, so long-history full replays remain expensive. Same I58 state trajectory, no numerical/physical change; 100ms is not formal one-second or resolution convergence. Carbon reference comparison limited to ten paired steps. Private archive pending transfer, no publication of database bytes.

## Evidence pins
- `integration/i59/batch_ledger.py` `03f194735b2ad1528e620b8069d10d53069cfeca`
- `integration/i59/window.py` `a37e29246cca363890e5d3105447167cdc25825e`
- `integration/i59/test_batch.py` `3b7e2adbcc2c77b9787d7a4c0fd6eada04cc65d2`
- `integration/i59/test.log` `92a3a24b35a10c07f20ec1d57879d15a9af58743`
- `integration/i59/verify_checkpoint.py` `8a5770b95c895ff371f8327496e7144331123691`
- `integration/i59/restore.log` `0f7f3f667307989fcb412a9468810107523997cf`
- `integration/i59/f1.log` `55904df1aa62e6fa99d58718f857e3fbc83810b7`
- `integration/i59/f2.log` `ee530868c6aab40d546e2daf55c5609faba771d1`
