# I60 — Common native-zero input and exact export screen (not admitted)

## 2026-12-17｜M1-I60 三解析度共同原生零時刻與精確出口驗收接口（非正式准入）
I59 handoff a993e81d03344836b08d25aa2325142a2f16e9f7。報告 docs/m1_integration_i60_review.md。實際從 Library 恢復原v0.11、I33兩卷、I46、I59，外SHA/CRC及170/438/15/9內部payload SHA通過；I59兩DB唯讀結構鏈各101筆、SHA/integrity/FK不變，GPT本輪未做I59完整物理重播或私人遠端二進位下載。Dots已記錄I59 VERIFIED_RESTORE，遠端附件metadata一致，獨立完整重播200/200收據、68.964s，非獨立物理解；不重傳。I46來源f1/f2最後原生時間50/30ms，因此I59相對100ms歷史不能直接當正式跨解析度比較。新增integration/i60/common_start.py重用凍結I33原生genesis及I46原始碳帳模型，三解析度從0獨立執行5000→0mm海平面命令，25/100/400原生格、3/12/48海格、各20000kg固體，初始出口與雨餘數0。兩次三DB完整零時刻事件重播與結果逐字一致，f1/f2事件2與原I46歷史prefix/head/state exact；f4不借用細格演化資料。既有目的地拒絕。舊I46依格序的碳tag在不同解析度不具有共同空間分布，非跨解析度碳驗收。新增export_screen.py復用原solid_out_ng的精確式：fine>0、|fine-mid|<|mid-coarse|、10|fine-mid|<=fine，必須三者共同一秒，7合成正負控制PASS；呼叫者仍須獨立核對來源與物理重播，非正式放行。未整合I58混合支撐或運行新一秒，無新效能測速；I59保存歷史，不拼接。下一步釘選I58完整依賴、以三共同零時刻初始化同物理，先確定相同物理空間mask或原始均勻支撐，連續一秒、獨立收據重播及原始出口門檻；動態海岸/有限海域、濕異質AMR、M0/LC07仍待。E017/E018/M0/M1 NOT_ADMITTED，I45及歷史FAIL保留。新DB可由已保存來源完全重建，無新唯一大型資產，不交Dots重複備份。提示詞VALID，不改main、不刪、不付費。

## Reproduction

Use the exact I33 archive SHA256 73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98 (two parts), its frozen positive directory, and the exact I46 source and candidate inputs. Python 3.13.5 / Node 22.16.0 / SQLite 3.46.1. No full I36 restoration was performed. Run in a fresh directory:

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=ABS_I33/positive:ABS_I33/positive/tools
python integration/i60/common_start.py ABS_I46/src/m1_coast_solid_carbon.py ABS_I46/candidate NEW_OUTPUT
python integration/i60/export_screen.py
```

The three reproducible output databases contain genesis and two zero-duration events only. Both fresh runs produced byte-identical JSON (including DB SHA256); a repeated destination failed. The original I59 two DBs were checked structurally, not physically rerun. The 25/100/400 cell counts are native input support, not mixed-grid counts. The inherited index-dependent carbon tags are for compatibility with I46, not a resolution-invariant carbon field. The proposed next mixed support must be defined independently of evolved answers, with common physical coordinates and original gate support; no adoption of a new mask here. The exact screen is a numeric predicate only and trusts supplied rows; independently check provenance, actual export receipts, and one-second replay before using it. No change to physics coefficients, original acceptance, formal authority, existing candidate histories or historic failures. No new unique archive.

Evidence blobs: common_start.py 5d55601914b69f0fd9cc2b885c7753a231b9fdc1; result.json f0606bda2bf3fdcf4f6c3815ec880d037ad55a57; export_screen.py c6fe559486f5a16cab57a99493571907292367be.
