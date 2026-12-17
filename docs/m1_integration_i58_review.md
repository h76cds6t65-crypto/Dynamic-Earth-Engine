# I58 — Bounded sediment transfer feedback and momentum lattice

## 2026-12-17｜M1-I58 有限精度泥沙支付與餘數回饋、30ms實際連續演化（非正式准入）
報告 docs/m1_integration_i58_review.md。I57 handoff adc69255865a190fff22c1ae9b64ad5a89d8107e。本輪核對原v0.11 170 SHA/CRC、I33 438 payload SHA/CRC與380 positive來源、I46 15 payload SHA/CRC及兩來源DB原SHA/integrity/FK；I57五程式git blob exact。保留stage51，非fresh I36完整DB恢復；Dots I46 VERIFIED_RESTORE、I45獨立證據及原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
重用凍結mixed_quantum_feedback_candidate.integer_proposals、I56比例開口供體及I57共同海岸物理、I48碳帳。新增bounded.py：E/B/D/T實際支付整數ng，固定2^32 subunits/ng的方向/供體綁定餘數，需求次單位向下量化，原開口庫存不截斷；受限供體fallback floor_cap並明記取消餘數、停用方向取消；無同微步入流信用。每筆支付對原比例需求誤差<1ng、需求次單位誤差<1/(10^12*2^32)kg。乾床沉積仍可能為原精確off-lattice庫存。廣延動量向零截至1e-15 m4/s，逐格數值impulse與摩擦/孔隙/海域分帳，非動量餘數回饋；仍有精確Fraction水/幾何及一階需求。無全固定精度或任意長時分母上界證明。
3000 seed58合成次ng供體E/B壓力例，9000收據mode 6764 feedback/2236 floor_cap，逆序一致、禁止入流信用及餘數等式；實際D/T亦逐步獨立重建。兩I46 snapshot獨立genesis，3×1ms持久化測試，逐格水/床/懸沙/孔隙/碳/動量/餘數帳exact，2 stale拒絕DB bytes不變，重開完整重播PASS。2 tests 15.621s；I57原版2 tests PASS 11.914s歷史head exact。
相同初始stock、獨立I57/I58兩歷史各10ms，39/114格；I57兩head與歷史exact。10ms最大分母bits 9523→158/11145→197；state bytes 69071→24005/142691→45134，receipt 188563→70056/410937→180142。十步最大單格abs懸沙差2.01645/2.60546ng、總床2.08004/1.89711ng、水5.35678e-16/4.99151e-16m3、床高1.04301e-14/3.53142e-14m；每步四類gross總量最大abs差7.59126/9.37612ng。單次計時I58 2.22593/2.97798s、I57 2.51536/3.10700s（僅step含pin，不含audit；非受控全引擎測速）。
同一I58歷史各延至30×1ms direct PASS，60逐步獨立收據核對exact，最大分母160/197bits，state max32078/59026 bytes、receipt max70959/206422 bytes，step累計7.00148/10.64981s，實際取消subunits=0；僅合成案例強制cap。30ms非持久重播或I57對照（對照10ms）；未測碳tag跨候選誤差、長期誤差預算、動態海岸/有限海域、真AMR/remap/subcycle、f4、新一秒或獨立環境。E017/E018/M0/M1 NOT_ADMITTED；I45原6.044779%/306證據與歷史FAIL保留，無拼接，未改門檻。下一步優先延長bounded候選並評估完整原始一秒、動量餘數與碳對照誤差、帳本重播成本，平行動態海域/有限庫存與濕異質AMR及M0/LC07；不重複已驗證短窗。無新唯一DB/私人封存。提示詞VALID，不改main、不刪、不付費。

## Reproduction
Use I53 source preparation through 51, original I33/I46 archives and I55–I57 source. Python 3.13.5, Node 22.16.0. Use absolute paths.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=CHECKOUT/integration/i58:CHECKOUT/integration/i57:CHECKOUT/integration/i56:CHECKOUT/integration/i55:NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python CHECKOUT/integration/i58/test_bounded.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i57/test_friction.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i58/compare.py NEW_STAGE/i46/candidate
```

Actual runs reused the rechecked I54 stage51. The I58 step body is a minimal derivative of pinned I57, which remains unchanged. In the candidate, the original proportional cap precedes conversion to fixed subunits, reuse of integer_proposals and integer-ng settlement; debt is numerical history, not inventory. Floor-cap fallback and inactive cancellation are explicit. The initial stock is not rounded; exact dry deposition and water/geometry remain rational. Momentum truncation is separately accounted, not momentum carry or a proof of total energy conservation. Per-proposal subunit loss is <1/(NG*SUB) kg and actual payment error from capped ideal <1ng in audited cases. The test audits receipts against actual capped ideal, not a theoretical long-term error guarantee. 3000 synthetic cap cases cover E/B with a zero-stock return donor; actual D/T are audited in coastal tests. The 30ms direct history is the same I58 history through 10ms and onward, not spliced. Both I57 independent-from-candidate exact-rational reference heads match the previous I57 log. Not an independent hydrodynamic solver. Error vector order: surface water m3, x/y extensive momentum m4/s, suspension kg, total bed kg, pore water m3, bed height m. Maximum error over the ten paired steps, not solely the final state. No carbon-tag difference metrics between solvers. Timing excludes audit, is single paired run, not a controlled speedup. Receipt byte sizes are canonical JSON bytes, not database disk usage. No f4, full one-second, dynamic topology, finite sea, true AMR or independent formal admission. A first streaming tool call was rejected before the compare script was created; normal invocation ran successfully with a 30-step diagnostic window rather than an attempted 50-step window. No lost history. No unique new private archive.

## Evidence pins
- `integration/i58/bounded.py` `840c6bf2b35b0374dd6df17d9c57a740c61896d0`
- `integration/i58/test_bounded.py` `dc0d1b56a6a259708aa83fc0a679d8963d174299`
- `integration/i58/compare.py` `14ceb0afdfb2707f27e47d50a77dfc43a6eeba15`
- `integration/i58/test.log` `3ca553832bdff570397935cb3a0e4ef9c05be68b`
- `integration/i58/compare.log` `36ff5538484960ffc0fc3d54df655ab7ee28744b`
- `integration/i58/i57_regression.log` `3743122557cd0a2e07af165aaefbec2c223604fa`
