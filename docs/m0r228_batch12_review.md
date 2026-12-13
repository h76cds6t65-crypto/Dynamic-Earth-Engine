# M228 — Batch12 closeout, selected regressions and recovery verification
Parent M227 92f8c4b59654f42931e5b801c038c8327c77fa17; handoff fbf08317db73686f562533a49e5b3dab4e29af04. M34/M226/M227 delta outer hashes and 1178/2522/11 inner entries matched, merged 2533 entries and manifest d1035ae59e3bff524683fc6eb53d7e9f448b7ba1f7a76c1fa9c1e1060f9c16c7 matched, no base/supplement manifest overlap. Original v0.11 outer matched. All 3711 base+supplement payload paths checked by independent sha256sum and both Python methods. Raw logs and original manifests preserved as sources in recovery chain.

## Regressions and limits
Nine M219–227 modules 39/39, M218 matched integrated + M3c admission 17/17, three new recovery tests 3/3, W03/W04 historical 8/10. Total 67 passed/2 failed (69 unique selected tests), not full suite. Exact failures test_m0r_w03_2d.TwoD.test_shear and test_m0r_w04_ritter.Ritter2D.test_oblique_gate. Initial batch command used test_m0r_219 etc rather than test_m0r219, nine loader errors; logs retained, corrected invocation only. W03/W04 ran on first recorded batch with actual historical failures; no repeat counted. An earlier exploratory command discarded output; no credit. The new cost protocol was written before new verifier tests/timing, after initial regression commands; not retroactively called a preregistration of those earlier commands. No new coupled physical run or gate admission.

|Batch item|bounded outcome / remaining gap|
|---|---|
|219|26 original gate rows indexed; M1 convergence 15.72% FAIL, all formal statuses retained.|
|220|Fully wet simple wave convergence; initial CFL reject preserved; no dry/oblique admission.|
|221|Positive conservative separating states; analytic .08m vacuum, numerical dry width zero.|
|222|Exact prescribed finite ledger; 96 heterogeneous noncommuting controls; no SWE-derived interface or terrain.|
|223|Recoverable independent-domain common-time publication; not global atomic exchange.|
|224|Prescribed time-varying slopes; no coupled bed energy or sediment feedback.|
|225|Read-only pinned snapshot with unknown support; not real DEM or physical authority.|
|226|Finite resource necessary condition; reentry blocked, no invented stock.|
|227|Synthetic linear ring convergence; tiny stock stall, no real natural cycle.|
|228|Selected regressions and matched recovery verification; old failures reproduced, no formal admission.|

## New recovery tool
`tools.audit_m0r228_recovery` refuses malformed, duplicate, traversal, missing, tampered, symlink/nonregular paths on a trusted quiescent local tree. It is not an extraction sandbox, cannot assure concurrent mutation safety, does not prove all unlisted files absent, and does not verify scientific truth. Inputs base+merged manifests already pinned independently. Two deterministic science outputs byte-identical: 3711 files, 473813799 bytes, result SHA256 42e43fe87d9006c631d5a97190f8405e7daa6723775499f72d2bbe2e2ef89f15. Five alternating paired calls include full parsing, path checks, file hashes and identical returned path/digest maps. Median stream/read .8117750273253543,5/5 wins; traced Python peak 70155166->2026339 bytes. Pass frozen <=.95,>=4/5,<=1.05 peak; optional stream path only, original reference remains; warm local measurements, not RSS/global engine performance. No Library capacity increase. No concurrent writers, new full suite or formal OPT admission.

## Allocation
Batch12 complete as bounded research only. Old 60/10/30, provisional next 50/20/30 under adaptive policy: independent geography area/identity gates remain and cannot rely on preview DEM or physical inference; maintain physical priority and recovery/integration work. See ROADMAP_ADAPTIVE_BATCH13_523.md. No measured optimum, timeline or M1 remaining work count. All original gate/status history including M34 latest_verified, 331 E /13 PLAY NOT_RUN, E299 BLOCKED, M1 FAIL/M2 not admitted, M81/T04 FAIL/W04 OPEN/T06 BLOCKED/E140 NOT_RUN/DEM BLOCKED_NETWORK and natural reentry blockers remain. No main, forced push, paid compute or runtime change.

Reproduce from restored root: `PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 python -m tools.audit_m0r228_recovery . ../base/SHA256SUMS.txt ../merged.manifest` twice and with `--cost`; `python -m unittest -v test_m0r228_recovery`, separately each M219–227 module, `test_m0r218_integrated test_m3c_admission`, `test_m0r_w03_2d`, `test_m0r_w04_ritter`. Raw logs, cost and science in increment. Next M229 conditional on independent new geometry reference, then route in Batch13.
