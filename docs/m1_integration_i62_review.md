# M1-I62 — common coastal integration

## 2026-12-17｜M1-I62（共同海岸實際整合；未正式准入）
- I60 三個原生零時刻來源 + 未改 I58 物理 + I61 session ledger；同一 1m² 實體區域細化，32/128/512 格；均勻 mask 遭既有 mixed solver 拒絕，保留此障礙，不把混合診斷當原始均勻驗收。
- 原始 1ms 固定步長，16步原子批次。粗/中主動在安全批次邊界停於 544/320ms；細於 96ms 後批次拒絕回滾。三庫原 Ledger 完整重播與逐步稽核 960/960，庫存守恆精確零，資料庫 SHA 不變。
- 細網格唯讀定位 99→100ms CFL 0.400238087 > 0.4；0.5ms 試步 CFL 0.2001190435 且原收據稽核通過，未提交。下輪重用既有自適應 CFL 與精確 ns 帳本、獨立重播及時間誤差驗證；不拼接不同求解器歷史。
- 三時窗不相同，未做正式 10% 或嚴格差距縮小驗收；E017/E018/M0/M1 NOT_ADMITTED。固定海岸與靜態混合支撐仍不是動態有限海域或真 AMR/Refluxing。
- 86,444,509 bytes 候選封存，5 分卷，CRC、30 payload SHA、重組及恢復副本 DB 結構/雜湊/末頭通過；完整物理重播在原庫上做，恢復副本尚待 Dots 獨立重播。私人轉移 PENDING_TRANSFER，依賴已保存 I33。詳見 docs/m1_integration_i62_review.md 與 integration/i62/result.json。
- 新版補充政策仍有效；不改正式門檻、既有世界或 main，不付費、不刪資料。

## Provenance and test limits
Parent 8ba070e3464db03f45f2ab5e1fc25d73a9a100e1. Original v0.11, I33, I46 and I59 outer hashes, CRC and internal 170/438/15/9 hashes rechecked locally; no fresh I36 world reconstruction. Direct GitHub DNS failed, source overlays recovered via connector and matched exact prior Git blobs (12 physics/native files and original I58 audit source). I33 380 positive source hashes anchored by archive. I60 exact source database pins. Original I58 audit functions extracted verbatim without importing test module argument handling. Smoke f1 2ms passed. No new physics coefficients. Fine batch rejected atomically; no uncommitted events are represented as durable.

## Results
```json
{
  "phase": "M1-I62",
  "status": "INCOMPLETE_NOT_ADMITTED",
  "runs": [
    {
      "factor": 1,
      "cells": 32,
      "tick_ns": 544000000,
      "receipt_audits": 544,
      "commit_seconds": 191.94414107900138,
      "replay_seconds": 196.0926492650001,
      "db_bytes": 97517568,
      "db_sha256": "187b821560a13943da32b703456219936c0573fe1fffa82bd754649e68b885ab",
      "head": [
        544,
        0,
        544000000,
        "a8f588785bf1fd375331b525690631e917141d6c4ee0ff24db8cc080b6b28d7d"
      ],
      "export_ng": "819378844093237",
      "carbon_export_ng": 49297389669145,
      "cancelled_subunits": 0,
      "stop": "operator boundary stop"
    },
    {
      "factor": 2,
      "cells": 128,
      "tick_ns": 320000000,
      "receipt_audits": 320,
      "commit_seconds": 198.94122198600007,
      "replay_seconds": 206.81368727599965,
      "db_bytes": 147943424,
      "db_sha256": "ca638c901e04ce7f0bb31fd2a0538fd02e821fe0548c2519b48177c58618b5d9",
      "head": [
        320,
        0,
        320000000,
        "a8560b0e61b440588ad2d2d1a72eecfe551d1b6d6b611906e2e2869465bbf0eb"
      ],
      "export_ng": "460457979531298",
      "carbon_export_ng": 15278034240425,
      "cancelled_subunits": 4186178451,
      "stop": "operator boundary stop"
    },
    {
      "factor": 4,
      "cells": 512,
      "tick_ns": 96000000,
      "receipt_audits": 96,
      "commit_seconds": 82.71892597800024,
      "replay_seconds": 86.3796672010003,
      "db_bytes": 103636992,
      "db_sha256": "7e1de3da2f277c035dbecaa80a4a0346d5b39068a2fe316f53cccd5ce4818426",
      "head": [
        96,
        0,
        96000000,
        "a22886d068cacc42d84d34106f8f8d18cf5ba03146496cc1ed5cdc82da7fe696"
      ],
      "export_ng": "39302860158967",
      "carbon_export_ng": 1429313183607,
      "cancelled_subunits": 828,
      "stop": "CFL"
    }
  ],
  "source": "I60 exact zero-time databases; unchanged I58 bounded coast; I61 session ledger",
  "support": "aligned 1m2 static mixed refinement region; uniform mask rejected by existing mixed solver; not native uniform formal gate",
  "cfl": {
    "committed_ns": 96000000,
    "first_rejected_opening_ns": 99000000,
    "rejected_target_ns": 100000000,
    "rejected_cfl": 0.400238087,
    "limit": 0.4,
    "half_step_cfl": 0.2001190435,
    "half_step_receipt_audit": "PASS_EPHEMERAL_NOT_COMMITTED"
  },
  "verification": {
    "full_replay_originals": 960,
    "receipt_inventory_residual_exact": 0,
    "restored_DB_SHA_structure_heads": "PASS",
    "archive_CRC_payloads_reassembly": "PASS",
    "restored_copy_full_replay": "NOT_RUN",
    "remote_transfer": "NOT_RUN"
  },
  "formal_gate": "NOT_RUN_UNEQUAL_TIMES",
  "timing": "parallel local runs; commit timings exclude rejected batch, no matched baseline or global speed claim"
}
```

