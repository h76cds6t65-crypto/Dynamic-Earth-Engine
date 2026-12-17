# I55 — Pinned native local E/D and layered/pore feedback on common mixed coast

## 2026-12-17｜M1-I55 原生E/D與混合海岸分層動床/孔隙水候選（非正式准入）
報告 docs/m1_integration_i55_review.md。I54 handoff 55e491f0ed8b1e2073153b6f660327abfa5d5f02。GPT實際使用保留I54 stage51，核對I33 438 payload CRC/SHA、380凍結positive bytes、I46 15 payload CRC/SHA與兩DB原SHA/integrity/FK、v0.11 170 SHA/CRC及原E017/E018規格。非fresh I36全DB恢復；私人遠端binary下載NOT_RUN。Dots I46 VERIFIED_RESTORE、I45獨立證據/原v0.11遠端metadata一致。I53–54歷史證據保留。
新增integration/i55/layered.py及native_local.cjs：釘選M268 registry SHA並直接抽取原生E/D公式，重用I51幾何、R02共同FV及I48 opening donor integer carbon stage、Ledger。精確Fraction水/固體/分層幾何、整數碳；原生top-first活動層支付、phi=.4新沉積、target補充/重分類、孔隙釋放及有限地表充填、動床回饋下一微步、雨及固定stage海域reset。固定海域連通性在實際mesh重新檢查，不相容拒絕。T先占開口懸沙，D僅用剩餘，不得花費同微步入流/侵蝕；E受開口活動層限制。不同於原生E/B及D/T同步比例支付，尚無B、摩擦，非原生整數水泥沙權威；碳是總床混合tag非逐packet。初始孔隙整數轉換僅允許1ng誤差，演化後精確cap。無動態海域重連/有限海域、AMR/remap/subcycle。
兩I46 snapshot獨立相對時間0，各2×1ms，39/114格，mixed非零水32/16、非零床高變化cell-step16/24，侵蝕.12345394968961218/.09640272754409183kg，沉積4.105152432713769e-5/1.773089978286116e-5kg，孔隙釋放3.0562160161936403e-5/2.3868972267250633e-5m3，實際snapshot充填僅極小量；獨立合成缺水孔隙初始條件充填.000998160417073729m3。兩DB逐格水/懸沙/床/孔隙與碳收據重建exact、全局守恆與動量帳本exact，8 stale/超時長請求拒絕DB bytes不變，重開重播exact；兩來源DB不變。未細化原生網格對照220 E/D demand (44/176)最大abs差2.082e-17/1.735e-18kg，local demand容差1e-12 relative/1e-18kg absolute，非獨立完整物理解或正式收斂。負向活動層超額、非法碳、固定海域不匹配均拒絕。4 tests兩次PASS 7.239/5.910s，物理輸出含head逐字一致；I51原版3 PASS 2.396s及原head不變。初步3測試PASS但test DB讀取connection ResourceWarning，已修正closing；首次探索import缺少argv拒絕，無物理FAIL。無對照加速；未執行本候選半步/長時/f4/原始一秒或獨立環境。E017/E018/M0/M1 NOT_ADMITTED；I45 6.044779%/306重播及歷史FAIL保留。無新唯一DB/私人封存。下一步B實際共享face需求及E/B、D/T共同開口供體，摩擦與海岸重連/有限海域，再異質濕床安全remap/子循環及M0；不重複已驗證短窗。提示詞VALID，不改main、不刪、不付費。

## Reproduction
Use the exact I53 staged sources through 51 with the preserved I33 and I46 archives, Python 3.13.5 and Node 22.16.0. Use absolute paths. The I55 module and CJS bridge must remain in the same directory.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=CHECKOUT/integration/i55:NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python CHECKOUT/integration/i55/test_layered.py NEW_STAGE/i46/candidate
python NEW_STAGE/overlay/tests/test_coast_mixed_surface.py NEW_STAGE/i46/candidate
```

Actual runs used the preserved, rechecked I54 stage51. E/D demands use the original pinned M268 material registry and law; layer reclassification is the single-material exact-rational counterpart of native order. T has first claim on opening suspension; D has the remainder. This is deliberately a different split candidate from native simultaneous proportional payment and does not claim native equivalence. No bedload, friction, dynamic coastline connectivity, finite ocean inventory, per-layer carbon, AMR/reflux or independent continuum reference. The fixed mask check is a millimetre-convention candidate guard, not dynamic topology support. Actual projected snapshots show measurable release but only rounding-scale fill; the separate conservative synthetic test establishes finite fill. All tests are local, not independent hardware admission. The original E017/E018 and one-second acceptance requirements are unchanged. Raw logs include elapsed time (not controlled speed comparisons). No new unique databases. The prior exploration lacked a required argv; a preliminary three-test run passed with SQLite ResourceWarnings, fixed by explicit connection close before the recorded four-test runs.

## Evidence pins
- `integration/i55/layered.py` `55fba85e69bd6d87d9c382e4da1e0f686eca447f`
- `integration/i55/native_local.cjs` `a97078acd4f605197ed894d3ae7e07c229a10466`
- `integration/i55/test_layered.py` `112b40d28db268a06ff8d49fbd9252cb1d153753`
- `integration/i55/test2.log` `08ec5ffbc6bfa41fd17d80f9eba7563d745d2abb`
- `integration/i55/repeat.log` `bae73b2d2e4acb435a173ba36485066c819219e9`
- `integration/i55/i51_regression.log` `936405247ca03075b610324c98d05bf121e4897d`
