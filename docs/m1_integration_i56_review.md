# I56 — Native bedload and shared proportional opening donor payments

## 2026-12-17｜M1-I56 床載與共同開口供體比例支付（非正式准入）
報告 docs/m1_integration_i56_review.md。I55 handoff 582dd8634c0defb74d4e3ea3eca8090368727fd8。重新核對 v0.11 170 SHA/CRC、I33 438 payload SHA/CRC、380凍結positive來源、I46 15 payload SHA/CRC及兩來源DB SHA/integrity/FK，I55三程式git blob exact。重用I54 stage51，非fresh I36全DB恢復；Dots I46 VERIFIED_RESTORE、I45獨立證據與原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
新增 coupled.py/native_b.cjs：直接重用釘選M268 registry WP capacity及原生shear、I55 E/D、分層及孔隙水、I51共同FV、I48 integer carbon stage及Ledger。以實際polygon face長度及法向投影計算B，排除牆與海域端；E/B對同開口活動層、D/T對同開口懸沙做精確Fraction比例支付，不借用同微步入流，將FV預計T收據換為唯一實際支付T，不改水/動量面收據。單一材料、總床碳混合tag，非原生整數水泥沙權威或逐packet碳。
兩I46 snapshot獨立genesis，各2×1ms，39/114格，非零粗細面水32/16及床載8/8，E .12345394986067829/.09640272792438266kg，D 4.1051524341203666e-5/1.7730899817685838e-5kg，B .0001819675870861939/.00020319061179531353kg，T .00979830397056714/.006817478500245672kg；逐格水/孔隙/床/懸沙/碳收據重建exact，全局庫存與動量帳本exact，8 stale/超長拒絕DB bytes不變，重開重播exact，兩來源DB未變。未細化原生非零B demand 2/7筆數值exact（共享原生材料公式，非獨立完整解）；3000 seed56合成開口供體測試，逆序支付exact、超額比例截限及禁止入流再支付、重複ID拒絕，非實際全海岸強制cap測試。
3 tests兩次PASS 7.757/9.107s，物理輸出含head逐字一致；I55原版4 PASS 7.974s及歷史head exact。未聲稱受控效能提升；本輪採原生材料快取及每face一份支付，尚有E/D和B兩次Node程序開銷。無摩擦、動態海域重連、有限海域、真AMR/remap/subcycle/reflux、f4、新一秒或獨立環境驗收；E017/E018/M0/M1 NOT_ADMITTED，I45 6.044779%/306重播、歷史FAIL及原門檻保留。無新唯一DB/私人封存。下一步原生摩擦及動量/耗散對帳、動態海域重連與有限庫存，濕異質remap/子循環，再原始准入及M0/LC07；不重複已驗證短窗。提示詞VALID，不改main、不刪、不付費。

## Reproduction
Use I53 pinned preparation through 51, the same I33/I46 archives and I55 source. Python 3.13.5, Node 22.16.0. Use absolute paths and fresh temporary candidate databases.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=CHECKOUT/integration/i56:CHECKOUT/integration/i55:NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python CHECKOUT/integration/i56/test_coupled.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i55/test_layered.py NEW_STAGE/i46/candidate
```

I56 ran against the preserved rechecked I54 stage51. It projects native shear/capacity to arbitrary polygon normals; the reference checks nonzero B demands on unrefined native support, not a new independent continuum solution. It keeps I55's rain-first demand state and synchronous hydro; T is preliminary until proportional payment, then the shared sediment face receipt is replaced by actual payment. E/B withdraw from opening active material; D/T from opening suspension. Carbon tags are aggregate bed and suspension, not layer-specific. No incoming credit except subsequent explicit dry deposition. All source databases are read-only. The random pressure test exercises the cap helper, not a fully coupled high-demand coastal stress case. No friction, dynamic topology, finite sea, AMR/reflux, time subcycling, full one-second or independent environment qualification. No controlled speedup claimed. The first archive inspection used an incorrect manifest filename for v0.11 and was corrected to its SHA256SUMS.txt, with all 170 hashes verified. No new private archive needed.

## Evidence pins
- `integration/i56/coupled.py` `ea383815af9153ebb448930afcc63aba184488f7`
- `integration/i56/native_b.cjs` `f75075b1a1c222d9612d10305e04185d1cfacd69`
- `integration/i56/test_coupled.py` `fc096fc1d62e3984e90b5db8b079595f703a52ea`
- `integration/i56/test.log` `c54758a6e960175712fd272dddd4f515efde2060`
- `integration/i56/repeat.log` `5df12cf9df7f5e91ec347f564e3bae988bb4254a`
- `integration/i56/i55_regression.log` `3fb891b422ef0ec5b4ba1d781db98d3b7b2dd1a3`
