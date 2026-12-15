# R02-12 | exact regional windows with a single durable commit

2026-12-15. Public parent 80ce9fa4e2ffd865decbd6dca3f37e8209ea7348. [Protocol](r02_durable_optimization_protocol.md) committed at dc9b91f12c7a0a38e9fe998844047f49a958bfbf. [Science](../validation/r02_worker_commit.json) and [timings](../validation/r02_durable_bench.json).

## Recovered baseline and scope

Verified all 44 archive hashes and 4,450 payload files including the 1,178 M34 and 3,272 native supplement checks. Original v0.11 verified. The public parent checkout matched all 3,276 Git blobs. Union 4,915 files. Public E018, mixed exchange, grain volume, hydrostatic, mesh and pore-water updates supersede six archived source copies only in the working tree. The older originals remain intact. Reproduced R02-09/10/11 science before editing. The admission audit returned 2, BLOCKED with 44 open prerequisites, 331 E and 13 PLAY NOT_RUN.

The R02-11 face solver and E018 payments remain common to the serial and process paths. Factor the exact space-time measure once per face, reuse identical side quantities and the area conversion in each cell. Different left/right bed impulses are still kept. The independent sided and partition audits still sum every nonzero difference. Shared objects here are immutable rational tuples. No new flux law or relaxed tolerance.

Two dedicated processes receive static regional geometry once. Each evaluation is bound to the current head, epoch, nanosecond interval, owner, phase and a digest of the local opening with its halo. Each worker keeps one transient evaluation. Only missing signed seam rows return to it during application. The coordinator validates global coverage, CFL, budgets and assembled stocks before publishing. No process writes the database on behalf of a region. Journal.commit still defaults to serial. It computes outside the write transaction, compares the exact opening row again under BEGIN IMMEDIATE, then inserts one canonical result. Full serial replay uses the supplied genesis and checks the original canonical bytes. This also rejects a rehashed integer endpoint changed to a numerically equal float.

## Results

Both axes, 1:1, 2:1 and 3:2 side ratios, moving and dry openings. Twelve cases, each four steps of 250,000 ns in two windows. All 24 windows and 264 seam rows agree with the unmodified R02-10 head hashes, current serial rows, uninterrupted E018 histories and full physics replay. Actual coordinator exits 81 before commit and 82 after commit occurred once each per case. All 24 stale submits rejected. Killing either owner between phases left the original journal intact. Two processes completing the same opening before publishing produced one success and one stale rejection (0/83). Initial sibling pipe close produced a traceback on the interrupted path. Closed-peer handling now ends the orphaned reply cleanly. Two clean science runs and both earlier runs agree, SHA-256 a45b5fb68f8d1e8dc1fded9de482ed1b98a9e17cb9e59c6c65745fbedd206eed. The first type-tamper test assumed index zero. It now converts the actual endpoint to an equal float. All 10 new tests and 82 selected historical tests passed. Historical open ledger, wet/dry closed, nonflat feedback, open morph, independent support, regional and joint science outputs match.

## Costs and limits

Seven alternating pairs on this host, Python 3.12, moving 34-cell 3:2 case, four steps including audits. Median of paired time ratios, candidate divided by control. Parent serial to current serial 0.7360 (7/7 wins). Parent warm two-worker to current warm two-worker 0.6976 (6/7). Pickled argument proxy 131,606 to 36,639 bytes, excluding startup, framing and responses. Traced coordinator peak 471,168 to 303,694 bytes. No speed claim for the transport by itself (same kernel 1.0618, 3/7), serial joint commit and replay (0.9520, 5/7), or workers vs current serial commit and replay (1.2080, 2/7). The small workload favors the serial default. Process launch separately observed, about 138 ms for the new session. No engine FPS or whole-process memory claim.

Local trusted fixed bed only. No authentication, hostile input protection, power-loss proof, distributed agreement, moving-bed regional solver, open regional boundary, epoch migration or formal admission. Preserve R01 transverse momentum, R03/W04 directional errors, T07 denominator growth, fan8 remap, external tests and historic M1 failures. M1/Astra, M34, LATEST, root checksums, CSV and runtime unchanged.

## Reproduce

Use a trusted checkout of the public parent as the baseline argument. From the new checkout with PYTHONDONTWRITEBYTECODE=1, PYTHONHASHSEED=0, PYTHONPATH=.:tools:tests run the following commands.

```sh
python -m tools.experiment_r02_worker_commit
python -m unittest -v test_r02_worker_commit
python -m tools.benchmark_r02_durable --baseline ../parent
python -m unittest -q test_m0r_t04_accuracy test_m0r267_e018 test_m0r_w04_wetdry test_m0r_w04_wetdry_separated test_m0r216_pore test_m0r_t06_bed test_m0r_t06_morph test_m0r_t01_mixed test_m0r_t02_flux test_m0r_t03_exchange test_m0r_t05_remap test_m0r_t05_sync test_m0r_t06_sediment test_m0r_t06_shear test_m0r266_e017
```
