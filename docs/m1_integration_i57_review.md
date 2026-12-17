# I57 — Native bottom friction and bounded 10ms direct evolution diagnostic

## 2026-12-17｜M1-I57 原生底床摩擦與10ms連續演化瓶頸（非正式准入）
報告 docs/m1_integration_i57_review.md。I56 handoff 86d5a37f6104d461afffad2b50254ae7718de75d。v0.11 170 SHA/CRC、I33 438 payload SHA/CRC、380凍結positive來源、I46 15 payload SHA/CRC及兩來源DB SHA/integrity/FK重新核對，I55/I56各三程式git blob exact；保留stage51，非fresh I36全DB恢復。參照原E017/E018及M0/LC07規格，Dots I46 VERIFIED_RESTORE、I45獨立證據與原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
新增 friction.py/native_friction.cjs/coast_friction.py，釘選M268 registry SHA與原生兩處同一Manning公式，原生dt、G、n=.025，水力後孔隙前，binary64係數轉精確Fraction乘廣延動量；逐格摩擦impulse與rho=1000的動能減少非負，分開face/drag/pore/reset動量帳。重用I56支付、I55分層、I48碳帳本；隔離I57 step body從I56精確派生並保持原I56不變，後續宜共同hook減少重複程式。1002係數例(1000 seed57+乾/靜)，與Python同式獨立計算max abs 2.220446049250313e-16，非法乾動量及零dt拒絕；非獨立完整物理解。
兩I46 snapshot獨立genesis，各2×1ms，39/114格，非零粗細面水32/16及床載8/8，非零耗散格步76/191，摩擦動能損失.003373675383522015/.0026197994803047017 J。逐格水/床/懸沙/孔隙/碳及動量重建exact，全局守恆，8 stale/超長拒絕DB bytes不變，重開重播exact。2 tests兩次PASS 10.774/10.468s，物理行含head一致；I56原版3 PASS 10.587s歷史head exact。不是總能量守恆或受控加速。
另window_probe.py兩解析度各連續10×1ms direct演化PASS(exit0)，不是持久重播。最大分母bits 181→9523/361→11145；canonical state bytes 24565→69071/58713→142691；單步receipt bytes 56401→188563/155561→410937。實測數值/存檔膨脹為長時間障礙，未推算一秒結果。下一步提高固定精度+守恆餘數回饋、誤差預算及receipt/replay成本優先度，保留I57 exact獨立對照，平行動態海域/有限庫存，後續濕異質remap/subcycle與M0/LC07；不重複短窗或降低原門檻。無動態連通、有限海域、真AMR/reflux、f4、新一秒、獨立環境或完整能量驗收；E017/E018/M0/M1 NOT_ADMITTED，I45及歷史FAIL保留。無新唯一DB/私人封存。提示詞VALID，不改main、不刪、不付費。

## Reproduction
Use I53 pinned preparation through 51, I33/I46 archives, original I55/I56 source. Python 3.13.5, Node 22.16.0. Use absolute paths.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=CHECKOUT/integration/i57:CHECKOUT/integration/i56:CHECKOUT/integration/i55:NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python CHECKOUT/integration/i57/test_friction.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i56/test_coupled.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i57/window_probe.py NEW_STAGE/i46/candidate
```

Actual runs reused the rechecked I54 stage51. The I57 step body is a minimal derivative of pinned I56, which remains unchanged; a shared explicit hook is preferable in later consolidation. The native friction law is pinned to the registry and its expression, with a batched binary64 factor computation, then exact rational application to extensive discharge momentum. The reference factor comparison is independent Python evaluation of the same formula, not an independent hydrodynamic solver. Energy audit covers friction's surface kinetic energy only; bed potential, thermal, hydraulic energy and boundary energy are not fully audited. No changing the physics coefficients or tuning convergence. The direct 10ms probe is not a durable history or cross-resolution error test. Its raw log records state pins, canonical serialized byte counts, denominator bits and wall time. No controlled performance improvement claimed. Fixed mask, unlimited sea reset, no real AMR/reflux or new one-second, no admission. All candidate databases temporary and reproducible; no new unique private asset. A first container invocation rejected streaming before execution; retried normally. A transcription mismatch in the final window log line was corrected and local/remote blob verified before committing.

## Evidence pins
- `integration/i57/coast_friction.py` `ae2c1a2366722ddc48a434bdfd27854302677cf8`
- `integration/i57/friction.py` `147f37566a6e0785a51d9652085a35c23ec65cb5`
- `integration/i57/native_friction.cjs` `d844b06f2aad3c15faa7caf560a365887baf1d31`
- `integration/i57/test_friction.py` `1f9a62534fa3fea4913999aa6fdc1118f07ce880`
- `integration/i57/window_probe.py` `9eb0df9f79277f86c1076db7364a097fa9ad08aa`
- `integration/i57/test.log` `aca5276c00b01cd5e5ea9b8d59b73ff99e342426`
- `integration/i57/repeat.log` `e5e7b8fd883f501668ab96ff758fd4ce527b9372`
- `integration/i57/i56_regression.log` `467dc7e21bd468fe1ffd0547dabea369401cf99f`
- `integration/i57/window.log` `e9cbffd964f4d2905a3de4031073f490b71f659d`
