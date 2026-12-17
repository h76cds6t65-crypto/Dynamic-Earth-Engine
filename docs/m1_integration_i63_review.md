# I63 — CFL adaptive continuation of I62 fine candidate

## 2026-12-17｜M1-I63：CFL 自適應接續與共同112ms出口診斷（非正式准入）
父I62 0052155f32d86e8284af1a5ca260a73177ffc95c；遠端私人I62仍PENDING_TRANSFER、最新已完成I59備份保留。從本地封存恢復I62/I33，30+438 payload SHA/CRC一致，v0.11/I46/I59外SHA/CRC一致；非新I36世界恢復、非私人遠端下載。重用I62 rate_for與既有CFL拒絕原則、I58原物理及I61 session ledger；只在候選dt超0.4時減半，整數ns、1ms同步邊界、原solver守門保持，其他錯誤整批rollback。3合成測試PASS（含非CFL錯誤回滾、過期、外部篡改、非法rate/min ns、原Ledger重播）。細網格512格I62原庫副本96→112ms，97筆含genesis舊row逐字一致；29新事件=3×1ms+26×0.5ms，兩批16/13步，最大CFL .3999883827191198；新歷史125事件原Ledger完整重播與125收據、步長重新計算、出口及物質庫存精確稽核PASS。首次批次含96步opening replay，150.824s成功提交、150.267s完整重播、250.456s含稽核；非受控加速。短窗99→100ms兩個0.5ms對四個0.25ms泥沙出口1.140318578939/1.142443701056kg、差0.186015%，非長時誤差界。共同112ms從I62已驗證f1/f2歷史及I63新f4取13.350140401239/32.714488558104/58.749687930166kg，差距19.364348156865→26.035199372062kg，mid-fine相對44.315468%，嚴格縮小FAIL，非原始一秒門檻。明確保留失敗、靜態混合支撐與固定海岸限域；E017/E018/M0/M1 NOT_ADMITTED。
保存精確29事件delta，I62 f4副本重建147288064B SHA 24a8981c50c5f8965248773396af752ea58072a1d8c91deb1efd856b1c7894c4；截斷delta拒絕且無公開不完整目的檔，ZIP解壓後再恢復exact。新封存M1_I63_fine_adaptive_DELTA.zip 9646658B SHA 0d41742cc206097323880f5dd7b54ac63c95da20e9f4a8cde2f9a0f287f74c98，13 payload CRC/SHA通過，不分卷；依賴I62與I33，Dots待交付及恢復副本獨立完整重播。先確保I62私人備份，不重傳已核實附件。下一步優先既有次網格/通量/原生地形支撐差異診斷及實際整合，保留候選；一般多段自適應重播接口仍需擴展（本輪verify釘選原96ms固定前綴和112ms目標）。原一秒門檻不變，動態海岸/有限庫存、真AMR、M0/LC07待。新版權重25/20/20/15/15/5，提示詞VALID；不修改main、不刪、不付費。


## Reproduction and limitations
I62 exact parent, I33 frozen positive sources, Python 3.13.5, Node 22.16.0, SQLite 3.46.1. Use I62 archive's verified overlays and runner paths. I63 adaptive_coast.py invokes I62 rate_for, which computes the actual hydrostatic face rate including candidate rain. No solver or coefficients changed. Original event format and hash chain remain. Check actual receipt CFL agrees with predictor and retains original solver check; if any failure, whole current batch is rolled back. The current verifier is scoped to the original fixed-dt prefix and one adaptive target, not arbitrary segmented adaptive histories. No full global performance or one-second gate claim. The half-vs-quarter diagnostic starts from the same pinned 99ms state and is not a separate exact physical solution. Common112 export values are from exact hashed databases, coarse/mid prior I62 verification not newly physically replayed this round. Restore script matches this exact batch grouping of 16/13 and uses same runtime; stages into a temporary path and publishes only after exact DB bytes check. Independent full replay on restored copy remains for Dots.

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=RESTORE/code
python CHECKOUT/integration/i63/adaptive_coast.py RESTORE/overlay BASE/positive I33_ZIP RESTORE/carbon RESTORE/i59 RESTORE/i61 RESTORE/inputs/f4.sqlite RESTORE/candidate/f4.sqlite NEW_F4.sqlite RESULT.json 4 7e1de3da2f277c035dbecaa80a4a0346d5b39068a2fe316f53cccd5ce4818426 '[96,0,96000000,"a22886d068cacc42d84d34106f8f8d18cf5ba03146496cc1ed5cdc82da7fe696"]' --target 112000000
python CHECKOUT/integration/i63/restore_delta.py RESTORE/candidate/f4.sqlite DELTA/delta.jsonl DELTA/f4_result.json RESTORED_F4.sqlite
python CHECKOUT/integration/i63/verify_restored.py RESTORE/overlay BASE/positive I33_ZIP RESTORE/carbon RESTORE/i59 RESTORE/i61 RESTORE/inputs/f4.sqlite RESTORED_F4.sqlite DELTA/f4_result.json
```

Private delta (full schedule and canonical event rows, no public raw database): see result.json archive metadata. Exact archive restore checked from extracted ZIP. New local same model replay is independent of the transaction write path, not a separate physical solver or external machine. No original formal gate change.
