# M1-I52 — M0/LC07 bounded clean-process and crash/recovery integration

## 2026-12-17｜M1-I52 M0/LC07 乾淨程序與故障恢復候選（非正式准入）
報告 docs/m1_integration_i52_review.md。以 I51 為父交接，轉向尚未完成的 M0/LC07。GPT 本輪從 Library 原始 I33–I36 分卷與增量實際恢復 469→491→516，所有成員雜湊與三 DB integrity/FK PASS；原 v0.11 170 SHA/CRC、I46 15 payload/2 DB 雜湊/CRC PASS；匹配 Python3.13.5/Node22.16.0/SQLite3.46.1 實跑 I46 7+5 命令重播 exact。I36/I46 全部成員前後 unchanged。Dots I46 VERIFIED_RESTORE、I45 獨立證據與原始封存遠端 metadata exact；GPT 遠端二進位回讀 NOT_RUN。
LC07 實際重用 schema19 World/Inbox/recover_copy/core_recovery_audit 及 road_natural；初始舊 SOURCE_MANIFEST 核對拒絕（3 檔與封存不同），改用獨立釘選 I36 最終清冊之完整 positive 380 成員，不改凍結來源。兩份乾淨來源副本、隔離 Python -I -S -B、256MiB 位址空間/15s CPU 每程序、socket audit guard（非 OS 斷網），各執行海面命令與 1ms 演化。提交前/提交後/接收後未 ack 三次真實子程序退出81/82/83；rollback、重送、stale拒絕、checkpoint、outbox exactly-once 接收及邏輯恢復 exact；兩次四指紋相同，水/固體0ng，2接收事件。兩次 wall 0.7114/0.6679s，父程序 RSS 21928/21932 KiB，非全引擎測速。三負控制 missing/tampered/unexpected 均拒絕，合成 secret canary 未出現在輸出。source/test/result blob 與本地 git hash exact。
I51 source/report branch path 404、handoff tree 未列 integration；可由已記錄 I51 commit/file blob 查到部分來源，須先核對完整依賴，未修改 I51 物理。LC07 真實斷網低配設備、獨立環境、正式安裝/全部 M0 條件 NOT_RUN；E017/E018/M0/M1 NOT_ADMITTED，M34/I27/歷史 FAIL 與原 10% 不變。無新唯一DB/私人封存。下一步核對 I51 完整來源鏈後接原生分層局部源項/供體收據、動床、remap/subcycle；並推進 M0/LC07 剩餘前置。提示詞 VALID，不改 main、不刪、不付費。

## Reproduction
Use the independently restored I36 root (do not modify the frozen world). Linux/POSIX with Python 3.13.5 and SQLite 3.46.1; test uses fork/resource, no third-party installation. From a clean directory:

```sh
python -I -S -B integration/i52/test_clean_m0.py /path/to/I36/positive
```

See integration/i52/test_result.json for raw recorded output. The two processes use separate staged source copies and new temporary databases. Source manifest mismatch was deliberately preserved: src/m1_authority_coast.py, src/m1_coast_durable.py and tools/m1_coast_transport.py differ from the older source manifest. The restored final I36 manifest is independently pinned, not regenerated from unchecked inputs. No authority migration, OS-level network isolation, real low-spec host, full regression, independent hardware or formal admission. The guard covers Python socket events; it is not a security sandbox. The synthetic canary is not a comprehensive secret-leak audit. No new unique world assets. No private source archive published.
