# I54 — Full staged regression and combined ratio-two remap/evolution loop

## 2026-12-17｜M1-I54 完整候選回歸與2:1子循環/網格轉換聯合閉環（非正式准入）
報告 docs/m1_integration_i54_review.md。I53 handoff 1b5d434dfb6f4ccc83be54730d5d00b209f8c355。GPT從保留I33 ZIP及I46 ZIP以原I53 prepare.py實際組裝 through49 (11 blobs)及through51 (17 blobs)，380凍結來源與5 I46選取成員；初次I51本地轉錄兩檔雜湊不符，釘選正確拒絕，修正為原始blob後組裝通過，未改歷史程式。v0.11 170 SHA/CRC、I33 438 payload與I46 15 payload SHA/CRC PASS，兩I46 DB SHA/integrity/FK及完整380來源測後不變。非fresh I36全DB恢復，私人二進位遠端回讀NOT_RUN；Dots I46 VERIFIED_RESTORE、I45獨立證據/原v0.11遠端metadata一致。
Python3.13.5/Node22.16.0/SQLite3.46.1，I48/I49/I50/I51原版12/12 tests PASS (3.484/20.734/.465/3.231s)，I48與I49最終head和既有結果exact。I50唯讀重核12事件80微步9600水面收據3375父格scalar，506 split-face水/163碳面非零；另2ms實際原生回歸。I51 f1/f2實際各3ms，39/114格，mixed水48/24、內部子面48/24、gross碳976793377/226778466ng、海域碳出口748208675/174666058ng，兩head與原歷史exact；半步screen不變。這不是跨解析度一秒新驗收或全引擎加速。
新增test_joint_loop.py實際重用I49 SubcycleEpoch/I48 Ledger及fixture，兼容床5事件advance/refine/advance/coarsen/advance，ratio2、6水力微步，15→22→22→15→15格，epoch2/1.5ms，碳2321428571422ng，三次非零碳支付1071416/1072376/1071920ng；水/固體/碳庫存exact，stale拒絕5，重開重播exact。兼容乾高床patch的mixed非零交換=0；另濕異質床2事件細化及ratio2演化，10非零mixed交換、1428544ng碳支付，禁止異質粗化，2 stale及1非法粗化拒絕，DB bytes不變，重播exact；不可將兩案例拼接為濕混合閉環。兩次完整聯合測試stdout byte exact，首次wall5.042s。新增測試與6份原始輸出blob本地遠端exact。無物理係數改動、無正式啟用、無新唯一DB/私人封存；E017/E018/M0/M1 NOT_ADMITTED，原I45 6.044779%候選/306重播、M34/I27、歷史FAIL保留。下一步直接接原生分層局部源項/有限供體與孔隙幾何到共同海岸支撐，濕異質安全remap及真實粗細交換閉環；不重複已驗證短窗，M0/LC07剩餘前置。提示詞VALID，不改main、不刪、不付費。

## Reproduction

Use I53 pinned source preparation, the preserved full I33 and I46 candidate archives, and a fresh destination. Runtime Python 3.13.5, Node 22.16.0, SQLite 3.46.1. Use absolute paths.

```sh
python integration/i53/prepare.py CHECKOUT I33_ZIP I46_ZIP NEW_STAGE --through 51
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=NEW_STAGE/overlay:NEW_STAGE/base/positive:NEW_STAGE/base/positive/tools:NEW_STAGE/overlay/tests
python NEW_STAGE/overlay/tests/test_r02_integer_solid_epoch.py
python NEW_STAGE/overlay/tests/test_r02_integer_subcycle.py
python NEW_STAGE/overlay/tests/test_coast_mixed_support.py
python NEW_STAGE/overlay/tests/test_coast_mixed_support.py --archive NEW_STAGE/i46/candidate
python NEW_STAGE/overlay/tests/test_coast_mixed_surface.py NEW_STAGE/i46/candidate
python CHECKOUT/integration/i54/test_joint_loop.py
```

I48/I49 actually ran in the through49 stage, I50/I51 in through51; the joint regression ran once in each stage with identical output. The source staging rejected locally transcribed I51 bytes before correction to exact historical hashes; no historical public file was changed. See original raw results under integration/i54. Local time measurements are not controlled performance comparisons. The I50 historical audit is receipt accounting, not a new 80-microstep physical replay.

The compatible loop uses the I48 dry elevated patch next to an evolving wet patch, with no nonzero coarse/fine interface exchange. The second wet heterogeneous case demonstrates 10 nonzero mixed-face exchanges and safe rejection of coarsening; it does not complete the same loop. Water/solid are exact rational volume/mass, carbon integer ng. No true native AMR/reflux, layered dynamic coast, finite ocean, dissolved/pore carbon, new one-second run or formal M0/LC07 check. Existing I45, M34, I27, historical FAIL and NOT_RUN preserved. No admission.

## Evidence pins
- `integration/i54/test_joint_loop.py` `a4efbcd99efa94c1bab55479731249be50176eb6`
- `integration/i54/joint.json` `1945a1bfe1aff8a80bf89226bf3679c96a95c556`
- `integration/i54/i48.log` `b3aca33cfb8d3bb290f034afa2d3b4edc5b9cedf`
- `integration/i54/i49.log` `df0c44166b1bb17fc4c7eab1f63e960bb2dae467`
- `integration/i54/i50.log` `a17449a239d2fc9556d0593e3f976f6e107ff08e`
- `integration/i54/i50_archive.json` `64d88fa118bcdc0f57fb29921c3cf10735bb6e59`
- `integration/i54/i51.log` `c0306c727ece7100c733d74e51ca1377c09a5b21`
