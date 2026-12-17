# I61 — Process-local verified prefix, opt-in batch optimization

## 2026-12-17｜M1-I61 程序內已驗證前綴與效能政策（非正式准入）
父I60 9807a92a9754bb1e40b0d99b954aa01dbc76d071。使用者確認高效能共同核心補充指引 docs/HIGH_PERFORMANCE_CORE_POLICY.md，浮動25/20/20/15/15/5，正式門檻不變。實際重核保留Library來源v0.11外SHA/CRC、I33/I46/I59外SHA/CRC/438+15+9內部hash及380凍結來源、I59 batch程式；非fresh I36全世界恢復、GPT遠端binary下載NOT_RUN；私人索引I59 Dots VERIFIED_RESTORE、I60無新唯一資產及Release metadata一致。新增SessionLedger繼承I59 BatchLedger，首次完整物理重播，後續BEGIN IMMEDIATE內逐行原始body SHA256與程序內已驗證pin序列核對；提交後才保存新pin及head、拒絕回滾並失效；未建立跨程序可信checkpoint。可信確定性模型及程序記憶體、正常SQLite schema、SHA256抗碰撞假設；不聲稱抵抗任意schema/程序篡改。保留原Ledger完整重播、原canonical事件及收據。4 tests PASS 1.995s；合成四批5步50→20模型呼叫，重開完整21次；7拒絕情形含外部body/hash/刪/加/一致重算篡改、stale、中途故障；真實exit81/82恢復2/5事件。實際凍結R02固定床混合15格6ms水/固體exact且非靜止，原Ledger重新開啟無geometry cache完整重播，所有事件exact。五組同機交替、15格20×1ms、4批5步，包含批次提交不含結束後完整重播，候選/原版耗時比中位.5690895359266268、5/5較快，DB均3780608B、20事件+genesis逐列相同，結束每次完整重播PASS；不是I58海岸或全球加速，仍O(歷史bytes)掃描、無持久快取、無記憶體/長時擴展證明。E017/E018/M0/M1 NOT_ADMITTED，未執行I58三解析度新共同演化或一秒，I45/I59/I60保留；下一步將補丁作opt-in接I58真實共同起點，在相同支撐上驗證完整一秒、逐步收據、原始門檻及實測效能，並動態海岸、AMR、M0/LC07。無新唯一大型資產，提示詞VALID，不改main、不刪、不付費。

## Reproduction
Use exact I33 frozen positive sources and I59 code (batch_ledger.py blob 03f194735b2ad1528e620b8069d10d53069cfeca). Python 3.13.5, SQLite 3.46.1, x86_64. No new third-party dependency.

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export PYTHONPATH=ABS_CHECKOUT/integration/i61:ABS_CHECKOUT/integration/i59:ABS_I33/positive:ABS_I33/positive/tools
python ABS_CHECKOUT/integration/i61/test_session.py
python ABS_CHECKOUT/integration/i61/benchmark.py
```

This cache is opt-in and only valid in trusted deterministic model/process memory and normal SQLite schema. Every existing row is rehashed within each write transaction, so repeated physical replay is eliminated but history I/O is not. Reject on unexpected prefix; invalidate cache on failure. Fresh instance fully replays; inherited verify still does full replay. No claim of defense against malicious SQLite schema/trigger changes, callback replacement, process-memory compromise or power loss. No new physics or original gate changes. Test uses frozen R02 fixed-bed physical callback, not I58 dynamic coast. All databases were disposable; original history assets preserved. DNS direct GitHub access unavailable; public upload uses connector with expected parent. Evidence blobs:
- session_ledger.py 7cc63ce5de29d61f3cf175612fe746552604fe54
- test_session.py 5c481d7a212b8d919212bc422312d96b93e4cbaf
- benchmark.py a8c22737bb2e41bfb418f3e11d03945f7fbbc7fd
- test.log 36343a7728ffc1e5554ca54cceb30f6f4f654755
- benchmark.json 699e0500c31762990847d172c24b3ad800fd3eb4
