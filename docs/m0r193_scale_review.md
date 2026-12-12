# M193 read-only scaling and exact JSON
Batch 9 item 5. 32 new synthetic M172 histories, 64 commits, 448 stages and 96 snapshots. Twelve cohorts of three views across 1/2/4/8/16/32 domains at 12² and 64², 7 rejections and an extra 64-request check at 2². All canonical bytes agree with the original separable raster, including the two serialization variants. Small grids independently checked against Fraction. SQLite rows and bytes unchanged. Both variants have two matching science runs. 15 selected tests including 3 new, earlier 15 repeated without double counting. Combined M190-opt to M193 75 unique selected tests, 18 new. No full suite.

First attempt builds nested strings. All six large workloads were faster, but Python peak ratios 1.167–1.404 failed the predeclared 1.05 limit. Retain 'nested' for reproduction only. The second attempt assembles references into a flat list, dropping private, detached records as they are encoded. M193 wrappers preserve canonical defaults. Enable intern=True only as an opt-in for tested 64² workloads. 12² was slower and stays on native JSON. Timed comparison includes validation, sparse rendering and serialization of already captured inputs. Every 64² workload won 5/5 pairs. No compounded gain with M190-opt.

| Domains | 64² paired time ratio | Traced peak ratio | Separate full capture ms | Pinned input checks ms | Pixel work ms | Canonical / flat encoding ms |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | .696 | .618 | 4.45 | .11 | .02 | .48 / .26 |
| 2 | .706 | .700 | 8.41 | .29 | .31 | 1.46 / .59 |
| 4 | .703 | .803 | 16.62 | .50 | .56 | 1.82 / .80 |
| 8 | .680 | .861 | 32.99 | .97 | .88 | 3.21 / 1.33 |
| 16 | .723 | .918 | 66.56 | 2.17 | 1.96 | 6.07 / 2.47 |
| 32 | .700 | .922 | 134.67 | 4.42 | 3.64 | 11.30 / 4.34 |

Columns from separate five-sample scoped instrumentation include wrapper overhead, omit remaining observation costs and cannot be summed to infer end-to-end speed. Peak 45116 KiB for whole second benchmark process. The 32-domain full read remains dominated by replay/capture. No skipping verification. Small synthetic history, no real-time guarantee, global OPT or engine throughput claim. Next M194 only with independent evidence, else M195. Retain M34 verified, M1 FAIL, M2 not admitted, E299 BLOCKED, 331 E/13 PLAY NOT_RUN, all prior blockers.

Reproduce with PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:tests and python -S -m tools.experiment_m0r193_scale [cost [nested]], python -S -m unittest -v test_m0r193_scale test_m0r190_opt test_m0r182_multidomain test_m0r185_capture. Raw science, replay, logs in private cumulative archive. Both timing sets public.
