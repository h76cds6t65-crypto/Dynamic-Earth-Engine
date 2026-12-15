# M1-I07 — original coastal gate continuation from I06

2026-12-15. Parent I06 88c15b5114a601935fe68a88056d42a531f1e52b. Read all three handoff files. User consolidation policy 70/20/10. Reuse original schema21 physics, pinned source, fixed Node transport and existing v6 bounded resume. Prioritize slower mid/fine factors; do not rerun unchanged coarse physics. No new independent research, physical patches, numerical tuning or authority activation.

Actual I06 final DB pins checked against recovered copy. Streaming execution unsupported; switched immediately to bounded synchronous calls. Existing v6 resume with I06 PINS (opening tick and historical replay prefix) supplied in wrapper. Sequential two native runs, 16s requested work budget each; fine total 21.728s including opening/final inspection, middle 17.548s; no performance comparison or speedup claim. Both completed normally within tool deadlines, status TIME_BUDGET_INCOMPLETE, failure null. Original 10ms commands/<=1ms inner steps, kernel/CFL/material unchanged.

| factor | opening ms | final ms | version | new steps | final SHA256 |
|---|---:|---:|---:|---:|---|
|1|690|690|71|0|30e6610526e880fdfd71611efa048d46ad5ad4f82dcd44507dc7be3b4c1ce43e|
|2|370|450|47|80|0fbd6815b06d5301ac1d9293409ecac3e52ef6acb5c0cfe7d404b15047797a48|
|4|270|310|33|40|84c98b52674aa75fc263fe06313fa88b014798e013d97e9b125ced597d580da3|

12 new commands, 120 new steps, 1450 total committed steps. New water faces 51200 and solid rows 121600 (including zeros). Zero water and solid residual ng in all heads, zero new CFL retries. All three old journal AND outbox prefixes exactly equal, SQLite integrity/foreign keys, source pins (executed factors), state/identity/chain/clock/export verified via existing inspect. Independent physics replay NOT_RUN, historical prefixes 330/150/170ms unchanged.

Common 310ms, 311 common samples; exported 110.390058653323 / 283.677501478459 / 515.462202307748 kg, gap/fine 0.44966381587549625, strict shrink false. Previous common 270ms 0.4953618020470919. Decreasing transient gap does not establish convergence; full 1s NOT_EVALUATED. Original 15.7249046% FAIL, <=10% and strict shrink unchanged.

Private Library backup folder 引擎/M1_I07_coast_continuation_DELTA.zip, 3816820 bytes SHA256 fd6f6659f9fec945bbc2bac129b2fc807616c0e8e98e9c0f58cb71c2a4266a96. Reuse exact block delta, 0/1804/3579 changed blocks, three DBs plus 10 other payloads (summary, diagnostics, logs, wrapper, recovery code). Fresh restore from I06/final produced 13 files and three DBs byte-identical. Library upload and materialized readback byte-identical. No private DB uploaded publicly. Recovery tool tools/m1_coast_i07_delta.py blob dbd1941138ba44b3ce384e72ee31f154560d352c verified remote/local. First reconstruct I06 using previous chain (v4/R7/R8/I06). From pinned source root:
PYTHONPATH=.:tools python tools/m1_coast_i07_delta.py restore I06/final M1_I07_coast_continuation_DELTA.zip fd6f6659f9fec945bbc2bac129b2fc807616c0e8e98e9c0f58cb71c2a4266a96 FRESH_I07
For existing v6 resume, update PINS to table hashes, ticks in ns and unchanged historical replay prefixes, use new destination (never overwrite original). Reuse prior I05 source export; no new source recovery required this session. Next continue fine/mid, then coarse, to original 1s and independent replay. Parallel priority: actual authority interface to R02 candidate, still not one solver. If repeated progress stalls, rotate to necessary interface instead of independent research. No new physical acceleration measured. M34/LATEST/main/runtime/CSV unchanged, 331 E/13 PLAY NOT_RUN, E299 BLOCKED; E017/E018 and formal M1 still unpassed.
