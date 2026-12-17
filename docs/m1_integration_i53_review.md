# I53 — Reconnect existing source lineage and stage verified candidate dependencies

## 2026-12-17｜M1-I53 歷史候選來源接回與可重現組裝（非正式准入）
報告 docs/m1_integration_i53_review.md。I52 handoff 起點 65ec84a6db27aa570520d22878d28682f718a156；I51 歷史程式提交 b904f4a9e690d2d30f2274fbc75969baf9c42f88 的 tree 完整，與原 handoff 交接樹分離。原樣接回 I46–I51 17 程式/測試/結果及 6 報告，共23既有 blobs，不覆寫任何既有相異路徑，不改 main 或歷史 dev。I52 內容及既有政策保留。
本輪實際核對 v0.11 170 SHA/CRC；I33 archive SHA/CRC/438 payload exact，I34–I36 archive CRC/35+24+27 payload exact且無 positive/ 修改，抽取380凍結來源；不是 fresh I36 DB 增量重建。I46 archive CRC/15 payload、兩 DB SHA/integrity/FK PASS，I46三公開程式blob與封存 exact，實際 check_sources PASS。遠端 I46 Dots VERIFIED_RESTORE、I45 獨立證據、原v0.11附件metadata exact，GPT私人遠端二進位回讀 NOT_RUN。公開 dev 與凍結 source 仍有不同 blobs，不替換核心。
新 integration/i53/prepare.py 對 I46–I51 共17 public blobs釘選、驗證封存及選取成員、拒絕相異來源與既有目的目錄，將 base/positive、overlay、i46/candidate 分開 staged；須使用獨立無並行寫入的目的目錄。實際本地組裝 through47（5 public blobs、380來源、5 I46選取成員）PASS，原封存SHA不變。I47 原版程式及測試本地git blob exact，3/3回歸（3000 seed47）在 staged 環境實跑，15→22→15格，碳2357142857130ng、殘差0ng；負向缺件/篡改/已存在目的地均拒絕。正式 test_prepare.py raw 3.3961s，物理測試0.755s，非對照加速。I48–I51 完整本地組裝/演化、原生分層動床、新一秒/新LC07 NOT_RUN；本輪只解除來源交接阻礙，不改物理係數、正式准入或歷史FAIL，E017/E018/M0/M1 NOT_ADMITTED。無新唯一DB/私人封存。下一步用匹配環境完整組裝及回歸 I48–I51，再接原生分層源項/供體收據、動床與 M0/LC07。提示詞VALID，不刪、不付費。

## Reproduction (Linux/POSIX, Python 3.13.5, Node 22.16.0)

Run the new source staging regression from the public handoff checkout with the preserved full I33 ZIP and I46 candidate ZIP. Use a private, empty working directory. If I33 is in parts, first concatenate in ascending order and verify the original archive SHA-256. The I34–I36 deltas in this particular chain change no positive/ members; this source-only staging does not reconstruct the full I36 world.

```sh
PYTHONDONTWRITEBYTECODE=1 python integration/i53/test_prepare.py CHECKOUT I33_ZIP I46_ZIP
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools
python NEW_STAGE/overlay/tests/test_coast_mixed_support.py
python NEW_STAGE/overlay/tests/test_coast_mixed_surface.py NEW_STAGE/i46/candidate
```

Use absolute paths in PYTHONPATH. The first command passed locally using a minimal exact I46/I47 checkout assembled from recovered public blobs and the preserved I46 archive. The remaining full I51 commands are **NOT_RUN** in I53. See the raw result JSON. The staging tool pins only this frozen chain and these candidate blobs; later candidates must be explicitly pinned, not silently substituted. No concurrent writer assumption for the destination directory. No formal admission, no new physical solver and no performance improvement claim.

Historical path manifest (restored without content edits):
- `docs/m1_integration_i46_review.md` `929364dd58be84b44493ef2ecc164a349bc28145`
- `docs/m1_integration_i47_review.md` `c9c9f23f560a06c80a5eb7cfde09d010d4fe7259`
- `docs/m1_integration_i48_review.md` `3487f637e567dfb9ea20d9f1d89ea0a356cdf2c9`
- `docs/m1_integration_i49_review.md` `19ffbb95403e71cceb289ed85cd0bb1475762934`
- `docs/m1_integration_i50_review.md` `bb0fbff0c0c223f6903c4c4ef4e583c067c84ef5`
- `docs/m1_integration_i51_review.md` `cb6f2d702b4d7e3d527fcd72495ad12d1cee8c87`
- `integration/i46/replay_environment_check.py` `f082b2319b7acb73ec49013db3cbcd8b703e2219`
- `integration/i46/src/m1_coast_solid_carbon.py` `00dbd17a2109be5aff8c4a583e757c642056d50c`
- `integration/i46/tests/test_m1_coast_solid_carbon.py` `a334137b8a6bd540de0f1667e29ae3ef89f10b97`
- `integration/i47/src/r02_integer_solid_remap.py` `a3f49397d74a0ba8658dbeab6689689cf1c9c995`
- `integration/i47/tests/test_r02_integer_solid_remap.py` `e3c125df26a7f2961ebedc5b6f8b4bc7c3f462c6`
- `integration/i48/src/r02_integer_solid_epoch.py` `5a17d1c8311f2599cd2eb478659af29a1a6ba327`
- `integration/i48/test_summary.txt` `967d8dd2d03cc90136917129b563427ce3910fc3`
- `integration/i48/tests/test_r02_integer_solid_epoch.py` `4d7d0c81b9c525c1917613d0aeb44475ff38a57a`
- `integration/i49/src/r02_integer_subcycle.py` `bdcb693a02b49eb41ca88d79ccf5b7716a61995c`
- `integration/i49/test_summary.txt` `e82bc03a992d89c1dec1a3d44dfc47e27b10c994`
- `integration/i49/tests/test_r02_integer_subcycle.py` `6d1491a53ac6f1bbb52ea7e6655cb936c39b65b3`
- `integration/i50/src/coast_mixed_support.py` `c8b32bc5e32f70946efa61f615023e44be9498b4`
- `integration/i50/test_summary.txt` `844425d1b50671e6fa7c75fe384e35a6e7cbf85f`
- `integration/i50/tests/test_coast_mixed_support.py` `f2f07198f8633f389de8b66e8ede8a2c2db031c2`
- `integration/i51/src/coast_mixed_surface.py` `bb681a27e5c3a01384b56f1c133fd979dee7edc9`
- `integration/i51/test_summary.txt` `c53797d5902f5f4454a926ae5d3a97b870fb5861`
- `integration/i51/tests/test_coast_mixed_surface.py` `16dd1bc5afd1767eec37530159f0b5e52ba7c947`
