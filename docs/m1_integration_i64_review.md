# I64 — spatial receipt diagnosis and uniform control interface

## 2026-12-17｜M1-I64：跨解析度收據分解、均勻網格入口與I63恢復驗證修正（非正式准入）
父I63 444f3a19a3e199478892e8e136e96138577b4f8c。遠端私人I62、I63均VERIFIED_RESTORE，I63遠端兩附件大小/SHA與索引相符，Dots恢復精確147288064B、125/125收據重播、零庫存殘差；其原驗證wrapper因JSON數字鍵排序與字串鍵排序不同先失敗，Dots只修本地比較後成功，非物理失敗。GPT本輪重核I33/I62/I63封存438+30+13內部payload、CRC及外SHA，v0.11外SHA/CRC；未新做I36恢復、私人binary遠端下載或I63完整物理重播。新verify_fields.py只對new_dt_counts正規化合法整數鍵及正計數，拒絕重複別名、非法型別/範圍、真計數差及其他雜湊差；9負控制PASS，verify_restored_v2保留原verify函數和所有其他欄位比較，未另跑完整新版wrapper。
三個釘選資料庫共992含genesis資料列逐筆canonical/hash/鏈/時鐘核對；六共同時間1/16/32/64/96/112ms的出口=跨海陸T淨額及懸浮量=E-D-dry-export均精確通過；不是新物理重播。112ms E=47.781199112745/80.421302614054/118.756410971326kg、export=13.350140401239/32.714488558104/58.749687930166kg、land→sea water=3.4004258223610737/3.294900590598861/3.166639269077663m³。初始表水46m³、海面3m²、界長4m相同；岸鄰陸地格面積2.5/1.25/.625m²非相同物理帶；碳初值仍752/790/798.5kg差異。水量接近而侵蝕/懸浮輸運強解析度敏感，非因果隔離；112ms 44.315468%及差距擴大仍FAIL。
重用I33既有E018 uniform_bed_diagnostic，prepare_uniform.py釘選I58原blob、僅替換新候選MODEL與均勻/混合入口dispatch，生成SHA 5947fead200b121438d23db6c31b0f7c191b1f937573c7c45f5b8e494f1d9586；不改祖先，獨立context，均勻25/100/400格從I60零時刻各3ms、原Ledger重播及9筆收據PASS、CFL<=.4、出口均0；三混合配置各一步與I58收據完全相同（state除MODEL/context相同），原I58均勻拒絕3/3重現。僅接口回歸非收斂驗收，未建立完整一秒運行入口/新版自適應重播驗收；不得拼接歷史。G1既有flat storage/invert/aperture exact測試通過；未整合非平床G1/M268，原fixture無共同角點/strip資訊不得憑空生成，下一步用相同原生均勻支撐長窗及既有M268截面、原生侵蝕剪應力與共同通量定位修正，仍需正式一秒、動態海岸有限海域、真AMR/reflux、M0/LC07。無受控加速或全球速度，E017/E018/M0/M1 NOT_ADMITTED；無新唯一大型資產，全部小測試可重建，不重傳I63。新權重25/20/20/15/15/5，提示詞VALID；不改main、不刪、不付費。

## Reproduction
Python 3.13.5 / Node 22.16.0 / SQLite 3.46.1. Restore exact I62 and I33, then I63 delta using the archived README. Use fresh directories, no ancestor writes.
```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=RESTORE_I62/code:CHECKOUT/integration/i63
python CHECKOUT/integration/i64/diagnose.py RESTORE_I62/overlay BASE/positive I33_ZIP RESTORE_I62/carbon RESTORE_I62/i59 RESTORE_I62/i61 RESTORE_I62/inputs RESTORE_I62/candidate RESTORED_I63_F4.sqlite
python CHECKOUT/integration/i64/test_integration.py RESTORE_I62/overlay BASE/positive I33_ZIP RESTORE_I62/carbon RESTORE_I62/i59 RESTORE_I62/i61 RESTORE_I62/inputs DELTA/f4_result.json
python CHECKOUT/integration/i64/verify_restored_v2.py RESTORE_I62/overlay BASE/positive I33_ZIP RESTORE_I62/carbon RESTORE_I62/i59 RESTORE_I62/i61 RESTORE_I62/inputs/f4.sqlite RESTORED_I63_F4.sqlite DELTA/f4_result.json
```
Last command is the new wrapper, not rerun this round. Dots completed the I63 replay with audit-only normalization. G1 flat equivalence is not a subgrid SWE coupling. Frozen M268 subgrid pressure tool is 1D strip reference; cannot directly replace the mixed polygon face law without mapping actual shared support and testing pressure/impulse. Uniform route reuses existing E018 shared finite-volume code, not a new solver or production activation. Test databases are temporary and reproducible, no new private archive. Diagnostic data is compact transcription of local raw output; all 18 windows recorded in diagnostic_summary.json. No performance improvement claim. Original formal gate remains unchanged.