Timing is parallel-run local observation, not a controlled I61 comparison; successful commit timings exclude the rejected batch. No global forecast. Fixed sea/infinite reservoir and ratio-1 static mixed support remain limitations; no true dynamic AMR or full energy gate. I45 earlier results unchanged, not transferable as I62 acceptance.

## Private candidate handoff metadata
```json
{
  "name": "M1_I62_common_coast_CANDIDATE.zip",
  "bytes": 86444509,
  "sha256": "866b5a06e4335a6269cab7ff784256bdb8ad762d5b96dacf1d011f5b4fcb3216",
  "payload_count": 30,
  "inner_manifest_sha256": "14de7a43bc736d7cbadeb655d480ae68c814b10fea37c05a24c694240b464bb0",
  "parts": [
    {
      "name": "M1_I62_common_coast_CANDIDATE.zip.part001",
      "bytes": 19000000,
      "sha256": "46f4c0fdd56606fa4594dc5e610dca315b4f73823fd9ab30b20878e5638a6490"
    },
    {
      "name": "M1_I62_common_coast_CANDIDATE.zip.part002",
      "bytes": 19000000,
      "sha256": "5ceab50bf435b4b5ba1edc6ccecffe715bf3546404f1750e2b56e2baaa0d2515"
    },
    {
      "name": "M1_I62_common_coast_CANDIDATE.zip.part003",
      "bytes": 19000000,
      "sha256": "a54b495f0785c782c38e0d2c1aa860f1bea53ff95325921bf3752737a52b6f38"
    },
    {
      "name": "M1_I62_common_coast_CANDIDATE.zip.part004",
      "bytes": 19000000,
      "sha256": "85f5ef701a3839dc48702474c1fc8f60136ec64b4673edf1cb1baa476dae5678"
    },
    {
      "name": "M1_I62_common_coast_CANDIDATE.zip.part005",
      "bytes": 10444509,
      "sha256": "8242dfe880e9fd4b2cc7bb0821df6e9492da0c45786fa29bf874cf72fa7ca859"
    }
  ],
  "manifest": {
    "name": "M1_I62_dots_manifest.json",
    "bytes": 6633,
    "sha256": "4e0b5eac5dc691e524a1ae609a2aaac2ac50bafdd9ab02c105c1eb42edc1a38d"
  },
  "dependency_I33_sha256": "73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98",
  "status": "PENDING_TRANSFER"
}
```

ZIP contains exact I60 DBs, overlays, runner and README with full original replay commands. I33 merged archive is needed. The local restore verified all payload bytes, CRC, DB SHA/integrity/FK/row count/head and part reassembly; Dots transfer and independent replay pending. No actual DB bytes in public repository. No formal admission.
