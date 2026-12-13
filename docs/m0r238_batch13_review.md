# M238 — Batch13 closeout, selected regressions and evidence audit
Parent M237 4a85f7f3aa81be0d8f63e62048da2c1cd0b22662, handoff b6368a1a95879bbfbd3137bb1514aefda9b979ad. Thirteen outer archive pins, 1178+2694 inner paths, all cumulative manifest pins and original v0.11 SHA verified by M236 preflight and independent extraction/individual hashes. Fresh restored root; no prior payload changes. Selected regression runs on same snapshot: M229–237 40/40; M218/M223/M225/M228/M3c 28/28; historical W03/W04 8/10. 76/78 passed, failures test_m0r_w03_2d.TwoD.test_shear and test_m0r_w04_ritter.Ritter2D.test_oblique_gate reproduce historical failures. No full suite. First attempt to launch a streaming shell was unsupported, no test result; actual commands segmented, no threshold changes. Four new audit tests pass; total 80/82 selected including new tests. Raw verbose logs, exit codes and deterministic audit output saved.

|Item|Prior bounded outcome; remaining limit|
|---|---|
|229|Independent WGS84 geodetic rectangles; no arbitrary polygons/six-face topology/terrain area.|
|230|Small fully wet translating shear convergence; original larger trial TIMEOUT, frozen historical FAIL retained.|
|231|Exact static wet-pocket geometry; connectivity not inferred from total mass, sub-ng stall remains.|
|232|Exclusive single-writer retry after local process exits; no concurrent/global atomic physical transaction; index NOT_ADOPTED.|
|233|Prescribed gravitational potential accounting; no total energy, sediment transport or physical terrain feedback.|
|234|Aligned declared support and sparse invalidation; no actual DEM or dense/global performance.|
|235|Synthetic branching elemental N trajectory; no chemistry/energy/actual native reentry.|
|236|Long ZIP preflight on trusted ordered pins; no hostile extraction/concurrent writer/atomic install.|
|237|Synthetic nonlinear two-pool N; no measured rates or actual second natural cycle; tiny stall retained.|
|238|Selected regression and audit; two historical failures, no new physical solution.|

New audit reconciles ordinary selected unittest -v logs with explicit roster and exit statuses, test counts, identities, failure headers and summaries; rejects duplicate/missing/contradictory/unsupported/timeout records within tested subset. Not an authenticated log or arbitrary unittest output parser. Both lookup modes share the per-test parser; this is aggregation equivalence, not independent parser verification. Four new tests passed. Two deterministic complete audit outputs identical. Five alternating matched pairs of 100 full in-memory audits of the same 16 actual logs (parsing and complete output included, disk read outside both arms); median indexed/reference .9967845342999123, 3/5 faster, traced Python peaks 39218->40690. Frozen screen <=.95,>=4/5,<=1.05 peak; NOT_ADOPTED. Keep reference default; no engine or global speed claim. No new native or runtime changes.

Allocation: retain 50/20/30 under existing adaptive policy, no measured optimum. Prioritise distinct independent prerequisites of original E005/006, E002/003 and E004/013–015; keep bounded recovery/authority and gate audit. See ROADMAP_ADAPTIVE_BATCH14_523.md; next M239 conditional, M248 review. Original M1 15.7249% >10% FAIL and M28 18.5102% FAIL remain; 331 E/13 PLAY NOT_RUN, E299 BLOCKED, M2 not admitted, M81/T04 FAIL, W04 OPEN, T06 BLOCKED, E140 NOT_RUN, DEM BLOCKED_NETWORK and M170/M181/M183/M210/M226 remain. No main, force, paid compute or formal promotion. No M1 workload estimate.

Reproduction: from restored root `PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 python -m unittest -v MODULE` for each identity in exit_codes.txt (18s per module cap used); from same restored root with new files overlaid, `python -m unittest -v test_m0r238_selected` and `python -m tools.experiment_m0r238_selected validation/M0R238` twice, same with --cost. All raw evidence in delta. M238 parent pin list saved separately.
