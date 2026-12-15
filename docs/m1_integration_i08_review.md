# M1-I08 — shared candidate execution and original coastal continuation

2026-12-15. Parent I07 fea3b73d876452c07eab726e17a7724a9c0c7d10. Read START_HERE, LATEST, WORK_IN_PROGRESS. User-approved new phase: M1 core implementation and admission, provisional 50% formal authority integration, 30% original acceptance/physical repair, 15% full regression/performance, 5% necessary research. Ratios are planning weights, not measured time. No new independent physics research.

## Shared execution interface
Atomic tested checkout 486ecdfdfe6ab998a60ec9a7a5bc803035747bb5. Changes: src/m1_candidate_runtime.py, src/r02_carbon_carriers.py, src/r02_epoch_morph_workers.py, tools/experiment_m1_candidate_runtime.py, .github/workflows/m1-integration-check.yml. All five exact remote readbacks. Reuse CarbonModel.prepare/finish for both reference and worker paths, stitched regional actual hydraulic receipts and morph feedback, outer state head/context/clock and existing atomic commit with full reference replay. AMR policy state remains in the same wrapped ledger; remap updates carbon and physical inventories together. No new solver, tuning or duplicated transport implementation. Existing MorphModel/AMRModel/CarbonModel reference event schemas preserved; existing worker proposal comparison retained. Trusted local worker execution only, coordinator and SQLite remain local.

GitHub Actions run 49545407240 at exact checkout, completed SUCCESS. All six matrix jobs passed (prior, worker, coarsen, amr, carbon, shared), previous five retain pinned reference comparisons. New shared job 152545250057 raw log: 2 bounded cases (one morph, one AMR), 4 worker commits/8 microsteps, 3 remaps (1 coarsen/2 refine), 7 complete state/receipt reference matches, 16 forged and 10 stale proposals rejected, DB bytes unchanged on tested rejections, one true worker exit and replacement, one process exit before commit and one after commit recovered correctly, 2 reopens with cached model and full replay. Both final event heads equal original R02-25 bounded reference:
8523f306a8a65d21af4641b8632f6872f94f07f63e81b5f3305ad53cffd1ecb9
5b84a89b68a89e275918b6078c16940a4eac3e4ebdf8422ef6d607124b7b0d9e
Evidence https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49545407240
This is actual shared CLOSED candidate execution, not yet schema21 coastal authority migration, general production runtime, heterogeneous remap, calibrated long-time physics, or a complete 18-case persistent carbon run. Historical full carbon matrix TIMEOUT and broad historical suite timeout retained. No new speed measurement; shared finishing logic removes duplicate implementation, not a demonstrated acceleration.

## Original coastal acceptance
Reused I06 pinned source and existing v6 resume, exact I07 restored DBs. Fine factor only, 12s requested work budget, actual 17.346s including inspection. Two 10ms commands/20 new steps, 16800 water faces and 40960 solid rows, zero new CFL retries and zero water/solid residual ng, no failure. Original settings unchanged. Old journal/outbox prefixes exact, SQLite integrity and foreign keys, canonical identity, chain/state and export inspected. Three heads 690/450/330ms, 1470 total committed steps. Prior independent physics replay prefixes 330/150/170ms unchanged. Common 330ms, 331 samples, exports 136.362870839407/342.956156128991/596.675305998594kg, relative gap 42.52214685589835%, strict shrink false. Previous 310ms 44.9663816%. Full original 1s gate NOT_EVALUATED; no claim of convergence.

Final DB pins (factor,tick ns,version,SHA256):
1,690000000,71,30e6610526e880fdfd71611efa048d46ad5ad4f82dcd44507dc7be3b4c1ce43e
2,450000000,47,0fbd6815b06d5301ac1d9293409ecac3e52ef6acb5c0cfe7d404b15047797a48
4,330000000,35,e15a5d8b6c1c15b8d44f39b05683f3736d3426bc7d23e6bc0e061e7550ef4781

Private Library 引擎/M1_I08_coast_continuation_DELTA.zip 1325807 bytes SHA256 a674d3bf381bb2b00d88d5870affa714eb113c99d3c6d41e211d93f8aadb260e, base exact I07/final. 0/0/1859 changed blocks; fresh restore of 10 payload files, all three DBs byte-identical; Library re-materialization cmp identical. Recovery code tools/m1_coast_i08_delta.py at eb68dbab907e65d9148bdd6292a163e7ab030cfd blob 1eb7cefb0fcca4546e3fc6fd3edb1db5427d784f exact local/remote. No private DB published. Restore after original v4/R7/R8/I06/I07 chain:
PYTHONPATH=.:tools python tools/m1_coast_i08_delta.py restore I07/final M1_I08_coast_continuation_DELTA.zip a674d3bf381bb2b00d88d5870affa714eb113c99d3c6d41e211d93f8aadb260e FRESH_I08
Resume v6 with updated pins, ticks and unchanged independent replay prefixes, new destination. Do not overwrite originals.

## Next admission work
Prioritize explicit coastal schema21 authority integration with shared candidate interface, boundary/stock/unit and clock mapping with fail-closed controls, rather than falsely merging incompatible closed/open models. Preserve both reference paths; continue original 1s gate in parallel without changing threshold. Complete actual E017/E018 official conditions, full native/independent regression and formal admission. Same issue without breakthrough for three rounds: record and rotate to another necessary gate. No additional independent R-series research unless required. Original M1 15.7249046% FAIL, 10% threshold/strict shrink, M34/LATEST/main/runtime/CSV, 331 E/13 PLAY NOT_RUN, E299 BLOCKED unchanged. No formal M1 pass.
