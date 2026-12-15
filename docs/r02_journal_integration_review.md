# R02-15 fixed-bed actual Journal integration: local verified candidate

Date: 2026-12-15 (Taipei). Parent 42c22a7c92d98c3eae8d810807610925ecb465a8.

## Result and decision

VERIFIED_OFFLINE, scoped selective native Python restoration. Actual R02 regional workers, fixed-bed hydraulic kernel, checkpoint Journal, lossless archive and hot/cold mirror. 12 cases / 60 physical steps and windows / 12 cold segments; 121 rejection observations; true process exit before and after mirror commit recovered correctly. Full receipts equal single-domain control. Initial candidate and two post-fix science runs produced byte-identical output. Original R02-12 and R02-13 each reran before and after fix with byte-identical science output (12 cases, 48 steps, 288 seam receipts, 34 rejects; and 6 cases, 48 steps, 18 segments, 11 rejects respectively). No distributed authority, production activation, or formal M1 admission.

A real defect was reproduced in the original implementation: a rehashed integer receipt index 9 changed to float 9.0 was accepted because Python compares these numerically equal. Changed physical replay to canonical exact-byte comparison in both archive replay and Journal.verify, and made external stream-head types/identity strict. Seven additional rejection observations (2 source, 2 Journal, 2 mirror with fully rehashed chain/segments/head, 1 external-head type); two rollback controls. Physical receipt changes and type-only changes rejected. Old source remains intact. No change in numerical science. Old commit retained as history.

## Paired benchmark

One immutable actual 3:2 wet case, 3-window prefix to 8-window head, five alternating pairs, full refresh + full physical verify, both paths use corrected replay. Median stream/baseline elapsed ratio 0.9252279639315746, 5/5 faster. Python tracemalloc peaks 2617429 / 2573113 bytes; mirror 425984 bytes both; source 626688 bytes, source SHA unchanged. No whole-engine speed, general scaling, storage reduction or total-RAM bound claim. Keep stream as opt-in isolated candidate; full physical replay still scales with history, Fraction denominators grow; lock duration and concurrent writer stress not separately measured.

## Restoration and limits

Direct git DNS remained blocked. Four sealed archives externally hash-matched:
- Dynamic_Earth_Engine_M0R34_alpha1.zip e1cea81c6030f84b2dad68dcfdcea564abe6e303b5d3572ae4849598fccf9a20
- M0R226_packet_LOCAL.zip ea34340f7a7d4a14ee2977a4188574a55bfbad1f9ec1119305e78eb24e70d1d7
- M0R266_e017_DELTA.zip 345d650456c96dc9f4b9bcac2dd648ee09f541d926c9da00877df495807f9382
- M0R267_e018_DELTA(1).zip eed508ed43b54ef9fae1be875ee09385647fc13c714585e80e3ec964489689c5

Selected src/tools/tests Python files restored in order with 269/579/3/4 per-file SHA256 checks, including overlays. Current four E018/mesh/exchange/hydrostatic source modules, R02 independent support/shared face/regional workers/joint checkpoint/codec/archive/tiers/integration and three original experiment scripts restored from pinned remote text with exact git blob matches. Local r02_nonflat_feedback.py is only original audit_sided function + imports, not full module; no remote replacement. Thus not complete native environment nor independent host. No original full-suite re-execution. Test physical horizon only 1.25ms per R02-15 case. Preserve R01/R03/W04/T07/DEM/4ms/independent-host and all formal blockers including original M1 15.7249046% > 10% FAIL. No main/runtime/CSV/root/LATEST/Astra/M34 status change.

## Reproduction

From selectively restored Python workspace with pinned R02 dependencies and original audit_sided, overlay this commit:
- PYTHONPATH=. python -m tools.experiment_r02_journal_integration (twice)
- PYTHONPATH=. python -m tools.experiment_r02_worker_checkpoint
- PYTHONPATH=. python -m tools.experiment_r02_journal_archive
- PYTHONPATH=. python -m tools.experiment_r02_journal_strict
- PYTHONPATH=. python -m tools.benchmark_r02_journal_integration

Output SHA256:
science 0ab0c3d38ba80e2dfbc7a86ac3c56fd302eaf3e76e45a64572b8ccb6611731e5
worker 2d2492e5bb621f653d0deb848a14440dfca4a0a0ee8deddfd3443486a670d369
archive 52d12c2fa0b24b533cf993487c396754a4a4d437cea0f2c3c55a3dce59006494
strict 2a8f033b6f0f9917a579e4c073b70eadb7ec68d01b87bb70de0a7819d3edc696
benchmark d902744c449d68eb84f20f1d3f0398c7baaa7dda1c19b54973e770e5d576d710 (observed run, not deterministic timing).

Next: preserve this evidence. Move toward dynamic topology/epoch transitions with exact conserved remap, using R01/E017 and prior fan8 support; do not declare R02 authoritative. Restore full native dependencies and original formal acceptance before promotion. No destructive source pruning.
